"""Buwan MCP server: the studio's shared tools for every editor's Claude.

  sde_markers      the storyboard and the SDE shape as labels and markers on an empty timeline (no clips placed)
  get_storyboard   a project's Buwan Storyboard export: beats in order, the music picked, what is still open
  get_brand_kit    palette, fonts, logo, looks, audio and timeline specs (one source for every editor)
  log_activity     one line in the shared Edit Log (Notion), so the next editor's Claude knows what happened
  project_status   the latest Edit Log lines for a project, or across all projects
  studio_info      plugin version, this editor's settings, the reference pages

Runs over stdio. Never print to stdout here: it is the protocol channel. Use log() (stderr).
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # plugins/buwan
sys.path.insert(0, str(ROOT / "assemble"))

try:  # mcp 2.x
    from mcp.server.mcpserver import MCPServer as _Server  # noqa: E402
except ImportError:  # mcp 1.x
    from mcp.server.fastmcp import FastMCP as _Server  # noqa: E402

mcp = _Server("buwan")


def _env(*names: str, default: str = "") -> str:
    for n in names:
        v = os.environ.get(n, "")
        if v and not v.startswith("${"):  # an unfilled ${user_config.x} placeholder counts as empty
            return v.strip()
    return default


def _editor() -> str:
    return _env("BUWAN_EDITOR", "CLAUDE_PLUGIN_OPTION_EDITOR_NAME", default="")


def _nle() -> str:
    v = _env("BUWAN_NLE", "CLAUDE_PLUGIN_OPTION_NLE", default="premiere").lower()
    return {"final cut": "final-cut", "fcp": "final-cut", "finalcut": "final-cut", "premiere pro": "premiere"}.get(v, v)


def _studio() -> dict:
    return json.loads((ROOT / "kit" / "studio.json").read_text(encoding="utf-8"))


def _plugin() -> dict:
    return json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))


# ---------- SDE markers ----------
@mcp.tool()
def sde_markers(project_dir: str, main_track: str = "", intro_track: str = "", storyboard: str = "", app: str = "", shape: str = "",
                intro_seconds: float = 0, intro_from: float = 0, length: str = "") -> dict:
    """Storyboard -> a Final Cut Pro project with the music joined and the markers on it. Places NO clips; the editor
    cuts, grades and finishes by hand.

    project_dir: the project folder. Files go to <project_dir>/edit/sde-guide/.
    storyboard: a Buwan Storyboard export (JSON). Empty = the newest one found in the project folder.
    main_track / intro_track: full paths of music track 2 (story through the outro) and track 1 (intro). Leave both
      empty and the tool finds them itself: it looks in <project_dir>/music (also Music, audio, and the folder itself)
      for files named after the storyboard's two songs.
    intro_seconds: how long the intro runs. 0 = the storyboard's beats before the switch to track 2.
    intro_from: where in track 1 the intro starts, in seconds. 0 = the song's own opening.
    length: the film length wanted, e.g. '9:00'. Empty = the storyboard's own (project.length), else the two songs as
      they are. When the songs are shorter, a stretch of whole bars from the body of track 2 is repeated to reach it;
      each repeat point gets a 'MUSIC REPEAT' marker the editor should listen across.
    app: 'final-cut' or 'premiere'. Empty = this editor's app from the plugin settings.
    shape: 'wedding' or 'corporate'. Empty = from the storyboard's shoot type.

    What it makes: 'SDE Music.wav' (track 1 cut to the intro length and ended on a downbeat, then track 2, joined into
    one file; the originals are untouched) and 'SDE Guide.fcpxml'. In Final Cut Pro (File > Import > XML) the project
    opens with that one music clip as the primary storyline, the markers on it (sections, storyboard beats, cut
    points), and two rows of switched-off label clips above it. The editor connects footage with Q.

    If 'music' in the result says a song was not found, tell the editor which songs to download (result 'wanted' has
    the names and Artlist links) and into which folder, then run again. Without music the guide is timed by the
    storyboard alone, on a gap. Read the warnings to the editor before they import. About half a minute per song.
    """
    import markers
    proj = Path(project_dir).expanduser()
    if not proj.is_dir():
        return {"error": f"Project folder not found: {proj}"}
    for label, p in (("main_track", main_track), ("intro_track", intro_track), ("storyboard", storyboard)):
        if p and not Path(p).expanduser().is_file():
            return {"error": f"{label} not found: {p}"}
    which = (app or _nle()).lower().replace("_", "-")
    if which == "resolve":
        return {"error": "The SDE guide is written for Final Cut Pro and Premiere Pro only for now. Pass app='final-cut' or app='premiere'."}
    if which not in ("premiere", "final-cut", "both"):
        which = "final-cut"
    sb = str(Path(storyboard).expanduser()) if storyboard else markers.find_storyboard(proj)
    main = str(Path(main_track).expanduser()) if main_track else None
    intro = str(Path(intro_track).expanduser()) if intro_track else None
    music_note, wanted = "", {}
    try:
        sbd = markers.load_storyboard(sb) if sb else None
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}
    if sbd:
        sm = (sbd["project"].get("music") or {})
        wanted = {"track_1_intro": sm.get("t1") or {}, "track_2_story": sm.get("t2") or {}}
    if not main:
        found = markers.find_music(proj, sbd)
        main, intro = found["main"], intro or found["intro"]
        if not main:
            music_note = f"No music found in {', '.join(found['looked_in']) or str(proj)}. Download the storyboard's songs into {proj / 'music'} and run again; until then the storyboard alone times the guide."
        elif wanted.get("track_1_intro", {}).get("name") and not intro:
            music_note = f"Track 2 found ({Path(main).name}) but not track 1 ({wanted['track_1_intro']['name']}). Download it into {proj / 'music'} and run again, or the whole film runs on track 2."
    if not sb and not main:
        return {"error": "Nothing to build from. Save the storyboard export (Buwan Storyboard page > Export > JSON) in the project folder with 'storyboard' in its name, or put the music in <project>/music."}
    try:
        plan = markers.run(main, intro if main else None, sb, str(proj / "edit" / "sde-guide"), which, None, shape or None, intro_seconds or None, intro_from or 0.0, length or None)
    except Exception as e:  # unreadable audio, a storyboard that is not an export, ffmpeg missing
        return {"error": f"{type(e).__name__}: {e}"}
    j = plan.get("music_join")
    return {
        "name": plan["name"], "shape": plan["shape"], "timed_by": plan["timed_by"], "length": markers._mmss(plan["total_s"]), "app": which,
        "storyboard_used": sb or "none found: the guide carries the shape only",
        "music": {"track_1": intro if main else None, "track_2": main, "joined_file": j["bed"] if j else None,
                  "extended": plan["music_extend"]["note"] if plan.get("music_extend") else None,
                  "intro": f"track 1 from {markers._mmss(j['intro_from'])} to {markers._mmss(j['intro_to'])} ({j['intro_len']:.0f} s)" if j else None, "note": music_note},
        "wanted": wanted,
        "import": plan["files"].get("final_cut") or plan["files"].get("premiere"), "files": plan["files"], "warnings": ([music_note] if music_note else []) + plan["notes"], "stats": plan["stats"],
        "sections": [{"at": markers._mmss(m["t"]), "tc": m["tc"], "seconds": round(m["dur"]) if m["dur"] else None, "section": m["name"]}
                     for m in plan["markers"] if m["kind"] in ("section", "point")],
        "beats": [{"at": markers._mmss(l["t"]), "seconds": round(l["dur"]), "beat": l["text"], "must": l["must"]} for l in sorted(plan["labels"], key=lambda l: l["t"]) if l["kind"] == "beat"],
        "next": "Tell the editor the warnings, then import: on a Mac, running  open -a 'Final Cut Pro' '<the import file>'  opens Final Cut Pro's import dialog for it. After they import, call log_activity with step 'SDE markers'.",
    }


# ---------- storyboard ----------
@mcp.tool()
def get_storyboard(project_dir: str = "", path: str = "") -> dict:
    """Read a Buwan Storyboard export (the Storyboard page's Export > JSON, saved in the project folder).

    Give project_dir (the newest export in it is used) or the file's path. Returns the project details, the two music
    tracks picked, the beats in order (deleted ones left out), and what is still open (no music, unapproved beats).
    """
    import markers
    f = path or (markers.find_storyboard(project_dir) if project_dir else None)
    if not f or not Path(f).expanduser().is_file():
        return {"error": "No storyboard export found. On the Buwan Storyboard page use Export > JSON and save the file in the project folder (its name must contain 'storyboard')."}
    try:
        sb = markers.load_storyboard(Path(f).expanduser())
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}
    proj, beats = sb["project"], sb["beats"]
    music = proj.get("music") or {}
    open_items = []
    for key, label in (("t1", "track 1 (intro)"), ("t2", "track 2 (story)")):
        if not (music.get(key) or {}).get("name"):
            open_items.append(f"No song picked for {label}.")
    not_ok = sum(1 for b in beats if not b.get("ok"))
    if not_ok:
        open_items.append(f"{not_ok} of {len(beats)} beats are not approved yet.")
    return {
        "file": str(f), "exported_by": sb.get("by", ""), "exported_at": sb.get("at", ""),
        "project": {k: proj.get(k, "") for k in ("title", "client", "type", "film", "date", "venue", "brief")},
        "music": {"track_1_intro": music.get("t1") or {}, "track_2_story": music.get("t2") or {}},
        "beats": [{"n": i + 1, "kind": b.get("kind", ""), "story": b.get("story", ""), "speaker": b.get("speaker", ""), "words": b.get("words", ""), "tc": b.get("tc", ""),
                   "shot": b.get("shot", ""), "pace": b.get("pace", ""), "must": bool(b.get("must")), "approved": bool(b.get("ok")),
                   **({"card": b.get("tpl"), "text": (b.get("slots") or {}).get("main", "")} if b.get("kind") == "card" else {})} for i, b in enumerate(beats)],
        "open": open_items,
    }


# ---------- brand ----------
@mcp.tool()
def get_brand_kit(shoot_type: str = "wedding") -> dict:
    """The Buwan brand kit: palette, fonts, logo, looks (LUTs), audio and timeline specs, with full file paths on this
    machine. shoot_type: wedding, prenup, corporate or commercial (corporate and commercial drop the script face).
    Use it before making any title, caption, graphic or page for the studio."""
    kit = json.loads((ROOT / "kit" / "brand.json").read_text(encoding="utf-8"))
    st = shoot_type.lower().strip()
    kit["for_this_shoot"] = {"shoot_type": st, **kit["by_shoot_type"].get(st, kit["by_shoot_type"]["wedding"])}
    for f in kit["fonts"].values():
        f["paths"] = [str(ROOT / "kit" / "fonts" / n) for n in f.pop("files")]
    if not kit["for_this_shoot"]["accent_script"]:
        kit["fonts"]["accent"]["use"] = "NOT for this shoot type"
    kit["logo"]["paths"] = [str(ROOT / "kit" / "logo" / n) for n in kit["logo"].pop("files")]
    kit["looks"]["paths"] = {k: str(ROOT / "kit" / "luts" / v) for k, v in kit["looks"].items() if str(v).endswith(".cube")}
    kit["components"] = str(ROOT / "reference" / "video-kit.html")
    return kit


# ---------- edit log (Notion + a local copy in the project) ----------
def _notion(method: str, path: str, body: dict | None = None) -> dict:
    token = _env("BUWAN_NOTION_TOKEN", "CLAUDE_PLUGIN_OPTION_NOTION_TOKEN", "NOTION_TOKEN")
    if not token:
        raise RuntimeError("no Notion token (plugin setting 'Notion token' is empty)")
    cfg = _studio()["notion"]
    req = urllib.request.Request("https://api.notion.com/v1" + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": f"Bearer {token}", "Notion-Version": cfg["api_version"], "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")[:300]
        hint = " Share the Edit Log database with the integration (database > ... > Connections)." if e.code in (403, 404) else ""
        raise RuntimeError(f"Notion {e.code}: {detail}{hint}") from None
    except urllib.error.URLError as e:
        raise RuntimeError(f"Notion not reachable: {e.reason}") from None


def _txt(s: str) -> list[dict]:
    s = s or ""
    return [{"type": "text", "text": {"content": s[i:i + 1900]}} for i in range(0, len(s), 1900)][:20] or []


def _plain(prop: dict) -> str:
    if not prop:
        return ""
    t = prop.get("type")
    if t in ("title", "rich_text"):
        return "".join(x.get("plain_text", "") for x in prop.get(t, []))
    if t == "select":
        return (prop.get("select") or {}).get("name", "")
    if t == "created_time":
        return prop.get("created_time", "")
    return ""


def _local_log(project_dir: str) -> Path | None:
    p = Path(project_dir).expanduser() if project_dir else None
    return (p / "edit" / "activity-log.jsonl") if p and p.is_dir() else None


@mcp.tool()
def log_activity(project: str, step: str, notes: str, status: str = "Done", project_dir: str = "") -> dict:
    """Write one line to the studio's shared Edit Log so every editor's Claude knows what happened on a project.
    Call it when a pipeline step finishes, when work stops for the day, or when something blocks.

    project: the project folder NAME (e.g. '2026-12-14_Juannie-Christian_wedding'), the same for every editor.
    step: Intake, Basics, Multicam, Story-Lock, SDE markers, Rough cut, Audio, Grade, Graphics, SFX, Review, Export, Delivered or Note.
    notes: what was done, what is next, anything the next editor must know. Plain sentences.
    status: Done, In progress, Blocked or Handoff.
    project_dir: the project folder's full path, if known; a copy of the line is kept in <project_dir>/edit/activity-log.jsonl.
    """
    cfg = _studio()["notion"]
    pick = lambda v, opts, default: next((o for o in opts if o.lower() == (v or "").strip().lower()), default)
    step, status = pick(step, cfg["steps"], "Note"), pick(status, cfg["statuses"], "Done")
    editor, app = _editor() or "unknown editor", cfg["apps"].get(_nle(), "")
    now = datetime.now(timezone.utc).astimezone()
    entry = {"at": now.isoformat(timespec="seconds"), "project": project.strip(), "editor": editor, "app": app, "step": step, "status": status, "notes": notes.strip()}
    out: dict = {"entry": entry}
    lf = _local_log(project_dir)
    if lf:
        lf.parent.mkdir(parents=True, exist_ok=True)
        with lf.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        out["local_copy"] = str(lf)
    props = {"Entry": {"title": _txt(f"{project.strip()} · {step} · {editor}")}, "Project": {"rich_text": _txt(project.strip())}, "Editor": {"rich_text": _txt(editor)},
             "Step": {"select": {"name": step}}, "Status": {"select": {"name": status}}, "Notes": {"rich_text": _txt(notes.strip())}}
    if app:
        props["App"] = {"select": {"name": app}}
    try:
        page = _notion("POST", "/pages", {"parent": {"database_id": cfg["edit_log_database_id"]}, "properties": props})
        out["notion"] = "saved"
        out["url"] = page.get("url", "")
    except RuntimeError as e:
        out["notion"] = f"NOT saved to the shared log: {e}"
        out["tell_the_editor"] = "The shared Edit Log was not updated" + (", only the copy in the project folder." if lf else " and no local copy was written (no project_dir).")
    return out


@mcp.tool()
def project_status(project: str = "", limit: int = 10, project_dir: str = "") -> dict:
    """The latest lines of the studio's shared Edit Log. Call it at the start of work on a project to see where the
    last editor stopped. project: the project folder name (part of it is enough). Empty = the latest lines across all
    projects. If Notion cannot be reached, falls back to the copy in <project_dir>/edit/activity-log.jsonl."""
    cfg = _studio()["notion"]
    limit = max(1, min(int(limit or 10), 50))
    body: dict = {"page_size": limit, "sorts": [{"timestamp": "created_time", "direction": "descending"}]}
    if project.strip():
        body["filter"] = {"property": "Project", "rich_text": {"contains": project.strip()}}
    try:
        res = _notion("POST", f"/databases/{cfg['edit_log_database_id']}/query", body)
        rows = [{"at": _plain(p["properties"].get("Logged")) or p.get("created_time", ""), "project": _plain(p["properties"].get("Project")), "editor": _plain(p["properties"].get("Editor")),
                 "app": _plain(p["properties"].get("App")), "step": _plain(p["properties"].get("Step")), "status": _plain(p["properties"].get("Status")),
                 "notes": _plain(p["properties"].get("Notes"))} for p in res.get("results", [])]
        return {"source": "shared Edit Log (Notion)", "log": cfg["edit_log_url"], "entries": rows, "note": "" if rows else "No entries yet for this project."}
    except RuntimeError as e:
        lf = _local_log(project_dir)
        rows = []
        if lf and lf.is_file():
            for line in lf.read_text(encoding="utf-8").splitlines()[-limit:]:
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    continue
        return {"source": "local copy only (this machine)", "problem": str(e), "entries": rows[::-1],
                "tell_the_editor": "The shared Edit Log could not be read, so work by other editors is not shown."}


# ---------- studio ----------
@mcp.tool()
def studio_info() -> dict:
    """Which Buwan plugin version this machine runs, this editor's settings, and the studio's reference pages.
    The rules come from the GitHub repo Buwan-Films/buwan-claude; an editor updates with
    '/plugin marketplace update buwan-films' and a restart of Claude Code."""
    pl = _plugin()
    token = bool(_env("BUWAN_NOTION_TOKEN", "CLAUDE_PLUGIN_OPTION_NOTION_TOKEN", "NOTION_TOKEN"))
    return {"plugin": pl["name"], "version": pl["version"], "repository": pl.get("repository", ""), "update": "/plugin marketplace update buwan-films, then restart Claude Code",
            "editor": _editor() or "(not set: set 'Editor name' in the plugin settings)", "app": _nle(), "edit_log": _studio()["notion"]["edit_log_url"],
            "notion_token": "set" if token else "NOT set: log_activity keeps only a local copy until the plugin setting 'Notion token' is filled",
            "reference_pages": {p.stem: str(p) for p in sorted((ROOT / "reference").glob("*.html"))}}


if __name__ == "__main__":
    mcp.run()

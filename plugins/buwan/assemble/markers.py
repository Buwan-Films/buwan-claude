"""SDE guide markers: the Buwan SDE shape laid onto the music the editor picked.

No clips are placed. The output is a sequence (Premiere Pro) or a project (Final Cut Pro) that holds the music and
named markers; the editor cuts the film by hand against them.

  in    track 1 (intro, optional) + track 2 (story through the outro), and the storyboard export (optional)
  out   sde-markers.json   the plan (every marker, in seconds and record timecode)
        sde-guide.md       the same as a sheet to read next to the timeline
        SDE Guide.xml      Premiere Pro (File > Import): sequence with the music and sequence markers
        SDE Guide.fcpxml   Final Cut Pro (File > Import > XML): project with the music in the primary storyline
                           and the markers on the music, so they stay put while video is connected above

The shape is the measured reference in reference/sde-reference.html (house rules, "The SDE shape"):
cold open, letter first, peak 1, drop-out, letter with the ceremony as punctuation, build 2, reactions,
the vow held, peak 2 with the kiss, resolve, one final hold, title and logo last.
Peaks come from the song itself, never from the reference film's timestamps.
"""
from __future__ import annotations

import json
from fractions import Fraction
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np

from common import SEQ_FPS, Clip, file_url, frames, log, probe_clip, save_json, tc

# Reference proportions of the stretch between the end of peak 1's drop-out and the climb into peak 2.
MID_SPLIT = [("LETTER", 62.0), ("BUILD2", 53.0), ("REACT", 23.0), ("VOW", 68.0)]
DROP_OUT_S = 10.0
CLIMB_S = 14.0        # entrance run before the 30 s burst of peak 2
FINAL_HOLD_S = 27.0
TITLE_S = 10.0
LOGO_S = 4.0
MIN_FILM_S = 150.0

# code: (marker name, what the editor does there, Premiere colour, Final Cut marker type)
SECTIONS = {
    "COLD":   ("COLD OPEN", "4 shots, about 3 s each. No faces of the couple, no speech, no title: a vehicle, the empty venue, a detail, one person alone.", "cyan", "chapter"),
    "LETTER_IN": ("LETTER IN", "First voice is the bride's or groom's letter, not the priest or the host.", "yellow", "todo"),
    "PEAK1":  ("PEAK 1 · BURST", "Hook burst. First look, entourage, about 2.2 s per shot. Rings or invitation insert on the drop.", "red", "chapter"),
    "DROP":   ("DROP-OUT", "3 slow shots right after the burst. Music down about 17 dB.", "white", "chapter"),
    "LETTER": ("LETTER · CEREMONY AS PUNCTUATION", "Letter lines carry it. \"Do you take\" and \"I do\" are cut between the lines, never as their own block. Cut rate halves, music about 15 dB under.", "yellow", "chapter"),
    "BUILD2": ("BUILD 2 · CELEBRATION", "Celebration montage under the homily or a blessing. Energy up, not burst speed (about 2.4 s per shot).", "orange", "chapter"),
    "REACT":  ("REACTIONS", "Breathing room before the vow: faces watching, a parent, a tear. No speech.", "blue", "chapter"),
    "VOW":    ("VOW HOLD", "The centre of the film. Two-shot of the couple, 3 to 4 s per shot, at most two cutaways. No b-roll churn under the vow lines.", "purple", "chapter"),
    "CLIMB":  ("CLIMB TO PEAK 2", "Music climbs. Bride's entrance or the walk in.", "orange", "chapter"),
    "PEAK2":  ("PEAK 2 · BURST", "The burst. Entrance, reception reveal, first dance, parents. About 1.5 s per shot, at least 15 cuts in 30 s.", "red", "chapter"),
    "KISS":   ("KISS", "The kiss goes here, on the peak, even if that is out of order.", "red", "todo"),
    "RESOLVE": ("RESOLVE", "Tears, the doors, the walk out. Final wishes. Slow.", "blue", "chapter"),
    "HOLD":   ("FINAL HOLD", "One shot, no cuts, to the end. The last 2 or 3 vow lines over it.", "purple", "chapter"),
    "TITLE":  ("TITLE", "Wedding title (07.09) over the hold. The title closes an SDE.", "green", "todo"),
    "LOGO":   ("LOGO END CARD", "Logo end card (06.08), the very last shot.", "green", "todo"),
}
# Premiere marker colours as ARGB, in the order of its marker colour menu.
PPRO_ARGB = {"green": 0xFF718637, "red": 0xFFD22C36, "purple": 0xFFAF8BB1, "orange": 0xFFE96F24, "yellow": 0xFFD0A12B,
             "white": 0xFFFFFFFF, "blue": 0xFF428DFC, "cyan": 0xFF19F4D6}

STORY_TO_SECTION = {
    "welcome remarks": "LETTER", "about the bride": "LETTER", "about the groom": "LETTER", "power statements": "LETTER",
    "first looks": "PEAK1", "vows": "VOW", "kiss": "KISS", "final wishes": "RESOLVE",
}


# ---------- storyboard ----------
def load_storyboard(path: str | Path) -> dict:
    """Read a Buwan Storyboard export (the page's Export > JSON). Returns {project, beats} with deleted beats dropped."""
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(d, dict) or not isinstance(d.get("beats"), list):
        raise ValueError(f"{path} is not a Buwan Storyboard export (no beats).")
    beats = [b for b in d["beats"] if isinstance(b, dict) and not b.get("deleted") and not b.get("out")]
    return {"project": d.get("project") or {}, "beats": beats, "by": d.get("by", ""), "at": d.get("at", "")}


def find_storyboard(project: str | Path) -> str | None:
    """The newest Buwan Storyboard export in the project folder (top level, edit/ or storyboard/)."""
    proj = Path(project)
    found = []
    for d in (proj, proj / "edit", proj / "storyboard"):
        if d.is_dir():
            found += [f for f in d.glob("*.json") if "storyboard" in f.name.lower()]
    for f in sorted(found, key=lambda f: f.stat().st_mtime, reverse=True):
        try:
            if json.loads(f.read_text(encoding="utf-8")).get("src") == "buwan-storyboard":
                return str(f)
        except (ValueError, OSError, AttributeError):
            continue
    return None


def _beat_line(n: int, b: dict) -> str:
    if b.get("kind") == "card":
        s = b.get("slots") or {}
        return f"#{n} card ({b.get('tpl', '')}): {s.get('main', '')}".strip()
    if b.get("words"):
        who = f"{b.get('speaker')}: " if b.get("speaker") else ""
        t = f" [{b['tc']}]" if b.get("tc") else ""
        return f"#{n} {who}\"{b['words'].strip()}\"{t}"
    return f"#{n} {b.get('kind', 'shot')}: {(b.get('shot') or '').strip()}"


def assign_beats(sb: dict | None) -> dict[str, list[str]]:
    """Storyboard beats -> the section each one belongs to. Order inside a section is the storyboard's order."""
    out: dict[str, list[str]] = {}
    if not sb:
        return out
    beats = sb["beats"]
    n_total = len(beats)
    vow_idx = [i for i, b in enumerate(beats) if (b.get("story") or "").strip().lower() == "vows"]
    first_vow = vow_idx[0] if vow_idx else int(n_total * 0.6)
    last_montage_hold = max((i for i, b in enumerate(beats) if b.get("kind") == "montage" and b.get("pace") == "hold"), default=-1)
    for i, b in enumerate(beats):
        story = (b.get("story") or "").strip().lower()
        kind, pace = b.get("kind"), b.get("pace")
        if kind == "card":
            code = {"title": "TITLE", "end": "LOGO"}.get(b.get("tpl"), "RESOLVE")
        elif story in STORY_TO_SECTION:
            code = STORY_TO_SECTION[story]
        elif kind == "montage" and pace == "burst":
            code = "PEAK1" if i < first_vow and i < n_total * 0.5 else "PEAK2"
        elif kind == "montage" and pace == "hold":
            code = "COLD" if i == 0 else ("HOLD" if i == last_montage_hold and i > first_vow else "REACT")
        elif kind == "montage":
            code = "BUILD2"
        else:
            code = "LETTER" if i < first_vow else "RESOLVE"
        out.setdefault(code, []).append(_beat_line(i + 1, b))
    return out


# ---------- music -> shape ----------
def _best_window(energy: list[float], lo_s: float, hi_s: float, win_s: float = 30.0) -> float | None:
    """Start (s) of the loudest win_s window that fits inside [lo_s, hi_s]. energy is 10 Hz."""
    e = np.asarray(energy, dtype=float)
    w = int(win_s * 10)
    lo, hi = int(max(0, lo_s) * 10), int(min(len(e) / 10, hi_s) * 10) - w
    if w <= 0 or hi < lo or len(e) < w:
        return None
    sums = np.convolve(e, np.ones(w), mode="valid")
    return float(lo + int(np.argmax(sums[lo:hi + 1]))) / 10


def _snap(t: float, grid: list[float], tol: float = 2.5) -> float:
    if not grid:
        return t
    g = min(grid, key=lambda b: abs(b - t))
    return g if abs(g - t) <= tol else t


def _every(beats: list[float], t0: float, t1: float, target_s: float) -> list[float]:
    """Cut points between t0 and t1: every n-th beat, n chosen so the shot length is closest to target_s."""
    inside = [b for b in beats if t0 - 1e-3 <= b < t1 - 0.4]
    if len(inside) < 3:
        return [round(t0 + i * target_s, 3) for i in range(1, int((t1 - t0) / target_s))]
    period = float(np.median(np.diff(inside)))
    n = max(1, min(8, int(round(target_s / period))))
    return [round(b, 3) for b in inside[::n][1:]]


def build_plan(music: dict, storyboard: dict | None = None, name: str = "SDE Guide") -> dict:
    """music: music.analyse_tracks() output ({'main': {...}, 'intro': {...}?}). Returns the marker plan."""
    main, intro = music["main"], music.get("intro")
    fr = lambda t: frames(t) / float(SEQ_FPS)  # onto the 23.976 frame grid
    T2 = fr(intro["duration"]) if intro else 0.0
    T = fr(T2 + main["duration"])
    beats = ([b for b in intro["beats"]] if intro else []) + [T2 + b for b in main["beats"]]
    bars = ([b for b in intro["bars"]] if intro else []) + [T2 + b for b in main["bars"]]
    hits = ([h for h in intro.get("hits", [])] if intro else []) + [T2 + h for h in main.get("hits", [])]
    notes: list[str] = []
    if T < MIN_FILM_S:
        notes.append(f"WARN: the music runs {T:.0f}s. The two-peak shape needs about {MIN_FILM_S:.0f}s or more; sections below are squeezed.")

    # peak 1
    if intro:
        p1 = _best_window(intro["energy_10hz"], 8.0, intro["duration"], min(30.0, max(12.0, intro["duration"] - 10.0)))
        p1_len = min(30.0, max(12.0, intro["duration"] - 10.0))
        if p1 is None:
            p1, p1_len = max(8.0, T2 * 0.4), max(8.0, T2 * 0.5)
    else:
        p1 = _best_window(main["energy_10hz"], 13.0, max(50.0, T * 0.35))
        p1_len = 30.0
        if p1 is None:
            p1 = min(26.0, T * 0.1)
    p1 = _snap(p1, bars)
    p1_end = _snap(min(p1 + p1_len, T * 0.4), bars)

    # peak 2 (always on track 2)
    lo = max(p1_end - T2 + 45.0, (T * 0.55) - T2)
    hi = main["duration"] - (FINAL_HOLD_S + 8.0)
    p2m = _best_window(main["energy_10hz"], lo, hi)
    if p2m is None:
        p2m = max(0.0, T * 0.72 - T2)
        notes.append("WARN: no room for a clear second peak after the first one. Peak 2 is placed at about 72% of the runtime; check it by ear.")
    p2 = _snap(T2 + p2m, bars)
    p2_end = _snap(p2 + 30.0, bars)
    e = np.asarray(main["energy_10hz"], dtype=float)
    seg = lambda a, b: float(e[int(max(0, a - T2) * 10):max(int(max(0, a - T2) * 10) + 1, int(max(0, b - T2) * 10))].mean()) if len(e) else 0.0
    climb = _snap(max(p1_end + DROP_OUT_S + 20.0, p2 - CLIMB_S), bars)

    # the stretch between the two peaks
    drop_end = _snap(p1_end + DROP_OUT_S, bars, 2.0)
    span = climb - drop_end
    split = MID_SPLIT if span >= 90 else [("LETTER", 1.0), ("VOW", 1.0)]
    if span < 90:
        notes.append("The stretch between the peaks is short, so it is only the letter and the vow hold (no second build, no reactions section).")
    total_w = sum(w for _, w in split)
    mids, t = [], drop_end
    for i, (code, w) in enumerate(split):
        t1 = climb if i == len(split) - 1 else _snap(t + span * w / total_w, bars)
        mids.append((code, t, t1))
        t = t1

    # ending
    hold = _snap(max(p2_end + 6.0, T - FINAL_HOLD_S), bars, 1.5)
    if T - hold < 20:
        notes.append(f"WARN: only {T - hold:.0f}s left for the final hold after peak 2 (house rule: 25 to 30 s). Pick a longer track 2 or one with an earlier peak.")
    title = max(hold + 2.0, T - TITLE_S)
    logo = max(title + 1.0, T - LOGO_S)
    kiss_hits = [h for h in hits if p2 + 15.0 <= h <= min(p2_end + 12.0, hold - 2.0)]
    kiss = _snap(kiss_hits[-1] if kiss_hits else p2_end - 2.0, bars, 1.5)
    if kiss >= p2_end:  # keep it inside the burst
        kiss = max([b for b in bars if p2 < b < p2_end - 0.5] or [p2_end - 2.0])

    assigned = assign_beats(storyboard)
    marks: list[dict] = []

    def sec(code, t0, t1=None):
        nm, what, color, fkind = SECTIONS[code]
        marks.append({"code": code, "kind": "section" if t1 else "point", "t": round(fr(t0), 3), "dur": round(fr(t1) - fr(t0), 3) if t1 else 0.0,
                      "name": nm, "note": what, "color": color, "fcp": fkind, "storyboard": assigned.get(code, [])})

    def cuts(code, t0, t1, target, label):
        pts = _every(beats, t0, t1, target)
        for i, p in enumerate(pts, start=2):
            marks.append({"code": code, "kind": "cut", "t": round(fr(p), 3), "dur": 0.0, "name": f"{label} {i}", "note": "", "color": "white", "fcp": "std", "storyboard": []})
        return len(pts) + 1

    cold_end = min(13.0, max(6.0, p1 - 4.0))
    letter_in = _snap(cold_end, bars, 1.5)
    sec("COLD", 0.0, letter_in)
    n_cold = cuts("COLD", 0.0, letter_in, letter_in / 4.0, "open shot")
    sec("LETTER_IN", letter_in)
    sec("PEAK1", p1, p1_end)
    n_p1 = cuts("PEAK1", p1, p1_end, 2.2, "cut")
    sec("DROP", p1_end, drop_end)
    cuts("DROP", p1_end, drop_end, (drop_end - p1_end) / 3.0, "slow shot")
    for code, a, b in mids:
        sec(code, a, b)
        if code == "BUILD2":
            cuts(code, a, b, 2.4, "cut")
        elif code == "VOW":
            cuts(code, a, b, 3.5, "vow shot")
    sec("CLIMB", climb, p2)
    sec("PEAK2", p2, p2_end)
    n_p2 = cuts("PEAK2", p2, p2_end, 1.5, "cut")
    sec("KISS", kiss)
    sec("RESOLVE", p2_end, hold)
    sec("HOLD", hold, T)
    sec("TITLE", title)
    sec("LOGO", logo)
    marks.sort(key=lambda m: (m["t"], 0 if m["kind"] != "cut" else 1))
    for m in marks:
        m["tc"] = tc(m["t"])

    # does the song fit the shape?
    if n_p2 < 15:
        notes.append(f"WARN: peak 2 has {n_p2} shots in 30 s on this tempo (house rule: at least 15). Cut on the half beat there, or pick a faster track.")
    vow = next(((a, b) for c, a, b in mids if c == "VOW"), None)
    if vow and vow[0] >= T2 and seg(*vow) > 0.75 * max(seg(p2, p2_end), 1e-6):
        notes.append("WARN: the music under the vow hold is almost as loud as peak 2. Duck it about 15 dB there, or move the vow to a quieter stretch by ear.")
    if not intro and seg(p1, p1_end) < 0.6 * max(seg(p2, p2_end), 1e-6):
        notes.append("Peak 1 is clearly softer than peak 2 on this track. That is fine; keep the first burst shorter if it does not carry.")

    sb_proj = (storyboard or {}).get("project", {})
    sb_music = sb_proj.get("music") or {}
    for key, tr in (("t1", intro), ("t2", main)):
        want = sb_music.get(key) or {}
        if tr and want.get("bpm"):
            try:
                if abs(float(want["bpm"]) - tr["tempo_bpm"]) > 6 and abs(float(want["bpm"]) * 2 - tr["tempo_bpm"]) > 6 and abs(float(want["bpm"]) - tr["tempo_bpm"] * 2) > 6:
                    notes.append(f"WARN: the storyboard says track {key[1]} is {want['bpm']} bpm; this file measures {tr['tempo_bpm']:.0f} bpm. Is it the same song?")
            except ValueError:
                pass
    if storyboard and (sb_proj.get("film") or "SDE").upper() != "SDE":
        notes.append(f"The storyboard is a {sb_proj.get('film')} film. These markers follow the SDE shape.")

    tracks = []
    if intro:
        tracks.append({"path": intro["path"], "at": 0.0, "dur": round(T2, 3), "name": "Music 1 (intro)", "tempo_bpm": intro["tempo_bpm"], "storyboard": (sb_music.get("t1") or {}).get("name", "")})
    tracks.append({"path": main["path"], "at": round(T2, 3), "dur": round(T - T2, 3), "name": "Music 2 (story)", "tempo_bpm": main["tempo_bpm"], "storyboard": (sb_music.get("t2") or {}).get("name", "")})
    return {
        "v": 1, "name": name, "fps": "23.976", "start_tc": "01:00:00:00", "total_s": round(T, 3), "tracks": tracks, "markers": marks, "notes": notes,
        "storyboard": {"title": sb_proj.get("title", ""), "client": sb_proj.get("client", ""), "date": sb_proj.get("date", ""), "beats": len((storyboard or {}).get("beats", []))} if storyboard else None,
        "stats": {"sections": sum(1 for m in marks if m["kind"] == "section"), "cut_marks": sum(1 for m in marks if m["kind"] == "cut"),
                  "cold_open_shots": n_cold, "peak1_shots": n_p1, "peak2_shots": n_p2, "final_hold_s": round(T - hold, 1)},
    }


# ---------- writers ----------
def _mmss(t: float) -> str:
    return f"{int(t // 60)}:{int(t % 60):02d}"


def write_guide_md(plan: dict, out: str | Path) -> str:
    L = [f"# {plan['name']}", ""]
    sb = plan.get("storyboard")
    if sb:
        L.append(f"Storyboard: {sb.get('title') or sb.get('client') or 'untitled'} ({sb['beats']} beats)")
    L.append(f"Length {_mmss(plan['total_s'])} at 23.976. Record timecode starts 01:00:00:00. No clips are placed: cut by hand to these markers.")
    L.append("")
    for t in plan["tracks"]:
        L.append(f"- {t['name']}: `{Path(t['path']).name}`, {t['tempo_bpm']:.0f} bpm, in at {_mmss(t['at'])}" + (f" (storyboard: {t['storyboard']})" if t.get("storyboard") else ""))
    if plan["notes"]:
        L += ["", "## Check first", ""] + [f"- {n}" for n in plan["notes"]]
    L += ["", "## Sections", "", "| At | Timecode | Length | Marker | What goes here |", "|---|---|---|---|---|"]
    for m in plan["markers"]:
        if m["kind"] == "cut":
            continue
        L.append(f"| {_mmss(m['t'])} | {m['tc']} | {(str(round(m['dur'])) + ' s') if m['dur'] else ''} | **{m['name']}** | {m['note']} |")
    if any(m["storyboard"] for m in plan["markers"]):
        L += ["", "## Storyboard beats by section", ""]
        for m in plan["markers"]:
            if m["storyboard"]:
                L += [f"**{m['name']}** ({_mmss(m['t'])})", ""] + [f"- {b}" for b in m["storyboard"]] + [""]
    s = plan["stats"]
    L += ["", "## Cut marks", "",
          f"White markers are suggested cut points on the beat: {s['cold_open_shots']} shots in the cold open, {s['peak1_shots']} in peak 1, "
          f"{s['peak2_shots']} in peak 2, plus the drop-out, build 2 and vow shots. Everywhere else, cut to the speech.", ""]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text("\n".join(L), encoding="utf-8")
    return str(out)


def _marker_text(m: dict, limit: int = 420) -> str:
    txt = m["note"]
    if m["storyboard"]:
        txt += " STORYBOARD: " + " | ".join(m["storyboard"])
    return txt if len(txt) <= limit else txt[:limit - 1].rstrip() + "…"


def write_premiere_xml(plan: dict, clips: dict[str, Clip], out: str | Path) -> str:
    """Final Cut 7 XML (xmeml 4), which Premiere Pro imports as a sequence with its markers."""
    rate = "<rate><timebase>24</timebase><ntsc>TRUE</ntsc></rate>"
    total = frames(plan["total_s"])
    n_ch = max((clips[t["path"]].audio_channels or 2) for t in plan["tracks"])
    n_ch = 2 if n_ch >= 2 else 1
    track_xml = [[] for _ in range(n_ch)]
    for i, t in enumerate(plan["tracks"], start=1):
        c = clips[t["path"]]
        ch = 2 if (c.audio_channels or 2) >= 2 and n_ch == 2 else 1
        f_dur = frames(c.duration)
        start, end = frames(t["at"]), frames(t["at"] + t["dur"])
        file_full = (f'<file id="file-{i}"><name>{escape(Path(c.path).name)}</name><pathurl>{escape(file_url(c.path))}</pathurl>{rate}<duration>{f_dur}</duration>'
                     f'<media><audio><samplecharacteristics><depth>16</depth><samplerate>{c.audio_rate}</samplerate></samplecharacteristics>'
                     f'<channelcount>{c.audio_channels or 2}</channelcount></audio></media></file>')
        for k in range(ch):
            links = "".join(f'<link><linkclipref>clip-{i}-{j + 1}</linkclipref><mediatype>audio</mediatype><trackindex>{j + 1}</trackindex><clipindex>{i}</clipindex></link>' for j in range(ch)) if ch > 1 else ""
            track_xml[k].append(
                f'<clipitem id="clip-{i}-{k + 1}"><name>{escape(t["name"])}</name><enabled>TRUE</enabled><duration>{f_dur}</duration>{rate}'
                f'<start>{start}</start><end>{end}</end><in>0</in><out>{end - start}</out>'
                f'{file_full if k == 0 else f"<file id=\"file-{i}\"/>"}'
                f'<sourcetrack><mediatype>audio</mediatype><trackindex>{k + 1}</trackindex></sourcetrack>{links}</clipitem>')
    audio_tracks = "".join(f'<track>{"".join(items)}<enabled>TRUE</enabled><locked>FALSE</locked><outputchannelindex>{k + 1}</outputchannelindex></track>' for k, items in enumerate(track_xml))
    markers = []
    for m in plan["markers"]:
        a = frames(m["t"])
        b = frames(m["t"] + m["dur"]) if m["dur"] else -1
        markers.append(f'<marker><comment>{escape(_marker_text(m))}</comment><name>{escape(m["name"])}</name><in>{a}</in><out>{b}</out>'
                       f'<pproColor>{PPRO_ARGB.get(m["color"], PPRO_ARGB["white"])}</pproColor></marker>')
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n<xmeml version="4">'
           f'<sequence id="buwan-sde-guide"><name>{escape(plan["name"])}</name><duration>{total}</duration>{rate}'
           f'<timecode>{rate}<string>01:00:00:00</string><frame>86400</frame><displayformat>NDF</displayformat></timecode>'
           f'<media><video><format><samplecharacteristics>{rate}<width>1920</width><height>1080</height><anamorphic>FALSE</anamorphic>'
           '<pixelaspectratio>square</pixelaspectratio><fielddominance>none</fielddominance></samplecharacteristics></format>'
           '<track><enabled>TRUE</enabled><locked>FALSE</locked></track></video>'
           f'<audio><numOutputChannels>2</numOutputChannels><format><samplecharacteristics><depth>16</depth><samplerate>48000</samplerate></samplecharacteristics></format>{audio_tracks}</audio></media>'
           f'{"".join(markers)}</sequence></xmeml>\n')
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(xml, encoding="utf-8")
    return str(out)


def write_fcpxml(plan: dict, clips: dict[str, Clip], out: str | Path, event: str | None = None) -> str:
    """FCPXML 1.11: the music in the primary storyline, the markers on the music clips."""
    from fcpxml import write_plan
    spine = []
    tracks = plan["tracks"]
    for i, t in enumerate(tracks):
        t_end = t["at"] + t["dur"]
        last = i == len(tracks) - 1
        mk = []
        for m in plan["markers"]:
            if t["at"] - 1e-6 <= m["t"] < t_end - 1e-6 or (last and m["t"] >= t_end - 1e-6):
                rel = min(m["t"] - t["at"], t["dur"] - 1 / 24)
                label = m["name"] if m["kind"] == "cut" else f'{m["name"]}{(" (" + str(round(m["dur"])) + " s)") if m["dur"] else ""}: {_marker_text(m, 300)}'
                mk.append({"t": max(0.0, rel), "name": label, "chapter": m["fcp"] == "chapter", "todo": m["fcp"] == "todo"})
        spine.append({"clip": t["path"], "in": 0.0, "out": t["dur"], "at": t["at"], "dur": t["dur"], "name": t["name"], "role": "music", "markers": mk})
    fplan = {"clips": {p: c for p, c in clips.items()}, "spine": spine, "connected": [], "name": plan["name"],
             "event": event or plan["name"], "include_event_clips": False}
    return write_plan(fplan, str(out))


def run(main: str, intro: str | None, storyboard: str | None, out_dir: str, app: str = "both", name: str | None = None) -> dict:
    """Analyse the music, build the plan and write the files. app: premiere | final-cut | both."""
    from music import analyse_tracks
    out = Path(out_dir)
    sb = load_storyboard(storyboard) if storyboard else None
    title = name or ("SDE Guide" + (f" · {sb['project'].get('client') or sb['project'].get('title')}" if sb and (sb["project"].get("client") or sb["project"].get("title")) else ""))
    mus = analyse_tracks(intro, main)
    plan = build_plan(mus, sb, title)
    clips = {}
    for t in plan["tracks"]:
        p = Path(t["path"])
        c = probe_clip(p, p.parent)
        if c is None:
            raise ValueError(f"Cannot read the music file {p}")
        clips[t["path"]] = c
    files = {"plan": str(out / "sde-markers.json"), "guide": write_guide_md(plan, out / "sde-guide.md")}
    save_json(files["plan"], plan)
    app = (app or "both").lower().replace("_", "-")
    if app in ("premiere", "both"):
        files["premiere"] = write_premiere_xml(plan, clips, out / "SDE Guide.xml")
    if app in ("final-cut", "fcp", "finalcut", "both"):
        files["final_cut"] = write_fcpxml(plan, clips, out / "SDE Guide.fcpxml")
    plan["files"] = files
    return plan


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="SDE guide markers from the music and the storyboard. Places no clips.")
    ap.add_argument("--main", required=True, help="track 2: the story through the outro")
    ap.add_argument("--intro", help="track 1: the intro")
    ap.add_argument("--storyboard", help="Buwan Storyboard export (JSON)")
    ap.add_argument("--out", required=True, help="folder for the guide files, e.g. <project>/edit/sde-guide")
    ap.add_argument("--app", default="both", choices=["premiere", "final-cut", "both"])
    ap.add_argument("--name")
    a = ap.parse_args()
    p = run(a.main, a.intro, a.storyboard, a.out, a.app, a.name)
    log(f"{p['name']}: {_mmss(p['total_s'])}, {p['stats']['sections']} section markers, {p['stats']['cut_marks']} cut marks")
    for n in p["notes"]:
        log(" ", n)
    print(json.dumps(p["files"], indent=1))

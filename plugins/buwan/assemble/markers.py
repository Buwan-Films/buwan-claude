"""SDE guide: the storyboard and the SDE shape laid onto the timeline as labels and markers.

No clips are placed. The editor imports the guide and cuts, grades and finishes the film by hand against it.

  in    the storyboard export (Buwan Storyboard page, Export > JSON)
        track 1 (intro, optional) + track 2 (story through the outro); without music the guide follows the
        storyboard's own order and lengths
  out   SDE Guide.fcpxml   Final Cut Pro (File > Import > XML). The music is the primary storyline (a gap when there
                           is no music). Above it, two rows of switched-off title clips that work as labels: the
                           sections (PEAK 1, KEYNOTE HOLD, ...) and, under them, one label per storyboard beat.
                           The same names are markers on the primary clip, so they are in the timeline index.
        SDE Guide.xml      Premiere Pro (File > Import): sequence with the music and sequence markers (needs music)
        sde-guide.md       the guide as a sheet: every section and beat with its time
        sde-markers.json   the same as data

Two shapes:
  wedding    the measured reference in reference/sde-reference.html (house rules, "The SDE shape")
  corporate  hook burst on the intro track, first voice as track 2 starts, soundbites, the keynote held, reactions,
             the program, a climb, the energy peak with the shout on it, the closing line, the tagline card, the logo
Peaks come from the song itself, never from a reference film's timestamps.
"""
from __future__ import annotations

import json
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

import numpy as np

from common import SEQ_FPS, Clip, file_url, frames, log, probe_clip, rt, run as sh, save_json, tc

DROP_OUT_S = 10.0
CLIMB_S = 14.0        # run-up before the 30 s burst of peak 2

# code: (name, what the editor does there, Premiere colour, Final Cut marker type)
WEDDING_SECTIONS = {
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
CORPORATE_SECTIONS = {
    "COLD":   ("COLD OPEN", "The venue before the guests, about 3 s per shot. No faces, no speech. The intro track is building.", "cyan", "chapter"),
    "LETTER_IN": ("FIRST VOICE", "Track 2 comes in soft under the first line of the film: the committee or the host.", "yellow", "todo"),
    "PEAK1":  ("HOOK BURST", "Event title on the first hit, then arrivals, outfits, poses and shoutouts to the lens. About 2 s per shot, cut on the beat.", "red", "chapter"),
    "DROP":   ("INTRO OUT", "The last hits of the intro: 2 or 3 slower shots, then a breath before track 2.", "white", "chapter"),
    "LETTER": ("WELCOME · SOUNDBITES", "The first voice, the host, the prayer, employee soundbites. Speech carries it; cut b-roll to the lines. Music about 15 dB under.", "yellow", "chapter"),
    "VOW":    ("KEYNOTE HOLD", "The head's message. Hold the speaker 4 s or more per shot, few cutaways, lower third on the first line.", "purple", "chapter"),
    "REACT":  ("REACTIONS", "Faces listening, nods, applause. Exec lines if there are any.", "blue", "chapter"),
    "BUILD2": ("PROGRAM · TOGETHER", "Awards, winners' tables, group photos, the people who ran the night. Energy up, about 2.4 s per shot.", "orange", "chapter"),
    "CLIMB":  ("CLIMB", "Music climbs. Quick single-shot answers to the lens, one per beat.", "orange", "chapter"),
    "PEAK2":  ("ENERGY PEAK", "The burst: the toast, performances, the dance floor. About 1.5 s per shot, at least 15 cuts in 30 s.", "red", "chapter"),
    "KISS":   ("THE SHOUT", "The all-together shout lands here, on the peak. Arms up is the cut point.", "red", "todo"),
    "RESOLVE": ("CLOSING LINE", "One soundbite that ends the film. A callback to the tagline ranks highest.", "blue", "chapter"),
    "HOLD":   ("FINAL HOLD", "One wide of everyone together, no cuts, under the last line.", "purple", "chapter"),
    "TITLE":  ("TAGLINE CARD", "The client's tagline on a quote card. Gold on ink, no script face.", "green", "todo"),
    "LOGO":   ("LOGO END CARD", "Logo end card (06.08), the very last shot.", "green", "todo"),
}
SHAPES = {
    "wedding": {"sections": WEDDING_SECTIONS, "min_s": 150.0, "final_hold_s": 27.0, "title_s": 10.0, "logo_s": 4.0,
                "mid": [("LETTER", 62.0), ("BUILD2", 53.0), ("REACT", 23.0), ("VOW", 68.0)],
                "cuts": {"PEAK1": 2.2, "BUILD2": 2.4, "VOW": 3.5, "PEAK2": 1.5}},
    "corporate": {"sections": CORPORATE_SECTIONS, "min_s": 100.0, "final_hold_s": 14.0, "title_s": 7.0, "logo_s": 3.5,
                  "mid": [("LETTER", 60.0), ("VOW", 50.0), ("REACT", 20.0), ("BUILD2", 50.0)],
                  "cuts": {"PEAK1": 2.1, "BUILD2": 2.4, "VOW": 4.0, "PEAK2": 1.5}},
}
# Premiere marker colours as ARGB, in the order of its marker colour menu.
PPRO_ARGB = {"green": 0xFF718637, "red": 0xFFD22C36, "purple": 0xFFAF8BB1, "orange": 0xFFE96F24, "yellow": 0xFFD0A12B,
             "white": 0xFFFFFFFF, "blue": 0xFF428DFC, "cyan": 0xFF19F4D6}

WEDDING_STORY = {"welcome remarks": "LETTER", "about the bride": "LETTER", "about the groom": "LETTER", "power statements": "LETTER",
                 "first looks": "PEAK1", "vows": "VOW", "kiss": "KISS", "final wishes": "RESOLVE"}
# If a section does not exist in this film (short music, no intro track), its beats go to the next one in this chain.
FALLBACK = {"LETTER_IN": "LETTER", "DROP": "PEAK1", "REACT": "VOW", "BUILD2": "LETTER", "VOW": "LETTER", "CLIMB": "PEAK2", "KISS": "PEAK2",
            "HOLD": "RESOLVE", "RESOLVE": "PEAK2", "COLD": "PEAK1", "TITLE": "HOLD", "LOGO": "TITLE"}
DEFAULT_BEAT_S = {"aroll": 9.0, "broll": 7.0, "montage": 6.0, "card": 4.0}
AUDIO_EXT = {".wav", ".mp3", ".m4a", ".aif", ".aiff", ".flac"}
INTRO_DEFAULT_S = {"corporate": 45.0, "wedding": 60.0}
INTRO_TAIL_S = 1.6    # the intro's last hit rings out over the start of track 2


# ---------- storyboard ----------
def load_storyboard(path: str | Path) -> dict:
    """Read a Buwan Storyboard export. Returns {project, beats}: the film's beats only (deleted and social/BTS beats dropped)."""
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(d, dict) or not isinstance(d.get("beats"), list):
        raise ValueError(f"{path} is not a Buwan Storyboard export (no beats).")
    beats = [b for b in d["beats"] if isinstance(b, dict) and not b.get("deleted") and not b.get("out") and not b.get("social")]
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
    if b.get("speaker") and not b.get("shot"):
        return f"#{n} {b['speaker']} ({b.get('story') or 'speech'})"
    return f"#{n} {b.get('kind', 'shot')}: {(b.get('shot') or '').strip()}"


def _beat_label(n: int, b: dict, limit: int = 58) -> str:
    """The short name drawn on the timeline label."""
    if b.get("kind") == "card":
        txt = f"CARD · {(b.get('slots') or {}).get('main', '') or b.get('tpl', '')}"
    elif b.get("words"):
        txt = f"{b.get('speaker') or 'Speech'} · \"{b['words'].strip()}\""
    elif b.get("speaker") and b.get("kind") in ("aroll", "broll"):
        txt = f"{b['speaker']} · {b.get('story') or 'speech'}"
    else:
        txt = (b.get("shot") or b.get("story") or b.get("kind") or "shot").strip()
    txt = f"{n:02d} {txt}"
    return txt if len(txt) <= limit else txt[:limit - 1].rstrip(" ,.:;") + "…"


def _beat_weight(b: dict) -> float:
    try:
        d = float(b.get("dur") or 0)
    except (TypeError, ValueError):
        d = 0.0
    return d if d > 0 else DEFAULT_BEAT_S.get(b.get("kind"), 6.0)


def assign_beats(sb: dict | None, shape: str = "wedding") -> dict[str, list[tuple[int, dict]]]:
    """Storyboard beats -> the section each one belongs to, as (number, beat). Order inside a section is the storyboard's order."""
    out: dict[str, list[tuple[int, dict]]] = {}
    if not sb:
        return out
    beats = sb["beats"]
    n_total = len(beats)
    ids = [b.get("id") for b in beats]
    switch_at = ((sb.get("project") or {}).get("music") or {}).get("switchAt")
    switch = ids.index(switch_at) if switch_at in ids else None   # first beat on music track 2
    for i, b in enumerate(beats):
        story = (b.get("story") or "").strip().lower()
        kind, pace, tpl = b.get("kind"), b.get("pace"), b.get("tpl")
        on_intro = switch is not None and i < switch
        if shape == "corporate":
            st = (b.get("shotType") or "").lower()
            if kind == "card":
                code = {"end": "LOGO", "quote": "TITLE", "lower": "VOW"}.get(tpl, "PEAK1" if (on_intro or switch is None and i < n_total * 0.3) else "TITLE")
            elif story == "closing cta":
                code = "RESOLVE" if kind in ("aroll", "broll") else "KISS"
            elif story == "keynote soundbites":
                code = "VOW"
            elif story == "exec pull-quotes":
                code = "REACT"
            elif story == "employee soundbites":
                code = "LETTER"
            elif story == "awards":
                code = "BUILD2"
            elif story == "together":
                code = "CLIMB" if pace == "burst" else "BUILD2"
            elif story == "crowd energy":
                code = "PEAK1" if (on_intro or (switch is None and i < n_total * 0.4)) else "PEAK2"
            elif kind in ("aroll", "broll"):
                code = "LETTER"
            elif kind == "montage" and (on_intro or switch is None):
                code = "COLD" if (pace == "hold" or "establish" in st or "drone" in st) and i < 3 else "PEAK1"
            else:
                code = "BUILD2"
        else:
            vow_idx = [k for k, x in enumerate(beats) if (x.get("story") or "").strip().lower() == "vows"]
            first_vow = vow_idx[0] if vow_idx else int(n_total * 0.6)
            last_hold = max((k for k, x in enumerate(beats) if x.get("kind") == "montage" and x.get("pace") == "hold"), default=-1)
            if kind == "card":
                code = {"title": "TITLE", "end": "LOGO"}.get(tpl, "RESOLVE")
            elif story in WEDDING_STORY:
                code = WEDDING_STORY[story]
            elif kind == "montage" and pace == "burst":
                code = "PEAK1" if i < first_vow and i < n_total * 0.5 else "PEAK2"
            elif kind == "montage" and pace == "hold":
                code = "COLD" if i == 0 else ("HOLD" if i == last_hold and i > first_vow else "REACT")
            elif kind == "montage":
                code = "BUILD2"
            else:
                code = "LETTER" if i < first_vow else "RESOLVE"
        out.setdefault(code, []).append((i + 1, b))
    return out


# ---------- music: find the files, cut the intro, join the two tracks ----------
def _norm(x: str) -> str:
    return "".join(ch for ch in x.lower() if ch.isalnum())


def _title_key(name: str) -> str:
    """'We Can Be Anything (Instrumental version), Rynn' -> 'wecanbeanything'"""
    t = (name or "").split(",")[0]
    if "(" in t:
        t = t.split("(")[0]
    return _norm(t)


def find_music(project: str | Path, storyboard: dict | None = None) -> dict:
    """The two music files for this project: looked for in <project>/music, <project>/Music, <project>/audio and the
    project folder itself. Matched to the storyboard's song titles by file name; otherwise names with 'intro' / '01'
    and 'story' / 'main' / '02'; otherwise, when a folder holds exactly one or two audio files, in name order.
    Returns {'intro': path|None, 'main': path|None, 'looked_in': [...], 'want': {...}}."""
    proj = Path(project)
    files: list[Path] = []
    looked = []
    for d in (proj / "music", proj / "Music", proj / "audio", proj / "Audio", proj):
        if d.is_dir():
            looked.append(str(d))
            files += sorted(f for f in d.iterdir() if f.is_file() and f.suffix.lower() in AUDIO_EXT and not f.name.startswith(("._", "SDE Music")))
    sm = ((storyboard or {}).get("project") or {}).get("music") or {}
    want = {"intro": (sm.get("t1") or {}).get("name", ""), "main": (sm.get("t2") or {}).get("name", "")}
    got: dict = {"intro": None, "main": None}
    for role in ("main", "intro"):
        key = _title_key(want[role])
        if len(key) >= 4:
            hit = [f for f in files if key in _norm(f.stem) and str(f) not in got.values()]
            if hit:
                # prefer an instrumental file when the storyboard asked for one
                hit.sort(key=lambda f: ("instrumental" in f.stem.lower()) != ("instrumental" in want[role].lower()))
                got[role] = str(hit[0])
    left = [f for f in files if str(f) not in got.values()]
    if not got["main"]:
        m = [f for f in left if any(k in _norm(f.stem) for k in ("story", "main", "track2", "music2")) or f.stem.strip().startswith(("02", "2 ", "2_", "2-"))]
        got["main"] = str(m[0]) if m else None
    if not got["intro"]:
        m = [f for f in left if str(f) != got["main"] and (any(k in _norm(f.stem) for k in ("intro", "track1", "music1")) or f.stem.strip().startswith(("01", "1 ", "1_", "1-")))]
        got["intro"] = str(m[0]) if m else None
    left = [f for f in files if str(f) not in got.values()]
    if not got["main"] and not got["intro"] and len(left) in (1, 2):
        got["main"], got["intro"] = str(left[-1]), (str(left[0]) if len(left) == 2 else None)
    elif not got["main"] and got["intro"] and len(left) == 1:
        got["main"] = str(left[0])
    return {**got, "looked_in": looked, "want": want}


def intro_length(storyboard: dict | None, shape: str) -> float:
    """How long the intro runs: the storyboard's beats before the switch to track 2, else a default per shape."""
    if storyboard:
        beats = storyboard["beats"]
        ids = [b.get("id") for b in beats]
        sw = ((storyboard.get("project") or {}).get("music") or {}).get("switchAt")
        if sw in ids and ids.index(sw) > 0:
            return max(25.0, min(90.0, sum(_beat_weight(b) for b in beats[:ids.index(sw)])))
    return INTRO_DEFAULT_S.get(shape, 45.0)


def make_bed(intro: str, main: str, want_s: float, out_dir: str | Path, start_s: float = 0.0) -> dict:
    """One music file for the film: the intro track from start_s for about want_s, ended on a downbeat whose last hit
    rings out, then track 2 from its own beginning. Writes <out_dir>/SDE Music.wav (48 kHz stereo) and the cut intro
    (work/intro-cut.wav, used only for the analysis). The original files are never changed."""
    from music import analyse
    out = Path(out_dir)
    (out / "work").mkdir(parents=True, exist_ok=True)
    a = analyse(intro, "intro")
    dur = a["duration"]
    target = start_s + want_s
    if target >= dur - 2.0:
        end, note = dur, f"Track 1 is only {dur:.0f}s long, so all of it is the intro."
    else:
        bars = [b for b in a["bars"] if start_s + 15.0 <= b <= dur - 2.0]
        near = [b for b in bars if abs(b - target) <= 6.0]
        hits = a.get("hits", [])
        # among the downbeats near the wanted length, take the one sitting on the strongest hit
        end = max(near, key=lambda b: (any(abs(h - b) < 0.12 for h in hits), -abs(b - target))) if near else (min(bars, key=lambda b: abs(b - target)) if bars else target)
        note = ""
    length = end - start_s
    tail = 0.0 if end >= dur - 0.05 else min(INTRO_TAIL_S, dur - end)
    cut = out / "work" / "intro-cut.wav"
    bed = out / "SDE Music.wav"
    fade_in = f"afade=t=in:st=0:d=0.03," if start_s > 0.05 else ""
    sh(["ffmpeg", "-y", "-v", "error", "-ss", f"{start_s:.3f}", "-t", f"{length:.3f}", "-i", intro, "-af", f"{fade_in}aresample=48000", "-ac", "2", "-c:a", "pcm_s16le", str(cut)])
    fc = (f"[0:a]atrim=start={start_s:.3f}:end={end + tail:.3f},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,{fade_in}"
          + (f"afade=t=out:st={length:.3f}:d={tail:.3f}" if tail > 0 else "anull") + "[i];"
          f"[1:a]aresample=48000,aformat=channel_layouts=stereo,adelay={int(round(length * 1000))}:all=1[m];"
          "[i][m]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.97[o]")
    sh(["ffmpeg", "-y", "-v", "error", "-i", intro, "-i", main, "-filter_complex", fc, "-map", "[o]", "-c:a", "pcm_s16le", str(bed)])
    return {"bed": str(bed), "intro_cut": str(cut), "intro_from": round(start_s, 3), "intro_to": round(end, 3), "intro_len": round(length, 3), "tail": round(tail, 3), "note": note}


def parse_length(x) -> float | None:
    """'9:00', '9m', 540 or '540' -> seconds. None when empty or unreadable."""
    if x is None or x == "":
        return None
    if isinstance(x, (int, float)):
        return (float(x) * 60 if x <= 30 else float(x)) if x > 0 else None
    t = str(x).strip().lower()
    try:
        if ":" in t:
            parts = [float(v) for v in t.split(":")]
            return sum(v * 60 ** k for k, v in enumerate(reversed(parts))) or None
        if t.endswith(("m", "min", "mins", "minutes")):
            return float(t.rstrip("minutes ").strip()) * 60
        v = float(t.rstrip("s "))
        return (v * 60 if v <= 30 else v) or None   # 9 means nine minutes, 540 means seconds
    except ValueError:
        return None


def film_length(storyboard: dict | None) -> float | None:
    """The film length the storyboard asks for (project.length), in seconds."""
    return parse_length(((storyboard or {}).get("project") or {}).get("length"))


def extend_track(main: str, extra_s: float, out_dir: str | Path) -> dict:
    """Make track 2 longer by extra_s without changing how it starts or ends: one stretch of whole bars from the song's
    body, before its climb, is repeated in place. Writes <out_dir>/work/track2-long.wav (48 kHz stereo).
    The seams sit on downbeats with a 40 ms crossfade. The original file is never changed."""
    import soundfile as sf
    from music import analyse
    out = Path(out_dir)
    (out / "work").mkdir(parents=True, exist_ok=True)
    a = analyse(main, "main")
    dur, bars = a["duration"], list(a["bars"])
    e = np.asarray(a["energy_10hz"], dtype=float)
    lv = lambda t0, t1: float(e[int(max(0, t0) * 10):max(int(max(0, t0) * 10) + 1, int(t1 * 10))].mean()) if len(e) else 0.0
    peak = _best_window(a["energy_10hz"], dur * 0.45, dur - 8.0)
    z1 = (peak - CLIMB_S - 2.0) if peak is not None else dur * 0.6
    zone = [(i, b) for i, b in enumerate(bars) if 6.0 <= b <= z1]
    if len(zone) < 9:
        zone = [(i, b) for i, b in enumerate(bars) if 3.0 <= b <= dur * 0.75]
    best = None
    for x, (i, A) in enumerate(zone):
        for j, B in zone[x + 1:]:
            L, nb = B - A, j - i
            if L < 20.0 or nb % 4:
                continue
            k = max(1, int(round(extra_s / L)))
            miss = abs(k * L - extra_s)
            seam = abs(lv(B - 2.0, B) - lv(A, A + 2.0))             # the jump in level across the repeat
            score = miss + 40.0 * seam + 5.0 * k + (0.0 if nb % 8 == 0 else 4.0)
            if best is None or score < best[0]:
                best = (score, A, B, k, nb)
    if best is None:
        return {"path": main, "added": 0.0, "note": "Track 2 has no stretch of whole bars long enough to repeat, so it was not made longer."}
    _, A, B, k, nb = best
    wav = out / "work" / "track2-48k.wav"
    sh(["ffmpeg", "-y", "-v", "error", "-i", main, "-af", "aresample=48000", "-ac", "2", "-c:a", "pcm_s16le", str(wav)])
    y, sr = sf.read(str(wav), dtype="float32", always_2d=True)
    iA, iB, n = int(round(A * sr)), int(round(B * sr)), int(0.04 * sr)
    fade = np.linspace(0.0, 1.0, n, dtype="float32")[:, None]
    parts = [y[:iB - n]]
    for r in range(k):
        parts.append(y[iB - n:iB] * np.cos(fade * np.pi / 2) + y[iA - n:iA] * np.sin(fade * np.pi / 2))   # into the repeat
        parts.append(y[iA:iB - n] if r < k - 1 else y[iA:])
    long = out / "work" / "track2-long.wav"
    sf.write(str(long), np.concatenate(parts), sr, subtype="PCM_16")
    return {"path": str(long), "added": round(k * (B - A), 3), "loop_from": round(A, 3), "loop_to": round(B, 3), "repeats": k, "bars": nb,
            "seams": [round(B + r * (B - A), 3) for r in range(k)],
            "note": f"Track 2 is made longer by repeating {_mmss(A)} to {_mmss(B)} of the song ({nb} bars, {B - A:.0f} s) {k} more time{'s' if k > 1 else ''}. Listen to each repeat point; they are marked."}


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
        return [round(t0 + i * target_s, 3) for i in range(1, int((t1 - t0) / max(target_s, 0.5)))]
    period = float(np.median(np.diff(inside)))
    n = max(1, min(8, int(round(target_s / period))))
    return [round(b, 3) for b in inside[::n][1:]]


def _split(items: list[tuple[int, dict]], t0: float, t1: float, grid: list[float]) -> list[tuple[float, float, int, dict]]:
    """Share [t0, t1] among the beats by their planned lengths; boundaries land on bars where that keeps every beat 1 s or more."""
    if not items or t1 - t0 < 0.5:
        return []
    w = [_beat_weight(b) for _, b in items]
    total = sum(w)
    edges, acc = [t0], 0.0
    for x in w[:-1]:
        acc += x
        raw = t0 + (t1 - t0) * acc / total
        s = _snap(raw, grid, 1.2)
        edges.append(s if edges[-1] + 1.0 <= s <= t1 - 1.0 else max(raw, edges[-1] + 0.25))
    edges.append(t1)
    return [(edges[k], edges[k + 1] - edges[k], n, b) for k, (n, b) in enumerate(items) if edges[k + 1] - edges[k] > 0.2]


def _labels(spans: list[tuple[str, float, float]], assigned: dict, sections: dict, grid: list[float], fr) -> tuple[list[dict], dict[str, list[str]]]:
    """Timeline labels: row 2 = sections, row 1 = storyboard beats. Also the beat lines per section, for the marker notes."""
    have = {c for c, _, _ in spans}
    placed: dict[str, list[tuple[int, dict]]] = {}
    for code, items in assigned.items():
        c = code
        for _ in range(6):
            if c in have:
                break
            c = FALLBACK.get(c, "LETTER")
        if c not in have:
            c = next(iter(have))
        placed.setdefault(c, []).extend(items)
    labels, lines = [], {}
    for code, a, b in spans:
        labels.append({"row": 2, "kind": "section", "code": code, "t": round(fr(a), 3), "dur": round(fr(b) - fr(a), 3), "text": sections[code][0]})
        items = sorted(placed.get(code, []), key=lambda x: x[0])
        lines[code] = [_beat_line(n, x) for n, x in items]
        timed = [(n, x) for n, x in items if not (x.get("kind") == "card" and x.get("tpl") == "lower")]
        for t, d, n, x in _split(timed, a, b, grid):
            labels.append({"row": 1, "kind": "beat", "code": code, "n": n, "t": round(fr(t), 3), "dur": round(fr(t + d) - fr(t), 3), "text": _beat_label(n, x),
                           "must": bool(x.get("must")), "note": (x.get("note") or "").strip()})
    return [l for l in labels if l["dur"] > 0], lines


def build_plan(music: dict, storyboard: dict | None = None, name: str = "SDE Guide", shape: str | None = None) -> dict:
    """music: music.analyse_tracks() output ({'main': {...}, 'intro': {...}?}). Returns the guide plan (markers + labels)."""
    sb_proj = (storyboard or {}).get("project", {})
    shape = shape or ("corporate" if (sb_proj.get("type") or "").lower() in ("corporate", "commercial") else "wedding")
    S = SHAPES[shape]
    sections = S["sections"]
    main, intro = music["main"], music.get("intro")
    fr = lambda t: frames(t) / float(SEQ_FPS)  # onto the 23.976 frame grid
    T2 = fr(intro["duration"]) if intro else 0.0
    T = fr(T2 + main["duration"])
    beats = (list(intro["beats"]) if intro else []) + [T2 + b for b in main["beats"]]
    bars = (list(intro["bars"]) if intro else []) + [T2 + b for b in main["bars"]]
    hits = (list(intro.get("hits", [])) if intro else []) + [T2 + h for h in main.get("hits", [])]
    notes: list[str] = []
    if T < S["min_s"]:
        notes.append(f"WARN: the music runs {T:.0f}s. This shape needs about {S['min_s']:.0f}s or more; sections below are squeezed.")
    two_track_corp = shape == "corporate" and intro is not None   # the intro track is the whole hook; the first voice waits for track 2

    # peak 1
    if intro:
        p1_len = min(30.0, max(12.0, intro["duration"] - 10.0))
        p1 = _best_window(intro["energy_10hz"], 8.0, intro["duration"], p1_len)
        if p1 is None:
            p1, p1_len = max(8.0, T2 * 0.4), max(8.0, T2 * 0.5)
    else:
        p1_len = 30.0
        p1 = _best_window(main["energy_10hz"], 13.0, max(50.0, T * 0.35))
        if p1 is None:
            p1 = min(26.0, T * 0.1)
    p1 = _snap(p1, bars)
    p1_end = min(p1 + p1_len, T2) if two_track_corp else _snap(min(p1 + p1_len, T * 0.4), bars)
    if two_track_corp:
        cold_end, letter_in = p1, T2
        drop_end = T2
    else:
        cold_end = min(13.0, max(6.0, p1 - 4.0))
        letter_in = cold_end = _snap(cold_end, bars, 1.5)
        drop_end = _snap(p1_end + DROP_OUT_S, bars, 2.0)

    # peak 2 (always on track 2)
    lo = max(drop_end - T2 + 45.0, (T * 0.55) - T2)
    hi = main["duration"] - (S["final_hold_s"] + 8.0)
    p2m = _best_window(main["energy_10hz"], lo, hi)
    if p2m is None:
        p2m = max(0.0, T * 0.72 - T2)
        notes.append("WARN: no room for a clear second peak after the first one. The peak is placed at about 72% of the runtime; check it by ear.")
    p2 = _snap(T2 + p2m, bars)
    p2_end = _snap(p2 + 30.0, bars)
    e = np.asarray(main["energy_10hz"], dtype=float)
    seg = lambda a, b: float(e[int(max(0, a - T2) * 10):max(int(max(0, a - T2) * 10) + 1, int(max(0, b - T2) * 10))].mean()) if len(e) else 0.0
    climb = _snap(max(drop_end + 20.0, p2 - CLIMB_S), bars)

    # the stretch between the hook and the climb
    span = climb - drop_end
    assigned = assign_beats(storyboard, shape)
    split = S["mid"] if span >= 90 else [("LETTER", 1.0), ("VOW", 1.0)]
    mid_codes = {c for c, _ in S["mid"]}
    planned = [b for c in mid_codes for _, b in assigned.get(c, []) if b.get("kind") in ("aroll", "broll") and _beat_weight(b) != DEFAULT_BEAT_S.get(b.get("kind")) and b.get("dur")]
    if span >= 90 and planned:
        # the storyboard gives its speech beats a length: the sections take the room their beats ask for
        asked = {c: sum(_beat_weight(b) for _, b in assigned.get(c, []) if not (b.get("kind") == "card" and b.get("tpl") == "lower")) for c in mid_codes}
        split = [(c, max(asked[c], 0.4 * w)) for c, w in S["mid"]]
    if span < 90:
        notes.append(f"The stretch between the peaks is short, so it is only \"{sections['LETTER'][0]}\" and \"{sections['VOW'][0]}\".")
    total_w = sum(w for _, w in split)
    mids, t = [], drop_end
    for i, (code, w) in enumerate(split):
        t1 = climb if i == len(split) - 1 else _snap(t + span * w / total_w, bars)
        mids.append((code, t, t1))
        t = t1

    # ending
    hold = _snap(max(p2_end + 6.0, T - S["final_hold_s"]), bars, 1.5)
    if T - hold < S["final_hold_s"] * 0.7:
        notes.append(f"WARN: only {T - hold:.0f}s left for the final hold after the peak (this shape wants about {S['final_hold_s']:.0f}s). Pick a longer track 2 or one with an earlier peak.")
    title = max(hold + 2.0, T - S["title_s"])
    logo = max(title + 1.0, T - S["logo_s"])
    # the kiss / the shout closes the burst: the last strong hit in its final seconds
    kiss_hits = [h for h in hits if p2_end - 8.0 <= h <= p2_end - 2.0]
    kiss = _snap(kiss_hits[-1] if kiss_hits else p2_end - 4.0, bars, 1.5)
    if not (p2 + 8.0 < kiss < p2_end - 1.0):
        kiss = max([x for x in bars if p2 + 8.0 < x < p2_end - 1.5] or [p2_end - 4.0])

    # every stretch of the film, in order
    spans: list[tuple[str, float, float]] = [("COLD", 0.0, cold_end)]
    if not two_track_corp and p1 - letter_in > 1.5:
        spans.append(("LETTER_IN", letter_in, p1))
    spans.append(("PEAK1", p1, p1_end))
    if drop_end - p1_end > 1.5:
        spans.append(("DROP", p1_end, drop_end))
    spans += mids
    spans += [("CLIMB", climb, p2), ("PEAK2", p2, kiss), ("KISS", kiss, p2_end), ("RESOLVE", p2_end, hold),
              ("HOLD", hold, title), ("TITLE", title, logo), ("LOGO", logo, T)]
    spans = [(c, a, b) for c, a, b in spans if b - a > 0.3]

    labels, lines = _labels(spans, assigned, sections, bars, fr)
    marks: list[dict] = []

    def sec(code, t0, t1=None):
        nm, what, color, fkind = sections[code]
        marks.append({"code": code, "kind": "section" if t1 else "point", "t": round(fr(t0), 3), "dur": round(fr(t1) - fr(t0), 3) if t1 else 0.0,
                      "name": nm, "note": what, "color": color, "fcp": fkind, "storyboard": lines.get(code, [])})

    def cuts(code, t0, t1, target, label):
        pts = _every(beats, t0, t1, target)
        for i, p in enumerate(pts, start=2):
            marks.append({"code": code, "kind": "cut", "t": round(fr(p), 3), "dur": 0.0, "name": f"{label} {i}", "note": "", "color": "white", "fcp": "std", "storyboard": []})
        return len(pts) + 1

    C = S["cuts"]
    at = {c: (a, b) for c, a, b in spans}
    for code, a, b in spans:
        sec(code, a, b)
    if "LETTER_IN" not in at:
        sec("LETTER_IN", letter_in)
    n_cold = cuts("COLD", 0.0, cold_end, cold_end / 4.0 if not two_track_corp else 3.3, "open shot")
    n_p1 = cuts("PEAK1", p1, p1_end, C["PEAK1"], "cut")
    if "DROP" in at:
        cuts("DROP", p1_end, drop_end, (drop_end - p1_end) / 3.0, "slow shot")
    if "BUILD2" in at:
        cuts("BUILD2", *at["BUILD2"], C["BUILD2"], "cut")
    if "VOW" in at and at["VOW"][1] - at["VOW"][0] <= 90.0:   # longer than that it is several speakers: their beat labels mark it
        cuts("VOW", *at["VOW"], C["VOW"], "hold shot")
    n_p2 = cuts("PEAK2", p2, kiss, C["PEAK2"], "cut")
    n_p2 = int(round(n_p2 * 30.0 / max(kiss - p2, 1.0)))   # as shots per 30 s
    for l in labels:
        if l["kind"] == "beat":
            marks.append({"code": l["code"], "kind": "beat", "t": l["t"], "dur": 0.0, "name": l["text"], "note": l["note"], "color": "yellow", "fcp": "todo" if l["must"] else "std", "storyboard": []})
    order = {"section": 0, "point": 0, "beat": 1, "cut": 2}
    marks.sort(key=lambda m: (m["t"], order[m["kind"]]))
    for m in marks:
        m["tc"] = tc(m["t"])

    # does the song fit the shape?
    if n_p2 < 15:
        notes.append(f"WARN: the peak has {n_p2} shots in 30 s on this tempo (house rule: at least 15). Cut on the half beat there, or pick a faster track.")
    vow = next(((a, b) for c, a, b in mids if c == "VOW"), None)
    if vow and vow[0] >= T2 and seg(*vow) > 0.75 * max(seg(p2, p2_end), 1e-6):
        notes.append(f"WARN: the music under \"{sections['VOW'][0]}\" is almost as loud as the peak. Duck it about 15 dB there, or move that part to a quieter stretch by ear.")
    if not intro and seg(p1, p1_end) < 0.6 * max(seg(p2, p2_end), 1e-6):
        notes.append("The first peak is clearly softer than the second on this track. That is fine; keep the first burst shorter if it does not carry.")
    sb_music = sb_proj.get("music") or {}
    for key, tr in (("t1", intro), ("t2", main)):
        want = sb_music.get(key) or {}
        if tr and want.get("bpm"):
            try:
                w = float(want["bpm"])
                if min(abs(w - tr["tempo_bpm"]), abs(w * 2 - tr["tempo_bpm"]), abs(w - tr["tempo_bpm"] * 2)) > 6:
                    notes.append(f"WARN: the storyboard says track {key[1]} is {want['bpm']} bpm; this file measures {tr['tempo_bpm']:.0f} bpm. Is it the same song?")
            except ValueError:
                pass
    if storyboard and shape == "wedding" and (sb_proj.get("film") or "SDE").upper() != "SDE":
        notes.append(f"The storyboard is a {sb_proj.get('film')} film. These markers follow the SDE shape.")
    if storyboard and (sb_music.get("t1") or {}).get("name") and not intro:
        notes.append("The storyboard has an intro track, but no track 1 file was given: the whole guide is on track 2.")

    tracks = []
    if intro:
        tracks.append({"path": intro["path"], "at": 0.0, "dur": round(T2, 3), "name": "Music 1 (intro)", "tempo_bpm": intro["tempo_bpm"], "storyboard": (sb_music.get("t1") or {}).get("name", "")})
    tracks.append({"path": main["path"], "at": round(T2, 3), "dur": round(T - T2, 3), "name": "Music 2 (story)", "tempo_bpm": main["tempo_bpm"], "storyboard": (sb_music.get("t2") or {}).get("name", "")})
    return {
        "v": 2, "name": name, "shape": shape, "timed_by": "music", "fps": "23.976", "start_tc": "01:00:00:00", "total_s": round(T, 3),
        "tracks": tracks, "markers": marks, "labels": labels, "notes": notes,
        "storyboard": {"title": sb_proj.get("title", ""), "client": sb_proj.get("client", ""), "date": sb_proj.get("date", ""), "beats": len((storyboard or {}).get("beats", []))} if storyboard else None,
        "stats": {"sections": sum(1 for m in marks if m["kind"] == "section"), "beat_labels": sum(1 for l in labels if l["kind"] == "beat"),
                  "cut_marks": sum(1 for m in marks if m["kind"] == "cut"), "cold_open_shots": n_cold, "peak1_shots": n_p1, "peak2_shots": n_p2, "final_hold_s": round(T - hold, 1)},
    }


def build_plan_storyboard_only(storyboard: dict, name: str = "SDE Guide") -> dict:
    """No music yet: the storyboard's beats one after another at their planned lengths; sections are the storyboard's own story names."""
    fr = lambda t: frames(t) / float(SEQ_FPS)
    labels, marks, t = [], [], 0.0
    run = {"name": None, "t0": 0.0}

    def close_run(t_end):
        if run["name"] is not None and t_end - run["t0"] > 0.2:
            a, d = round(fr(run["t0"]), 3), round(fr(t_end) - fr(run["t0"]), 3)
            labels.append({"row": 2, "kind": "section", "code": "STORY", "t": a, "dur": d, "text": run["name"].upper()})
            marks.append({"code": "STORY", "kind": "section", "t": a, "dur": d, "name": run["name"].upper(), "note": "", "color": "orange", "fcp": "chapter", "storyboard": []})

    for i, b in enumerate(storyboard["beats"]):
        story = (b.get("story") or ("Cards" if b.get("kind") == "card" else "Other")).strip()
        if story != run["name"]:
            close_run(t)
            run["name"], run["t0"] = story, t
        d = _beat_weight(b)
        text = _beat_label(i + 1, b)
        note = (b.get("note") or "").strip()
        labels.append({"row": 1, "kind": "beat", "code": "STORY", "n": i + 1, "t": round(fr(t), 3), "dur": round(fr(t + d) - fr(t), 3), "text": text, "must": bool(b.get("must")), "note": note})
        marks.append({"code": "STORY", "kind": "beat", "t": round(fr(t), 3), "dur": 0.0, "name": text, "note": note, "color": "yellow", "fcp": "todo" if b.get("must") else "std", "storyboard": []})
        t += d
    close_run(t)
    order = {"section": 0, "beat": 1}
    marks.sort(key=lambda m: (m["t"], order[m["kind"]]))
    for m in marks:
        m["tc"] = tc(m["t"])
    p = storyboard["project"]
    return {"v": 2, "name": name, "shape": "storyboard", "timed_by": "storyboard", "fps": "23.976", "start_tc": "01:00:00:00", "total_s": round(fr(t), 3),
            "tracks": [], "markers": marks, "labels": labels,
            "notes": ["No music was given, so the lengths are the storyboard's own (speech beats are a guess until the lines are picked). Run it again with the two tracks to put the sections on the real peaks."],
            "storyboard": {"title": p.get("title", ""), "client": p.get("client", ""), "date": p.get("date", ""), "beats": len(storyboard["beats"])},
            "stats": {"sections": sum(1 for m in marks if m["kind"] == "section"), "beat_labels": sum(1 for l in labels if l["kind"] == "beat"), "cut_marks": 0}}


# ---------- writers ----------
def _mmss(t: float) -> str:
    return f"{int(t // 60)}:{int(t % 60):02d}"


def write_guide_md(plan: dict, out: str | Path) -> str:
    L = [f"# {plan['name']}", ""]
    sb = plan.get("storyboard")
    if sb:
        L.append(f"Storyboard: {sb.get('title') or sb.get('client') or 'untitled'} ({sb['beats']} film beats)")
    L.append(f"Length {_mmss(plan['total_s'])} at 23.976, timed by the {plan['timed_by']}. Record timecode starts 01:00:00:00. No clips are placed: cut by hand to this guide.")
    L.append("")
    for t in plan.get("music_sources") or plan["tracks"]:
        L.append(f"- {t['name']}: `{Path(t['path']).name}`, {t['tempo_bpm']:.0f} bpm, in at {_mmss(t['at'])}" + (f" (storyboard: {t['storyboard']})" if t.get("storyboard") else ""))
    j = plan.get("music_join")
    if j:
        L.append(f"- Joined into one file, `{Path(j['bed']).name}`: track 1 from {_mmss(j['intro_from'])} to {_mmss(j['intro_to'])} ({j['intro_len']:.0f} s), its last hit ringing out over the start of track 2. The original files are untouched.")
    if plan["notes"]:
        L += ["", "## Check first", ""] + [f"- {n}" for n in plan["notes"]]
    L += ["", "## Sections", "", "| At | Timecode | Length | Section | What goes here |", "|---|---|---|---|---|"]
    for m in plan["markers"]:
        if m["kind"] in ("section", "point"):
            L.append(f"| {_mmss(m['t'])} | {m['tc']} | {(str(round(m['dur'])) + ' s') if m['dur'] else ''} | **{m['name']}** | {m['note']} |")
    beats = [l for l in plan["labels"] if l["kind"] == "beat"]
    if beats:
        L += ["", "## Storyboard beats on the timeline", "", "| At | Length | Beat | Note |", "|---|---|---|---|"]
        for l in sorted(beats, key=lambda l: l["t"]):
            L.append(f"| {_mmss(l['t'])} | {round(l['dur'])} s | {'**' if l['must'] else ''}{l['text']}{'** (must)' if l['must'] else ''} | {l['note'].replace('|', '/')} |")
    s = plan["stats"]
    if s.get("cut_marks"):
        L += ["", "## Cut marks", "",
              f"Plain markers named `cut 2`, `cut 3`… are suggested cut points on the beat: {s['cold_open_shots']} shots in the cold open, {s['peak1_shots']} in the first peak, "
              f"{s['peak2_shots']} in the energy peak, plus the held and program sections. Everywhere else, cut to the speech.", ""]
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
        file_ref = f'<file id="file-{i}"/>'
        for k in range(ch):
            links = "".join(f'<link><linkclipref>clip-{i}-{j + 1}</linkclipref><mediatype>audio</mediatype><trackindex>{j + 1}</trackindex><clipindex>{i}</clipindex></link>' for j in range(ch)) if ch > 1 else ""
            track_xml[k].append(
                f'<clipitem id="clip-{i}-{k + 1}"><name>{escape(t["name"])}</name><enabled>TRUE</enabled><duration>{f_dur}</duration>{rate}'
                f'<start>{start}</start><end>{end}</end><in>0</in><out>{end - start}</out>'
                f'{file_full if k == 0 else file_ref}'
                f'<sourcetrack><mediatype>audio</mediatype><trackindex>{k + 1}</trackindex></sourcetrack>{links}</clipitem>')
    audio_tracks = "".join(f'<track>{"".join(items)}<enabled>TRUE</enabled><locked>FALSE</locked><outputchannelindex>{k + 1}</outputchannelindex></track>' for k, items in enumerate(track_xml))
    spans = {(l["t"], l["text"]): l["dur"] for l in plan["labels"] if l["kind"] == "beat"}
    markers = []
    for m in plan["markers"]:
        a = frames(m["t"])
        dur = m["dur"] or spans.get((m["t"], m["name"]), 0.0)   # a beat marker spans its beat
        b = frames(m["t"] + dur) if dur else -1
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


BASIC_TITLE_UID = ".../Titles.localized/Bumper:Opener.localized/Basic Title.localized/Basic Title.moti"


def write_fcpxml(plan: dict, clips: dict[str, Clip], out: str | Path, event: str | None = None) -> str:
    """FCPXML 1.11. Primary storyline: the music (a gap when there is none), with the markers on it.
    Connected above it: switched-off Basic Title clips as labels (row 2 the sections, row 1 the storyboard beats)."""
    from fcpxml import Writer

    class GuideWriter(Writer):
        title_fx = None
        n_ts = 0

        def clip_xml(self, item, offset_s, lane=None, children=""):
            if "label" not in item:
                return super().clip_xml(item, offset_s, lane, children)
            if self.title_fx is None:
                self.title_fx = self._rid()
                self.res.append(f'<effect id="{self.title_fx}" name="Basic Title" uid={quoteattr(BASIC_TITLE_UID)}/>')
            self.n_ts += 1
            ts = f"ts{self.n_ts}"
            return (f'<title ref="{self.title_fx}" lane="{lane or 1}" offset="{rt(offset_s)}" name={quoteattr(item["label"])} start="3600s" duration="{rt(item["dur"])}" enabled="0">'
                    f'<text><text-style ref="{ts}">{escape(item["label"])}</text-style></text>'
                    f'<text-style-def id="{ts}"><text-style font="Helvetica" fontSize="54" fontFace="Regular" fontColor="1 1 1 1" alignment="center"/></text-style-def></title>')

    def fmark(m):
        if m["kind"] == "cut":
            label = m["name"]
        elif m["kind"] == "beat":
            label = m["name"] + (f" — {m['note']}" if m["note"] else "")
            label = label if len(label) <= 260 else label[:259].rstrip() + "…"
        else:
            label = f'{m["name"]}{(" (" + str(round(m["dur"])) + " s)") if m["dur"] else ""}: {_marker_text(m, 300)}'
        return {"name": label, "chapter": m["fcp"] == "chapter", "todo": m["fcp"] == "todo"}

    total = plan["total_s"]
    tracks = plan["tracks"]
    spine = []
    if tracks:
        for i, t in enumerate(tracks):
            t_end = t["at"] + t["dur"]
            last = i == len(tracks) - 1
            mk = []
            for m in plan["markers"]:
                if t["at"] - 1e-6 <= m["t"] < t_end - 1e-6 or (last and m["t"] >= t_end - 1e-6):
                    mk.append({"t": max(0.0, min(m["t"] - t["at"], t["dur"] - 1 / 24)), **fmark(m)})
            spine.append({"clip": t["path"], "in": 0.0, "out": t["dur"], "at": t["at"], "dur": t["dur"], "name": t["name"], "role": "music", "markers": mk})
    else:
        spine.append({"gap": True, "at": 0.0, "dur": total, "markers": [{"t": min(m["t"], total - 1 / 24), **fmark(m)} for m in plan["markers"]]})
    connected = [{"label": l["text"], "at": l["t"], "dur": max(l["dur"], 2 / 24), "lane": l["row"]} for l in plan["labels"] if l["t"] < total - 1 / 24]
    fplan = {"clips": dict(clips), "spine": spine, "connected": connected, "name": plan["name"], "event": event or plan["name"], "include_event_clips": False}
    return GuideWriter(fplan).write(str(out))


def run(main: str | None, intro: str | None, storyboard: str | None, out_dir: str, app: str = "final-cut", name: str | None = None, shape: str | None = None,
        intro_s: float | None = None, intro_from: float = 0.0, length=None) -> dict:
    """Build the guide and write the files. app: final-cut | premiere | both. Without main (track 2) the storyboard alone times it.
    With both tracks the intro is cut to the storyboard's intro length (or intro_s) and the two are joined into one music file.
    length: the film length wanted ('9:00' or seconds; default the storyboard's project.length). When the two songs are
    shorter than that, a stretch of track 2's body is repeated to make up the difference."""
    out = Path(out_dir)
    sb = load_storyboard(storyboard) if storyboard else None
    sb_proj = (sb or {}).get("project", {})
    who = (sb_proj.get("client") or sb_proj.get("title")) if sb else ""
    title = name or ("SDE Guide" + (f" · {who}" if who else ""))
    shape = shape or ("corporate" if (sb_proj.get("type") or "").lower() in ("corporate", "commercial") else "wedding")
    app = (app or "final-cut").lower().replace("_", "-")
    clips: dict[str, Clip] = {}
    if main:
        from music import analyse_tracks
        bed, ext, src_main = None, None, main
        want_len = parse_length(length) or film_length(sb)
        if want_len:
            from music import analyse
            have = (float(intro_s) if intro_s else intro_length(sb, shape) if intro else 0.0) + analyse(main, "main")["duration"]
            if want_len - have > 8.0:
                ext = extend_track(main, want_len - have, out)
                main = ext["path"]
        if intro:
            bed = make_bed(intro, main, float(intro_s) if intro_s else intro_length(sb, shape), out, float(intro_from or 0.0))
            plan = build_plan(analyse_tracks(bed["intro_cut"], main), sb, title, shape)
            # one music file carries the whole film, so one primary clip holds every marker
            sources = [{**t, "path": p} for t, p in zip(plan["tracks"], (intro, src_main))]
            plan["music_sources"] = sources
            plan["music_join"] = bed
            plan["tracks"] = [{"path": bed["bed"], "at": 0.0, "dur": plan["total_s"], "name": "SDE Music (track 1 + track 2)", "tempo_bpm": sources[-1]["tempo_bpm"], "storyboard": ""}]
            if bed["note"]:
                plan["notes"].append(bed["note"])
            if abs(bed["intro_len"] - (float(intro_s) if intro_s else intro_length(sb, shape))) > 8:
                plan["notes"].append(f"The intro is {bed['intro_len']:.0f}s, not the {intro_length(sb, shape):.0f}s the storyboard plans: that is where track 1 has a clean downbeat to end on.")
        else:
            plan = build_plan(analyse_tracks(None, main), sb, title, shape)
            plan["music_sources"] = [{**t, "path": src_main} for t in plan["tracks"]]
            if ext and ext.get("added"):
                plan["tracks"][0]["name"] = "SDE Music (track 2, extended)"
        if ext:
            plan["notes"].append(ext["note"])
            if ext.get("added"):
                plan["music_extend"] = ext
                t2 = plan["music_join"]["intro_len"] if plan.get("music_join") else 0.0
                fr = lambda t: frames(t) / float(SEQ_FPS)
                for i, sm in enumerate(ext["seams"], start=1):
                    t = round(fr(t2 + sm), 3)
                    plan["markers"].append({"code": "MUSIC", "kind": "point", "t": t, "dur": 0.0, "name": f"MUSIC REPEAT {i}", "tc": tc(t), "color": "white", "fcp": "todo", "storyboard": [],
                                            "note": "Track 2 jumps back here to make the film longer. Listen across this point; if the join is heard, cover it with a speech line or a 1 s crossfade."})
                plan["markers"].sort(key=lambda m: m["t"])
        if want_len and abs(plan["total_s"] - want_len) > 45:
            plan["notes"].append(f"The film comes out at {_mmss(plan['total_s'])}, not the {_mmss(want_len)} asked for: that is the closest the music allows on whole bars.")
        for t in plan["tracks"]:
            p = Path(t["path"])
            c = probe_clip(p, p.parent)
            if c is None:
                raise ValueError(f"Cannot read the music file {p}")
            clips[t["path"]] = c
    elif sb:
        plan = build_plan_storyboard_only(sb, title)
    else:
        raise ValueError("Nothing to build the guide from: give the storyboard export, the music (track 2), or both.")
    files = {"plan": str(out / "sde-markers.json"), "guide": str(out / "sde-guide.md")}
    if plan.get("music_join"):
        files["music"] = plan["music_join"]["bed"]
    if app in ("premiere", "both"):
        if plan["tracks"]:
            files["premiere"] = write_premiere_xml(plan, clips, out / "SDE Guide.xml")
        else:
            plan["notes"].append("No Premiere file: the Premiere guide needs the music, because its markers sit on the sequence that holds it.")
    if app in ("final-cut", "fcp", "finalcut", "both"):
        files["final_cut"] = write_fcpxml(plan, clips, out / "SDE Guide.fcpxml")
    write_guide_md(plan, files["guide"])
    save_json(files["plan"], plan)
    plan["files"] = files
    return plan


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="SDE guide: storyboard beats and the SDE shape as labels and markers. Places no clips.")
    ap.add_argument("--main", help="track 2: the story through the outro")
    ap.add_argument("--intro", help="track 1: the intro")
    ap.add_argument("--storyboard", help="Buwan Storyboard export (JSON)")
    ap.add_argument("--out", required=True, help="folder for the guide files, e.g. <project>/edit/sde-guide")
    ap.add_argument("--app", default="final-cut", choices=["final-cut", "premiere", "both"])
    ap.add_argument("--shape", choices=["wedding", "corporate"], help="default: from the storyboard's shoot type")
    ap.add_argument("--name")
    ap.add_argument("--intro-seconds", type=float, help="how long the intro runs (default: the storyboard's beats before track 2)")
    ap.add_argument("--intro-from", type=float, default=0.0, help="where in track 1 the intro starts, in seconds (default 0: the song's own opening)")
    ap.add_argument("--length", help="film length wanted, e.g. 9:00 (default: the storyboard's). Track 2 is repeated in its body to reach it.")
    a = ap.parse_args()
    p = run(a.main, a.intro, a.storyboard, a.out, a.app, a.name, a.shape, a.intro_seconds, a.intro_from, a.length)
    log(f"{p['name']}: {_mmss(p['total_s'])}, {p['stats']['sections']} sections, {p['stats']['beat_labels']} beat labels, {p['stats']['cut_marks']} cut marks")
    for n in p["notes"]:
        log(" ", n)
    print(json.dumps(p["files"], indent=1))

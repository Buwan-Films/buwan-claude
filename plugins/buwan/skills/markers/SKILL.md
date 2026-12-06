---
name: markers
description: SDE guide for Final Cut Pro — turns the storyboard into a labeled, empty timeline (one label and marker per storyboard beat, grouped under the SDE sections, on the music's real peaks). Places no clips; the editor cuts, grades and finishes by hand. Use when an editor says markers, SDE guide, storyboard to timeline, mark the music, or starts an SDE cut. Wedding and corporate.
argument-hint: "[project folder] [track 2 file] [track 1 file]"
---

# SDE guide: the storyboard on the timeline

The SDE is cut by hand. Claude places no clips, grades nothing and adds no effects. Claude lays the storyboard onto an empty timeline as labels and markers, and the editor fills it.

## The goal
Storyboard in, Final Cut Pro project out: the two chosen songs joined into one music clip, and the storyboard as markers on it. The editor opens the project and starts cutting.

## What you need
- The project folder.
- The storyboard export: on the Buwan Storyboard page, Export → JSON, saved in the project folder with "storyboard" in the file name. It names the two songs.
- The two songs, downloaded into `<project>/music/`. Keep the file names Artlist gives them: the tool matches files to the storyboard's song titles by name. Track 1 = intro, track 2 = story through the outro.
  - If an Artlist connector is connected in this session, offer to download the storyboard's two songs into `<project>/music/` with it (the storyboard has their Artlist links; take the instrumental version when the storyboard says so). If not, give the editor the two links and the folder.
- Final Cut Pro is the default. Premiere Pro (`--app premiere`) gets a sequence with the same music file and sequence markers. Resolve is not covered yet.

## Run it
With the Buwan MCP server (preferred): call `sde_markers` with `project_dir` only. It finds the storyboard and the music by itself. Before it, call `project_status` for the project to see where the last editor stopped.

Without the server: `node "${CLAUDE_PLUGIN_ROOT}/scripts/assemble.js" markers <project>` (options: `--main <track 2>` `--intro <track 1>` `--storyboard <file>` `--intro-seconds <n>` `--intro-from <n>` `--length 9:00` `--app final-cut|premiere|both` `--shape wedding|corporate` `--no-music`)

It writes `edit/sde-guide/`:
- `SDE Music.wav` — the two songs joined. Track 1 runs for the storyboard's intro length (the beats before the switch to track 2), from the song's own opening, and ends on a downbeat whose last hit rings out as track 2 comes in from its beginning. 48 kHz stereo. The downloaded songs are never changed.
- `SDE Guide.fcpxml` — the project.
- `sde-guide.md` — every section and beat with its time and note. `sde-markers.json` — the same as data.

A film longer than its two songs (a corporate film with many speakers, 8 to 10 minutes): set the length in the storyboard export (`project.length`, e.g. `"9:00"`) or pass `length`. The tool repeats a stretch of whole bars from the body of track 2, before its climb, until the film is that long; the song still starts and ends as written. Every repeat point is a to-do marker named `MUSIC REPEAT`: tell the editor to listen across each one and cover it with a speech line or a 1 s crossfade if the join is heard. When the storyboard gives its speech beats a length (`dur`), the sections take the room those beats ask for, so eight 30 s speakers get about four minutes of KEYNOTE HOLD, one label each.

The intro too short, too long or starting in the wrong place? Run again with `intro_seconds` or `intro_from` (seconds into track 1).

No music yet: it still writes the project, timed by the storyboard alone, on a gap. Run again when the songs are in.

## Two shapes, picked from the storyboard's shoot type
- **Wedding**: cold open, letter in, peak 1, drop-out, letter with the ceremony as punctuation, build 2, reactions, vow hold, climb, peak 2, kiss, resolve, final hold, title, logo (house rules → "The SDE shape").
- **Corporate**: cold open and hook burst on the intro track (title on the first hit, arrivals, poses, shoutouts), first voice as track 2 starts, welcome and soundbites, keynote hold, reactions, program and together, climb, energy peak, the shout on the peak, closing line, final hold, tagline card, logo.

Peaks come from the song. Section starts land on bars. Each storyboard beat gets a share of its section by its planned length.

## Tell the editor, in this order
1. **The warnings.** Song too short for the shape, no room for a second peak, loud music under the held speech, a peak too slow for 15 cuts in 30 s, a tempo that does not match the storyboard's song, or "no music: timed by the storyboard". Never hide one.
2. **The sections and beats**, as a short table: time, length, name.
3. **The import step** for Final Cut Pro: File → Import → XML → `SDE Guide.fcpxml`, or offer to open it for them (`open -a "Final Cut Pro" "<project>/edit/sde-guide/SDE Guide.fcpxml"`; Final Cut asks which library). Open the project "SDE Guide · <client>".

## What the editor sees in Final Cut Pro
- **Primary storyline**: one music clip, `SDE Music`, the two songs already joined. With no music it is one gap; run the guide again when the songs are downloaded.
- **Row 2 labels**: one switched-off title clip per section, as long as the section (HOOK BURST, KEYNOTE HOLD, ENERGY PEAK…).
- **Row 1 labels**: one switched-off title clip per storyboard beat, numbered as in the storyboard (`04 Arrivals at the door…`).
- The labels are disabled clips, so they never show in the picture or the export. Delete a label when its beat is cut, or leave them.
- **Markers** on the primary clip carry the same names, so the Timeline Index (Tags) lists the whole film: sections are chapter markers, must-have beats are to-do markers, other beats and cut points are standard markers. Tick a to-do marker when the beat is in.
- **Cut marks** (`cut 2`, `cut 3`, `open shot 2`, `hold shot 2`) are suggested cut points on the beat in the burst and held sections. Everywhere else, cut to the speech.

Connect footage above the primary storyline (Q). Do not insert into or replace the primary clips: the labels and markers are attached to them.

## After
- `log_activity` with step `SDE markers`: which storyboard and tracks, the warnings, what is next.
- New music, a new cut-off or a changed storyboard: export the storyboard again and run it again. It overwrites `edit/sde-guide/`; import the new file as a new project and copy your clips across, or keep cutting in the old one and use `sde-guide.md` as the reference.
- When the cut is done: `/buwan:proof-gate <edl> --mode sde`.

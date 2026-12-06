---
name: markers
description: SDE guide for Final Cut Pro — turns the storyboard into a labeled, empty timeline (one label and marker per storyboard beat, grouped under the SDE sections, on the music's real peaks). Places no clips; the editor cuts, grades and finishes by hand. Use when an editor says markers, SDE guide, storyboard to timeline, mark the music, or starts an SDE cut. Wedding and corporate.
argument-hint: "[project folder] [track 2 file] [track 1 file]"
---

# SDE guide: the storyboard on the timeline

The SDE is cut by hand. Claude places no clips, grades nothing and adds no effects. Claude lays the storyboard onto an empty timeline as labels and markers, and the editor fills it.

## What you need
- The project folder.
- The storyboard export: on the Buwan Storyboard page, Export → JSON, saved in the project folder with "storyboard" in the file name.
- The music, when it is downloaded: track 2 (the story through the outro) and track 1 (the intro) if there is one. Without music the guide still works, timed by the storyboard's own lengths; run it again when the music is in.
- Final Cut Pro is the default. Premiere Pro (`--app premiere`) gets sequence markers and needs the music. Resolve is not covered yet.

## Run it
With the Buwan MCP server (preferred): call `sde_markers` with `project_dir`, and `main_track` / `intro_track` when there is music. Before it, call `project_status` for the project to see where the last editor stopped.

Without the server: `node "${CLAUDE_PLUGIN_ROOT}/scripts/assemble.js" markers <project> [--main <track 2>] [--intro <track 1>] [--storyboard <file>] [--app final-cut|premiere|both] [--shape wedding|corporate]`

It writes `edit/sde-guide/`: `SDE Guide.fcpxml`, `sde-guide.md` (every section and beat with its time and note), `sde-markers.json`.

## Two shapes, picked from the storyboard's shoot type
- **Wedding**: cold open, letter in, peak 1, drop-out, letter with the ceremony as punctuation, build 2, reactions, vow hold, climb, peak 2, kiss, resolve, final hold, title, logo (house rules → "The SDE shape").
- **Corporate**: cold open and hook burst on the intro track (title on the first hit, arrivals, poses, shoutouts), first voice as track 2 starts, welcome and soundbites, keynote hold, reactions, program and together, climb, energy peak, the shout on the peak, closing line, final hold, tagline card, logo.

Peaks come from the song. Section starts land on bars. Each storyboard beat gets a share of its section by its planned length.

## Tell the editor, in this order
1. **The warnings.** Song too short for the shape, no room for a second peak, loud music under the held speech, a peak too slow for 15 cuts in 30 s, a tempo that does not match the storyboard's song, or "no music: timed by the storyboard". Never hide one.
2. **The sections and beats**, as a short table: time, length, name.
3. **The import step** for Final Cut Pro: File → Import → XML → `SDE Guide.fcpxml`. Open the project "SDE Guide · <client>".

## What the editor sees in Final Cut Pro
- **Primary storyline**: the music (two clips when there is an intro track). With no music it is one gap; drop the music under it later or run the guide again.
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

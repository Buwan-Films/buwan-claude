---
name: markers
description: SDE guide markers — lays the Buwan SDE shape onto the music the editor picked as named markers (cold open, letter in, peak 1, drop-out, vow hold, peak 2, kiss, final hold, title) for Premiere Pro or Final Cut Pro. Places no clips; the editor cuts by hand. Use when an editor says markers, SDE guide, mark the music, beat markers, or starts an SDE cut.
argument-hint: "[project folder] [track 2 file] [track 1 file]"
---

# SDE guide markers

The SDE is cut by hand. Claude does not place clips. Claude marks the music so the cut has the SDE shape (house rules → "The SDE shape", measured from `reference/sde-reference.html`), and the editor fills it.

## What you need
- The project folder.
- Music track 2 (the story through the outro). Track 1 (the intro) if the film has one.
- The storyboard export, if there is one: on the Buwan Storyboard page, Export → JSON, saved in the project folder with "storyboard" in the file name. Without it the markers carry the shape only.
- The editor's app (`${user_config.nle}`): Premiere Pro or Final Cut Pro. Resolve is not covered yet.

## Run it
With the Buwan MCP server (preferred): call `sde_markers` with `project_dir`, `main_track`, `intro_track`. Before it, call `project_status` for the project to see where the last editor stopped.

Without the server: `node "${CLAUDE_PLUGIN_ROOT}/scripts/assemble.js" markers <project> --main <track 2> [--intro <track 1>] [--storyboard <file>] --app <premiere|final-cut>`

It writes `edit/sde-guide/`:
- `SDE Guide.xml` (Premiere Pro) or `SDE Guide.fcpxml` (Final Cut Pro)
- `sde-guide.md` — every section with its timecode, what goes there, and the storyboard beats that belong to it
- `sde-markers.json` — the same as data

## Tell the editor, in this order
1. **The warnings.** They say when the song does not fit the shape: under 2:30, no room for a second peak, loud music under the vow, peak 2 too slow for 15 cuts in 30 s, or a tempo that does not match the storyboard's song. A warning is a reason to pick another track or to cut that part by ear. Never hide one.
2. **The sections**, as a short table: time, marker, length.
3. **The import step.**
   - Premiere Pro: File → Import → `SDE Guide.xml`. A sequence named "SDE Guide" opens with the music on A1/A2 and the markers on the timeline ruler. Cut in that sequence.
   - Final Cut Pro: File → Import → XML → `SDE Guide.fcpxml`. The project has the music in the primary storyline and the markers on the music. Connect video above it (Q); do not replace the music clips, the markers live on them. Section markers are chapter markers (orange), the kiss, letter in, title and logo are to-do markers (red), cut points are standard markers (blue).

## Reading the markers
- **Section markers** name the part and say what goes there. In Premiere they span the whole section.
- **Cut marks** (`cut 2`, `cut 3`, `open shot 2`, `slow shot 2`, `vow shot 2`) are suggested cut points on the beat: about 3 s in the cold open, 2.2 s in peak 1, 2.4 s in build 2, 3.5 s in the vow hold, 1.5 s in peak 2. Everywhere else, cut to the speech.
- **KISS** sits on peak 2, even when that is out of order.
- **FINAL HOLD** is one shot to the end; TITLE and LOGO END CARD sit over it.

## After
- `log_activity` with step `SDE markers`: which tracks, the warnings, what is next.
- New music or a changed storyboard: run it again. It overwrites `edit/sde-guide/`; import the new file and delete the old sequence or project.
- When the cut is done: `/buwan:proof-gate <edl> --mode sde`.

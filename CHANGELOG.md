# Changelog

## buwan 1.22.1 — 2026-12-17  (/plugin marketplace update buwan-films, /reload-plugins)
**Fix: vertical (9:16) kit graphics rendered cropped.**
- Every kit 05 Social component (05.01–05.08: hook screen, chapter card, location tag, BTS label, tip card, countdown teaser, kind words card, CTA end screen) was laid out at 1920×1080 inside the 1080×1920 frame: cut off on the right, empty below the middle. They now render full height. Horizontal components are unchanged.
- Re-render any 05 Social clip made with an earlier version.

## buwan 1.22.0 — 2026-12-07  (/plugin marketplace update buwan-films, restart Claude Code)

Films longer than their two songs (corporate films with many speakers).

- **Film length.** Set `project.length` in the storyboard export (e.g. `"9:00"`), or pass `length` to `sde_markers` / `--length` to `assemble.js markers`. When the intro cut plus track 2 is shorter than that, a stretch of whole bars from the body of track 2 (before its climb) is repeated until the film is that long. The song still starts and ends as written, so the peak, the shout and the ending stay on the song's own finale. Seams sit on downbeats with a 40 ms crossfade.
- Every repeat point is a to-do marker, `MUSIC REPEAT 1…n`, with a note to listen across it. Not verified by ear on real songs: the repeat is chosen by bar count and level only, not by harmony.
- **Sections follow the storyboard's speech lengths.** When speech beats carry a `dur`, each middle section takes the room its beats ask for, so eight 30 s speakers get about four minutes of KEYNOTE HOLD with one label each. Storyboards without speech lengths keep the fixed proportions.
- No hold-shot cut marks through a KEYNOTE / VOW section longer than 90 s; the speaker labels mark it instead.

## buwan 1.21.0 — 2026-12-06  (/plugin marketplace update buwan-films, restart Claude Code)
**The storyboard on the Final Cut timeline. Corporate shape.**
- `/buwan:markers` now turns the storyboard into a labeled, empty Final Cut Pro timeline. Nothing else is done for the editor: no clips, no grade, no effects.
  - Two rows of switched-off title clips above the primary storyline: the sections, and one label per storyboard beat (numbered as in the storyboard, as long as its share of the section). Disabled, so they never show in the picture or the export.
  - The same names as markers on the primary clip (sections = chapter markers, must-have beats = to-do markers, other beats and cut points = standard markers), so the Timeline Index lists the film.
  - Each beat's storyboard note travels in its marker.
- **The music is found, cut and joined.** Put the two downloaded songs in `<project>/music/`; the tool matches them to the storyboard's song titles by file name (instrumental preferred when the storyboard says so). Track 1 is cut to the storyboard's intro length from the song's opening and ended on a downbeat whose last hit rings out; track 2 follows from its beginning. The result is one file, `edit/sde-guide/SDE Music.wav`, and it is the single primary clip that carries every marker. `--intro-seconds` / `--intro-from` change the cut. The downloaded songs are never changed.
- `/buwan:markers <project>` and the MCP tool `sde_markers(project_dir)` need nothing else: they find the storyboard export and the music by themselves, and say which songs to download when one is missing.
- New **corporate shape**, picked when the storyboard's shoot type is corporate: cold open and hook burst on the intro track, first voice as track 2 starts, welcome and soundbites, keynote hold, reactions, program, climb, energy peak, the shout on the peak, closing line, final hold, tagline card, logo. Section lengths are a first judgment, not measured from a reference film: tune `SHAPES["corporate"]` in `assemble/markers.py` after the first real jobs.
- **Works without music**: with only the storyboard export, the guide is timed by the storyboard's own lengths (a gap as the primary storyline). Run it again when the tracks are downloaded.
- The kiss (wedding) and the shout (corporate) now close the burst, on its last strong hit.
- Lower-third cards are overlays: they no longer take their own stretch of time.
- BTS / social beats are left out of the film guide.
- Final Cut Pro is the default output (`--app premiere` or `both` for Premiere; `--shape` to force a shape). MCP tool `sde_markers`: `main_track` is optional, and it returns the beats with their times.
- Not yet checked in Final Cut Pro itself: import `SDE Guide.fcpxml` once and confirm the two label rows, the markers and the music land as described.

## buwan 1.20.1 — 2026-12-06  (/plugin marketplace update buwan-films, /buwan:setup-kit, restart Claude Code)
**setup-kit builds the engine's Python on 3.10 or newer.**
- The Buwan MCP server's `mcp` package needs Python 3.10+. The Mac's stock `python3` is 3.9, so on a Mac set up before 1.20 the "Assemble engine (Python)" check failed and the server could not start.
- `/buwan:setup-kit` now looks for Python 3.13 down to 3.10 (Homebrew included) before the stock one, and says `brew install python@3.12` when none is found.
- An environment built on an older Python is set aside (`~/.buwan/venv-old-<time>`) and rebuilt. Delete the old folder once the check passes.

## buwan 1.20.0 — 2026-12-06  (/plugin marketplace update buwan-films, /buwan:setup-kit, restart Claude Code)
**The SDE is cut by hand, to markers. And a Buwan MCP server.**
- New `/buwan:markers` and engine command `assemble.js markers`: the SDE shape laid onto the music the editor picked, as named markers. No clips are placed.
  - Sections: cold open, letter in, peak 1, drop-out, letter with the ceremony as punctuation, build 2, reactions, vow hold, climb, peak 2, kiss, resolve, final hold, title, logo end card.
  - Peaks come from the song (loudest 30 s windows), never from the reference film's timestamps. Section starts snap to bars.
  - Cut marks on the beat where the shape has a cut rate: about 3 s in the cold open, 2.2 s in peak 1, 2.4 s in build 2, 3.5 s in the vow hold, 1.5 s in peak 2.
  - With a Buwan Storyboard export (JSON) in the project folder, each section lists the storyboard beats that belong to it.
  - Warnings when the song does not fit: under 2:30, no room for a second peak, loud music under the vow, fewer than 15 cuts in 30 s at peak 2, final hold under 20 s, tempo different from the storyboard's song.
  - Output in `edit/sde-guide/`: `SDE Guide.xml` (Premiere Pro: a sequence with the music and sequence markers), `SDE Guide.fcpxml` (Final Cut Pro: the music in the primary storyline, markers on the music; valid against Apple's DTD), `sde-guide.md`, `sde-markers.json`. Resolve: not yet.
- `/buwan:sde`: the rough-cut stage is now "by hand, to the guide markers". The built SDE Cut (`assemble.js build`) stays, on request only.
- New **Buwan MCP server** in the `buwan` plugin (`mcp/server.py`), six tools: `sde_markers`, `get_storyboard`, `get_brand_kit`, `log_activity`, `project_status`, `studio_info`.
  - `log_activity` / `project_status` write and read the shared Edit Log in Notion ("Buwan Films — Edit Log"), so every editor's Claude knows where a project stands. A copy of each line is kept in `<project>/edit/activity-log.jsonl`. With no token or no internet the local copy is used and Claude says so.
  - New plugin setting **Notion token** (kept in the system keychain, never in the repo).
  - `get_brand_kit` reads the new `kit/brand.json` (palette, fonts, logo, looks, audio and timeline specs, per shoot type).
- Setup after updating: `/buwan:setup-kit` (installs the `mcp` Python package into `~/.buwan/venv`), then restart Claude Code. Works with mcp 1.x and 2.x.
- Self-test covers the markers (section order, files well-formed, FCPXML DTD-valid).
- Not yet checked in the apps themselves: import `SDE Guide.xml` into Premiere Pro and `SDE Guide.fcpxml` into Final Cut Pro on the selftest project once, and confirm the markers, their colours and the music land as described.

## Docs — 2026-11-17
- Wedding Film Playbook and Premiere Runbook brought up to date with the current flow:
  - studio camera names and folders, including 5-BTS
  - the SDE reference shape
  - camera profiles
  - storyboard bundle → basics → import → sync → multicam → Story-Lock → rough cut → finish → deliver
  - every shoot type
- README's Premiere section now describes the basics as they run today.
- `docs/ARTIFACTS.md`: added the Wedding Film Playbook and the Premiere Runbook (copies in `reference/`), each with what is out of date against the house rules.
- `docs/ARTIFACTS.md`: one index of the studio pages (workflow, storyboard, edit pipeline, Premiere and Final Cut pipelines, video kit, SDE reference) with what each is for, who uses it and its copy in `reference/`. Linked from the README. No plugin change; no update needed.

## buwan 1.19.0 — 2026-11-17  (/plugin marketplace update buwan-films, /reload-plugins)
**BTS for social on every shoot.**
- New role, BTS, in `docs/ROLES.md` and on the Studio flow page's role filter. There is a BTS shooter on every shoot, filming vertical clips of the crew at work for Facebook, Instagram, TikTok and YouTube Shorts.
- New `/buwan:bts`:
  - plans the BTS shots and the posting rules from the storyboard: platforms, earliest post date, client OK, tags, posting plan
  - picks the best clips and drafts the posts (specs, captions, hashtags, kit 05 Social labels) in `edit/social/`
  - checks the "never post" list before a person posts. Claude never posts.
- Engine: a camera folder named BTS (`5-BTS`, or behind-the-scenes) is copied into the `_ENHANCED_` folder exactly as shot. It gets no exposure or white balance fix (phone HDR stays as it is), no cull and no transcript. `premiere-import` bins it as `5-BTS` with the Rose label and the Description "BTS for social".
- The house rules have a "BTS for social" section: never post before the earliest post date (wedding: after the SDE screening, no bride reveal before the ceremony; commercial: after the client's launch; corporate: after the client's OK); music licensed for social; never the film's track before delivery.
- The Storyboard page has a BTS camera in the shot list, a BTS beat in every starter flow, a Social panel, and `social/bts-plan.md` in the bundle.

## buwan 1.18.0 · buwan-premiere 1.12.0 — 2026-11-17  (/plugin marketplace update buwan-films, update both plugins, /reload-plugins)
**Corporate in the basics, and a new shoot type: commercial / reels.**
- The engine knows the shoot type: the project folder suffix (`_wedding`, `_prenup`, `_corporate`, `_commercial`; `_reels` and `_ads` count as commercial) or `--shoot <type>` on `exposure`, `update` and `transcribe`. The type is remembered in `edit/assemble/shoot.json`. Default: wedding.
- **White balance per type:** weddings and prenups keep natural warmth, as before (+0.3 stops). Corporate (+0.1) and commercial (+0.08) jobs are clean and brand-true, so products and brand colours read true. Blue casts and tint are fixed the same way for every type. `exposure_report.md` names the policy it used.
- **Transcript labels per type:** corporate uses keynote/talk · panel/Q&A · awards · interview; commercial uses testimonial · script/voice-over · interview. Weddings keep vows · mass · speech/toast · interview/message.
- **`/buwan:multicam` moment types:** `keynote` → KEYNOTES/, `panel` → PANELS/, `testimonial` → TESTIMONIALS/, `voiceover` → VOICEOVER/.
- **Commercial / reels:**
  - Script-Lock: the client approves the script before the shoot.
  - Beats: hook → problem → product hero → details → people → testimonial → offer → CTA → logo.
  - Proof gate: 1–2 s average, the first cut ≤ 3 s, the longest shot ≤ 6 s, the length on a 6/15/30/60/90 s spot.
  - Deliverables: spots per length, 9:16 reels as their own film, 1:1 and 4:5 feed, clean versions.
  - Delivery: a music licence that covers paid ads, the usage the client bought, talent and location releases.
- The Storyboard page and the Studio flow page have the commercial type. `/buwan-premiere:wedding-day` runs the same for any shoot day.
- The self-test passes.

## buwan 1.17.0 — 2026-11-17  (/plugin marketplace update buwan-films, /reload-plugins)
**Plan → shoot → edit → deliver, for wedding, prenup and corporate.**
- **00 Plan:** the Storyboard page is now the first step of every job. Its bundle goes into `edit/storyboard/` (`/buwan:intake` makes the folder). `/buwan:plot` uses `storyboard.json` as the skeleton and puts the real transcript lines into the planned beats. Planned words never go on screen unless someone said them. Beats with no matching line are listed as "Planned, not found". `/buwan:rough-cut` starts from the planned shots, cameras, hold/burst and the clip names the shooters ticked. `/buwan:graphics` takes the card text the client signed off. `/buwan:review` lists planned beats, must-have shots and changed cards that are missing from the cut.
- **Shot list:** the Storyboard page has a Shot list view, grouped by camera. The camera names now match the card folders: Creative / Glider, Main, 3rd Cam, Drone, Audio. It has must-haves, a captured tick and clip names, and saves live so the crew can use it on the day. The page also gains wedding and corporate starter flows and a `shot-list.md` in the bundle.
- **Prenup is a shoot type:** projects end in `_prenup`. It has its own beats (the shot flow), a Shot-Lock in place of the speech lock, and its own deliverables (prenup film, save-the-date, teasers). The proof gate has a prenup branch: 2.5–3 s average, a burst of ≥12 cuts in 30 s, a 6 s+ hold, 2–5 min.
- **09 Deliver:** new `/buwan:deliver`. It writes `exports/DELIVERY.md` (files, link, client message), records the music licence (a track with no licence record blocks delivery), counts revision rounds against the contract, and runs a backup check (two copies of the originals, project and masters). It then writes `edit/CLOSED.md`. Claude never sends, uploads or deletes anything; the owner says when the cards may be formatted.
- **Roles:** new `docs/ROLES.md` covers the owner, lead shooter, shooters, audio, data wrangler and editor. New `docs/STUDIO-WORKFLOW.md` has the steps per shoot type. The Studio flow page (`reference/studio-flow.html`) can light up just one role's steps.
- The session rule card asks for the shoot type as wedding, prenup or corporate, and names the storyboard and `/buwan:deliver`.

## buwan 1.16.0 · buwan-premiere 1.11.0 — 2026-11-13  (/plugin marketplace update buwan-films, update both plugins, /reload-plugins)
**The enhanced folder holds every clip of the day.**
- `render` renders only the clips that need something (an exposure or white-balance fix, a shaky best cut, or a baked look) and copies every other clip as it is into the same `_ENHANCED_` folder: same camera/card folders, same name and extension. On the same drive the copy is an APFS clone (instant, no extra space), otherwise a byte copy; sizes are checked. `render_log.csv` kind `copy`.
- Why: re-encoding an unchanged clip only adds a generation of compression (8-bit sources gain nothing from a 10-bit re-encode) and most of the render time. The camera original is the best source for the grade (e.g. a film-emulation finish after the edit). On a 815-clip wedding: 151 clips rendered instead of 815.
- `--only fixed` now also includes the shaky best cuts and copies nothing; `--only copy` only copies; `--reencode-all` brings back the old behaviour (every clip to HEVC 10-bit, e.g. for smooth playback of 4:2:2 10-bit H.264 — or use Premiere proxies for that camera).
- `/buwan:sync` (`update`) does the same for new cards. `premiere-import` picks up the copied originals (.mp4/.mov/.mxf/.mts/.m4v/.avi) next to the rendered .mov.
- `selftest` renders the synthetic wedding and checks the enhanced folder is complete and the copies match their sources.

## buwan 1.15.0 · buwan-premiere 1.10.0 — 2026-11-12  (/plugin marketplace update buwan-films, update both plugins, /reload-plugins)
**Transcribe on arrival.**
- `/buwan:sync` now transcribes after the render: every camera clip with sound (≥ 20 s, not culled, not aerial, loud enough) that has no transcript yet. On the first sync after the basics that includes the basics' clips.
- Local whisper.cpp large-v3-turbo with the Silero voice detector; nothing leaves the computer. About 35× real time (68 min of ceremony and reception in ~2 min on Apple Silicon). Taglish kept as spoken.
- Out: `edit/transcripts/<camera>/<card>/<clip>.srt` + `.txt`, `edit/assemble/transcripts.json`, `edit/transcripts_report.md` (clips with speech, what they sound like — vows · mass · speech/toast · interview/message · talk — and the first words). `/buwan:plot` starts from these.
- On its own: `assemble.js transcribe <project> [--clips C0823] [--language auto|tl|en]`. `update --no-transcribe` skips it.
- `/buwan:setup-kit` installs whisper.cpp and downloads the model (1.6 GB) and the voice detector.

**One-command import into Premiere.**
- `assemble.js premiere-import <project>` → `edit/premiere/enhanced.json`; bridge step `enhanced` imports the newest `_ENHANCED_` folder into `ENHANCED <date-time>/<camera>` bins (300 per call, repeat while `remaining > 0`).
- Drone clips Teal (08 Drone); clips with speech Mango (01 Speech) with "<sounds like>: <first words>" in the Description column, so the Project panel search finds a clip by a word from the vows. Smoothed Creative clips say so.
- Run it again after each `/buwan:sync`: only the new files are imported; clips whose transcript arrived later get their label and Description. Anything the editor moved, renamed or relabelled is kept. No sequences.
- Fixed: the Description written on flagged clips by `organize` used the wrong Premiere call and was silently skipped.

## buwan 1.14.0 · buwan-premiere 1.9.3 — 2026-11-11  (/plugin marketplace update buwan-films, update both plugins, restart)
**White balance in the basics.**
- `exposure` now also reads each clip's colour cast from its neutral surfaces (whites, greys, walls) and sets a gentle per-channel fix, baked into the enhanced clip together with the exposure fix. No grade.
- Natural warmth is kept (up to +0.3 stops); only warmth beyond it is pulled back partly. A blue cast or a green/magenta tint is corrected most of the way. Never more than 0.5 stops; brightness is kept.
- Left alone and listed: aerials (drone), clips with nothing neutral, clips whose light changes through the clip.
- `edit/exposure_report.md` has a second table, "White balance". `render_log.csv` says the gains used.
- **Highlights kept for the grade:** clips with an exposure or white-balance fix used to lose the camera's superwhites (above 100%) in the RGB step, flattening the brightest highlights. The render now squeezes the levels under white in YUV first and undoes it after, so every enhanced clip keeps the full highlight range for `/buwan:grade`. Clips with no fix were never affected.
- Older runs: `exposure <project>` (exposure readings reused), then `render <project> --only fixed --redo --out <_ENHANCED_ folder>` re-renders every clip with an exposure or white-balance fix, in place (`--only wb` for white balance only).
- `/buwan:grade` says what the enhanced clips are (Rec.709 10-bit, no Log, superwhites kept) and how each app should interpret them.

## buwan 1.13.0 · buwan-premiere 1.9.2 — 2026-11-10  (/plugin marketplace update buwan-films, update both plugins, restart)
**`/buwan:sync`: new clips during an ongoing wedding.**
- Finds only the clips that are new since the last run, checks them, fixes their exposure, cuts and smooths the shaky Creative/Glider ones, and renders them into the newest `_ENHANCED_` folder. The clips already there are skipped; the raw folder is only read.
- Engine: `assemble.js update <project>`. `cull` and `steady` now reuse their earlier results (`--remeasure` to check everything again); `exposure` already did.
- Can run on its own all day: `/loop 20m /buwan:sync <project>`.

**`/buwan:multicam` takes the clip names the editor gives.**
- `--clips C0823 C0017 ZOOM0003`: each name is found under the raw folder. Only the listed clips are used.
- If two cameras share a name, it stops and lists them; add the camera folder (`2-Main/C0823` or `Main/C0823`).

## buwan-premiere 1.9.1 — 2026-11-10
- wedding-day skill and the pipeline pages: camera folders are 1-Creative / Glider, 2-Main, 3-3rd Cam, 4-Drone, Audio.

## buwan 1.12.1 — 2026-11-10
- House rules, graphics, end-card and assemble skills: the film always ends 07.09 wedding title → 06.08 logo end card.

## buwan 1.12.0 · buwan-premiere 1.9.0 — 2026-11-10  (/plugin marketplace update buwan-films, update both plugins, restart; then /buwan:setup-kit once to re-render 06.08)
**The couple's names: kit 07.09 "Wedding title" and `/buwan:title`.**
- **The look:** a see-through title over the last calm wide shot of the couple, no panel, no letterbox.
  - "The Wedding of" in Cormorant Garamond 50 px at the top.
  - The names in Cinzel capitals, 52 px, with wide tracking that opens from .62 em to .92 em, joined by "and".
  - A gold hairline, then "BUWAN FILMS" in gold Cinzel 20 px at the foot.
  - It fades in out of a soft blur, holds, and fades out 6.2–7.2 s by itself, before the 06.08 end card.
- **`/buwan:title "<Name> and <Name>"`:** checks the spelling, renders the title with the real names (`render-kit.js render 07.09 --text …`), and places it.
- **Premiere bridge step `title`:** imports into `11 Graphics` and lays the title on the first free track above V1 over the last 7.4 s of picture, with a marker. Nothing in the cut moves.
- The engine's end marker, the graphics, SDE and end-card skills and the house rules now name 07.09 as the closing title (07.07 stays as the SDE title plate).
- **06.08 end card:** the petals are now crescent moons, 40 of every size drifting and turning, and a ring of 18 crescents bursts out from the logo on the bloom.
- House rules, graphics, end-card and assemble skills: the film always ends 07.09 wedding title → 06.08 logo end card (the "title plate" wording at the end is gone).

## buwan 1.11.0 · buwan-premiere 1.8.0 — 2026-11-10  (/plugin marketplace update buwan-films, update both plugins, restart; then /buwan:setup-kit once to prerender the new card)
**The logo end card (kit 06.08) and `/buwan:end-card`.** The last shot of every film is now the official emblem landing on black (7.7 s), in the spirit of the studio's reference SDE ending.
- **The animation, "two become one":**
  - 0.2–0.75 s: two crescent blades, one from each side, sweep in and cross over the logo. Small Buwan crescents break off along each cut.
  - 0.8–1.4 s: they draw two interlocking rings, like wedding bands.
  - 1.35–1.85 s: the rings glide together into the logo's ring.
  - 1.85 s: a warm ivory bloom and a heartbeat pulse. The official logo file itself (never redrawn), cut into seeded shards, snaps in with a soft gold glow behind it.
  - Petals (ivory, blush, gold) and small moons drift down throughout.
  - A light sheen crosses the gold, BUWAN (2.8 s) and FILMS (3.3 s) rise out of a blur, and a slow push-in runs throughout.
  - It fades to black 6.4–7.3 s.
  - Output: ProRes 4444, 1920×1080, 23.976. Layers in `reference/assets/buwan-emblem.png`, `buwan-word.png`, `buwan-films.png`.
- **`/buwan:end-card`:** appends the card after the last picture and only appends; nothing in the editor's cut moves.
  - **Premiere:** bridge step `endcard` (`premiere-snippet.js endcard - "{file, sequence}"`; needs no manifest). It imports the card into `11 Graphics`, places it on V1 after the last video clip, and adds a marker.
  - **Final Cut / Resolve:** append by hand (steps in the skill).
  - **Exported film:** `scripts/end-card.js append <film>` → `<film>_endcard.mp4`, with the card conformed to the film's size and frame rate and the sound padded under it.
- The SDE timeline's end marker now asks for 06.08 after the title plate. The graphics and SDE skills, house rules and README use 06.08 as the closing shot (06.02 still opens a film).
- The Buwan Video Kit page (artifact) shows the card as 06.08 and plays it.
- Kit renderer: per-component hold (`HOLD`) and still frame (`STILL_AT`), so 06.08 ends on 0.4 s of black and its PNG shows the full logo.

## buwan 1.10.0 · buwan-premiere 1.7.0 — 2026-11-09  (/plugin marketplace update buwan-films, update both plugins, restart)
**The basics no longer grade and no longer touch speech.** `/buwan:basics` and `/buwan-premiere:wedding-day` now do two things into `<raw>_ENHANCED_<date-time>/`: the exposure fix on every clip and the best cut + smooth glide on shaky Creative/Glider clips. Every other clip, interviews and vows included, keeps its original audio and full length.
- **No test render by default:** the basics go straight to the full render (shaky clips first, spot-check one while the rest renders). A short `--limit 2` test only after an engine update or with a new camera.
- **No grade in the basics.** `render` bakes no look by default (`--look <.cube>` only when asked). The exposure fix now runs as a 16-bit RGB gain: the same result within 2 luma points, and the whole render is about 2.4× faster than exposure + look (8.6 s → 3.6 s per 10 s of 1080p60 10-bit).
- **`/buwan:grade` applies the look, on request.** It builds the look from the studio's film (`assemble.js look --reference`, before/after sheet) or uses the stock LUTs, and applies it in the editing app. Premiere: the editor picks it once in Lumetri and the bridge copies it (`grade {look_from}`).
- **`/buwan:multicam` is now interviews, vows and speeches** (new `assemble.js speech`). The editor lists a moment's clips (cameras + lav/recorder), and the engine:
  - picks the best audio (SNR, clipping, level; a sound-only file wins a tie);
  - syncs the other angles to it by sound (2.5 ms; quiet camera mics still sync);
  - cleans it (high-pass, noise reduction, voice EQ);
  - cuts the dead air at the same points on every angle (20 ms fades, words never cut);
  - renders each angle with its exposure fixed, no grade, HEVC 10-bit, the clean audio at −17 LUFS / peaks −6.
  - Output: `<raw>_SPEECH_<date-time>/INTERVIEWS|VOWS|SPEECHES/<moment>/`. Each angle holds only what it covered and starts at its timecode in the cut moment, so Premiere / Final Cut / Resolve build the multicam **by timecode**. A clip that doesn't match by sound is left out and listed. Moments are saved in `edit/assemble/speech_moments.json`.
- **Camera picture profile in the house rules:** S-Cinetone 10-bit 4:2:2 on 10-bit bodies; Cine4 + Pro color on 8-bit bodies (never S-Log); drone Normal on SDE days; white balance in Kelvin. No S-Log3 on same-day jobs (the engine has no Log→709 step).
- Skills (basics, wedding-day, multicam, grade), house rules, session card, README, MAINTAINING and the pipeline pages were updated.

## buwan 1.9.0 · buwan-premiere 1.6.0 — 2026-11-09  (/plugin marketplace update buwan-films, update both plugins, restart; then /buwan:setup-kit once to build the vid.stab ffmpeg)
**The basics are now enhanced clips, nothing else.** `/buwan:basics` and `/buwan-premiere:wedding-day` read the raw folder (never written) and render new clips into a new folder next to it on every run, `<raw>_ENHANCED_<date-time>/`, with the same camera/card folders and names. No copying, no dedupe, no file organizing, no Premiere bins in the basics (those skills stay, on request).
- **`assemble.js render`:** every camera clip gets the exposure fix and then the studio look, encoded as HEVC 10-bit 4:2:0, 80 Mbps, Rec.709 tags (VideoToolbox).
  - Speech clips (interviews, letters, speeches, vows) are cut to their speech ranges with 20 ms fades, laid on the cleaned audio, and levelled again after the cut: −17 LUFS, peaks −6 dBFS. Tested at −17.8 / −16.9 LUFS on clips that came out of the clean-up at −21.3 / −18.2.
  - A speech clip with silent camera audio renders whole and is flagged.
  - Shaky Creative/Glider clips are cut to their best part and stabilized with vid.stab (two passes, smoothing 25, optimal zoom).
  - Other clips keep their original audio.
  - Speech and shaky clips render first. The run is resumable (`--out`), test runs use `--only speech|shaky|clip --limit N`, and every clip is logged in `render_log.csv`.
- **`assemble.js look --reference <studio film>`:** builds the studio look from the studio's own film.
  - The reference frames have the letterbox cropped, and black, title and B&W frames are skipped. This wedding's footage is sampled with its exposure fix applied.
  - Matched in CIE Lab: the tone curve takes 70% of the reference's contrast, with a soft film shoulder (L* 100 → 95, so whites stay white).
  - Color: a/b mean and spread are matched in 5 lightness bands, with saturation capped at +10% and near-whites protected.
  - Output: a 33-point `.cube`, `edit/assemble/look.json`, and a before / after preview sheet.
- `scripts/build-ffmpeg-vidstab.sh` builds ffmpeg 7.1.1 with libvidstab + VideoToolbox into `~/.buwan/ffmpeg-vidstab` (the system ffmpeg is untouched). `/buwan:setup-kit` runs it on macOS.
- Skills, house rules, session card, README, MAINTAINING and the pipeline pages describe the new basics. `bycategory`, `relink`, Premiere sub-bins and the `basics` bridge step remain available on request.

## buwan 1.8.0 · buwan-premiere 1.5.0 — 2026-11-09  (/plugin marketplace update buwan-films, then update both plugins and restart; reload the MCP Bridge panel)
- **The working copy, organized by category** (`assemble.js bycategory`): `<raw>_WORK/BY_CATEGORY/<category>[/Bride prep · Groom prep]/<camera>_<card>_<clip>`, the same layout as the bins. Clips are APFS clones of `RAW_COPY` (instant, no extra space; a hard link or copy on other drives). Cull rejects are left out, flagged clips sit in `00 Flagged/<reason>`, and each shaky Creative clip with a best cut is trimmed to it without re-encoding (`…_best_<in>-<out>`; the full clip stays in `RAW_COPY`). The originals and `RAW_COPY` are only read. `BY_CATEGORY/` is protected by the source-protection hook like `RAW_COPY/`. The map is in `edit/assemble/bycategory.json`, the log in `logs/bycategory.csv`.
- **Premiere relink** (bridge `relink`, in batches): project items point at their `BY_CATEGORY` clone. Same bytes, so subclips and sequence clips are unaffected. Trimmed clips stay on `RAW_COPY` so their ranges hold. Every bridge step still finds a clip by its `RAW_COPY` path after the relink.
- **Exposure before the look** (`assemble.js exposure`): every camera clip is measured in 8-bit on keyframes. A clip outside the look's average-brightness band from `kit/grade/targets.json` (Warm 55–150) gets a gentle Lumetri Basic Correction > Exposure fix, nudging it just inside the band, at most ±1.5 EV, and never clipping highlights. Low-key shots (dark with nothing bright, e.g. rings on black) are left alone and listed. Report: `edit/exposure_report.md`. The bridge `grade` step sets Exposure per clip before the look.
- **Premiere 26.x and LUTs:** a script can't load a LUT into Lumetri (a file path is refused with "Illegal Parameter type", and a list position doesn't load a user LUT; verified by exported frames). The grade step therefore sets Lumetri and the per-clip Exposure (tested: 479 clips, 0 failures). The editor picks Creative → Look → Buwan_* once on one clip, and `grade {look_from:"<sequence>/<index>"}` copies it to the rest (copy being verified). `/buwan:setup-kit` now installs the Buwan LUTs into Premiere's Creative look list (macOS `~/Library/Application Support/Adobe/Common/LUTs/Creative`, Windows `%APPDATA%\Adobe\Common\LUTs\Creative`); restart Premiere once. Grade and relink run in batches (`{start, limit}`), and relink also moves subclips (speech ranges) to `BY_CATEGORY`.
- **The basics now grade what they make:** bridge `basics` = import → organize → deadair → aroll → steady → relink → grade (exposure + look) on A-Roll clean and STABILIZE – Warp. The editor's own sequences are graded only when asked; Premiere can't script effects on bin clips. Hand-off note, house rules, basics, wedding-day, premiere-apply, README, MAINTAINING, session card and the pipeline pages were updated. Bridge `targetSequence` opens the sequence so QE effects land.

## buwan 1.7.0 · buwan-premiere 1.4.0 — 2026-11-09  (/plugin marketplace update buwan-films, then update both plugins and restart)
- **Prep sub-bins: Bride prep / Groom prep.** `02 Prep & Details` is split into `02 Prep & Details/Bride prep` (the bride, her mother, bridesmaids, her room, robes, makeup, gown, her letter) and `Groom prep` (the groom, groomsmen, his room, suiting up, his letter); objects on their own (rings, shoes, watch, invitation, vow books) stay in `02`. Decided from one frame per prep clip, never from the folder alone, and saved as `edit/assemble/subbins.json`. Premiere: the bridge `organize` step moves the clips into the sub-bins with the Tan label kept. Final Cut: a `Bride prep` / `Groom prep` keyword next to the category. Allowed names live in `assemble/premiere.py` (`SUB_BINS`) and the house rules.
- Same-day categorizing now includes that one-frame pass over the prep clips. The same contact sheets catch what folder names and audio miss: venue façades and signs (→ `06 Establishing`) and letters, vows or interviews read on camera (→ `01 Speech`). House rules, organize, basics, wedding-day, premiere-apply, README, MAINTAINING and the pipeline pages were updated.

## buwan 1.6.0 · buwan-premiere 1.3.0 — 2026-11-08  (/plugin marketplace update buwan-films, then update both plugins and restart)
A new rule, so a minor version (it first went out as 1.5.2 / 1.2.2 in bf9be28; same content). The Premiere, Final Cut and Edit Pipeline artifacts now show it, and their pages are saved in `plugins/buwan/reference/`.
- **Steady — best cut first, stabilize gimbal shots only.** Every shaky Creative/Glider clip gets its best cut chosen first: a steady stretch (≥2.5 s) is a Steady pick and is not stabilized. Only **gimbal** shots with no steady stretch are stabilized, and only on their **best cut** (the least-shaky ~5 s, `BEST_CUT_S`), never the whole clip — Premiere places that range in `STABILIZE – Warp` with Warp Stabilizer; Final Cut gets keyword `stabilize` + a Favorite `stabilize` on the range. Handheld shaky shots are **not stabilized** (new decision `handheld`) and stay in `00 Flagged/Heavy motion` with their best cut in the reason.
- Gimbal shots: camera/folder name (`GIMBAL_CAMERAS`: Glider, Gimbal, Ronin, Steadi, Crane, Weebill, Zhiyun, RS 2/3/4), or listed per job in `edit/assemble/gimbal.txt` / `assemble.js steady --gimbal "1-Creative/5/" C0022 …` (`*` = the whole Creative camera). A "Creative" folder alone no longer counts as a gimbal. `steady_report.md` gains a Gimbal column. Skills, house rules, session card, README, MAINTAINING and the pipeline pages updated.

## buwan 1.5.1 · buwan-premiere 1.2.1 — 2026-11-08  (/plugin marketplace update buwan-films, then update both plugins and restart)
Fixes found on a real wedding SDE (Marynhor & Jomar, Premiere 26.5):
- **Clean speech WAVs were −12 LUFS / 0 dBTP, not −17 / −6:** ffmpeg `alimiter` auto-levels its output to 0 dBFS by default; now `level=disabled`. Clean WAVs are named by the clip's relative path (cameras and cards reuse `C0001…`, so bare names overwrote each other). Re-render existing clean WAVs; in Premiere, `changeMediaPath(samePath, true)` after re-rendering (refreshMedia leaves stale or silent conformed audio).
- **Premiere volume levels:** `Volume > Level` is 1.0 = +15 dB, 0.1778 = 0 dB; `dB()` now accounts for the offset (music "−20 dB" was landing at ≈−5 dB, intro "−3 dB" at ≈+12 dB, camera gains clamped at +15).
- **Premiere build:** b-roll audio goes on its own muted "B-roll nat sound" track (it was overwriting the A1 speech); added audio tracks are stereo (`addTracks` type 1; type 2 is 5.1 and pushed music onto other tracks in pieces).
- **Build / slow-mo:** speech selects and `realtime_clips` (e.g. multicam angles) are never slowed — Premiere interprets slow-mo project-wide, so slowing a clip broke its speech and SYNC uses. New build options: `cut_targets`, `bursts` (editor-set burst windows), `part_broll`, `peak_broll`, `final_hold_clip`.
- **Cull:** frames forced to 8-bit (`format=yuv420p`) so thresholds hold on 10-bit Sony footage; blur falls back to the ffmpeg ≥ 9 `blur mean:` summary.
- **Sync:** silent clips (< −55 dBFS) aren't matched; every candidate is verified by envelope correlation (r ≥ 0.4); a per-camera clock error is learned from verified matches and used to place the rest — no fallback to untrusted camera clocks.

## buwan 1.5.0 · buwan-premiere 1.2.0 — 2026-11-08  (/plugin marketplace update buwan-films; Premiere editors reinstall buwan-premiere)
- **The basics are the only automatic goal for a new wedding project** (`/buwan:basics`, Premiere `/buwan-premiere:wedding-day`, bridge step `basics`): dedupe (working copy) · cull · categorize · dead air + A-Roll clean · label colors · shaky Creative/Glider footage. The editor makes the project and places the music by hand. No multicam sync, no story, no cut, no sequence to cut in unless asked. Two pipeline pages, one per app: Premiere Pro and Final Cut Pro (links in the README).
- **Working copy on the drive** (`assemble.js workcopy`, `/buwan:intake --work-copy`): the raw clips mirrored into `<raw>_WORK/RAW_COPY/` next to the raw folder on the same SSD (`PROJECT/`, `AUDIO_CLEAN/`, `EXPORTS/`, `logs/` beside it), free space checked first, every file verified by SHA-256 (`logs/copy_manifest.csv`), **byte-identical duplicates skipped** and logged (`logs/dedupe_report.md`) so a card copied twice or a `z/` backup never imports twice. `edit/SOURCES.md` points at the copy; originals and copy go on `~/.buwan/protected-paths.txt`, enforced by the source-protection hook alongside `sources/` and any `RAW_COPY/`. `scan --dedupe` / `assemble.js dedupe` for reference-in-place jobs.
- **Steady** (`assemble.js steady`, bridge `steady`): shaky clips on the Creative/Glider camera only — the longest steady stretch (≥2.5 s) becomes a **Steady pick** (Premiere subclip in `<category>/Steady picks`; Final Cut Favorite `steady` + keyword `steady pick`); no steady stretch → **Warp Stabilizer** (Premiere: placed in the `STABILIZE – Warp` sequence with the effect applied; Final Cut: keyword `stabilize`, tick Stabilization); too shaky → `00 Flagged/Heavy motion`. Shaky clips on other cameras are left alone.
- **Flagged, not rejected:** soft-focus, dark, blown and frozen b-roll (and heavy motion the steady step couldn't save) is parked in `00 Flagged/<reason>` in Premiere, category label kept, reason in Description. Speech is never flagged. `--no-flags` / `{flag_warnings:false}` turns it off.
- **`/buwan:multicam`** — sync by audio is now a skill the editor asks for (vows, interviews, ceremony); removed from the automatic run.
- `assemble.js handoff` writes `EDITOR_START_HERE.md` in the WORK folder. Cull reads ffmpeg metadata from stdout as well as stderr (motion/blur metrics were empty on some ffmpeg builds). FCPXML favorites can carry a name. House rules, `/buwan:sde`, premiere-apply, session card, README, MAINTAINING, Edit Pipeline pages updated.

## buwan 1.4.0 · buwan-premiere 1.1.0 — 2026-11-07  (Premiere editors: /plugin marketplace update buwan-films, then reinstall buwan-premiere)
- **Premiere Pro apply layer** (`buwan-premiere/jsx/buwan.jsx`, ES3, runs through the bridge's `execute_extendscript`): `status` · `import` (into the category bins) · `organize` (bins + house label colors, rejects → `00 Rejected (cull)` Brown) · `cull` · `deadair` (one subclip per speech range) · `aroll` (A-Roll clean sequence) · `sync` (stacked SYNC sequence per multicam group at the audio-sync offsets) · `build` (the plan as a 23.976 1080p sequence: speech V1/A1, b-roll V2, music A2/A3 at −3/−20 dB, chapter/peak/graphics markers, slow-mo via Interpret Footage) · `grade` (Lumetri Creative Look + studio LUT, 80%, camera clips only) · `enhance` (measured gain, DeNoise by SNR, Hard Limiter −6) · `all`.
- `assemble.js premiere <project> [--grade] [--plan] [--use-clean]` writes `edit/premiere/manifest.json` — the single input of the apply layer. `premiere-snippet.js` prints the exact bridge call.
- New skills `/buwan-premiere:premiere-apply` (step reference) and `/buwan-premiere:wedding-day` (the SDE run for Premiere: phases, timings, new clips from the shooters). Premiere playbook, house rules, session card updated. Bridge timeout raised to 120 s.

## buwan 1.3.0 — 2026-11-07  (run /buwan:setup-kit: installs LUTs into Final Cut's Custom LUT list and the Resolve grade script)
- **The basics, automated:** `assemble.js enhance` (per-speech-clip loudness / noise floor / SNR → native Final Cut enhancements written into the XML: loudness, noise reduction, voice EQ, voice isolation; `--render` writes cleaned −17 LUFS WAVs for Premiere/Resolve), `assemble.js deadair` (speech ranges → Favorites in organize, transcription on speech only), `assemble.js aroll` (the **A-Roll clean** project: every speech clip, silences removed, enhanced), `--grade warm|cool|bw` on organize/aroll/selects/build (Final Cut Custom LUT effect with `--fcp-lut`, experimental; Resolve `buwan_grade` script; Premiere via the bridge).
- **SDE shape from the measured reference** (`reference/sde-reference.html`): cold open on "before" (`cold_open_s`), title closes the film (`title_at: end`), one 25–30 s final hold under the last vow lines (`final_hold_s`), two peaks. `proof-gate --mode sde` measures it. House rules carry the nine SDE rules.
- `/buwan:plot` gains Plotline-style controls: speakers to include, story focus, content to exclude (MC, legal formalities, vendor mentions, thank-you speeches), film length, dialogue density.
- Edit Pipeline page updated; SDE reference page shipped in the plugin.

## buwan 1.2.0 · buwan-premiere 1.0.1 — 2026-11-06  (run /buwan:setup-kit: installs the Python engine)
- **Assemble engine** (`/buwan:assemble`): scan (ffprobe everything) · cull (false starts, black/blown, dark, soft-focus, heavy motion, dead audio — flags, never deletes) · music analysis of the two tracks (tempo, beats, bars, energy, peak/outro sections) · multicam sync by audio cross-correlation (cameras with a wrong clock still sync) · deterministic FCPXML builder validated against Apple's FCPXML 1.11 DTD (organize with bins/roles/rejects/multicam, Story-Lock selects, and the music-driven cut) · picture EDL for the proof gate · edit-map PNG.
- Music-driven timeline: track 1 = intro (b-roll on bars, title-plate marker on the first hit), track 2 = story (speech spine, breathing room so the kiss lands on the music peak, cut rate follows energy, burst montage on the peak, vows/first looks held clean, speaker on camera for the opening of each part, slow motion conformed, logo-reveal marker before the end).
- organize / plot / rough-cut / sde / final-cut skills now route through the engine instead of hand-written XML. Final Cut tcStart fixed to exactly 01:00:00:00 (86486400/24000s).
- setup-kit: creates `~/.buwan/venv` (numpy, scipy, librosa, soundfile, pillow) and fetches the FCPXML DTD; `scripts/assemble.js` launcher.
- Repo moved to the Buwan-Films organization (1.1.1).

## buwan 1.1.0 — 2026-11-04  (kit changes: run /buwan:setup-kit)
- A skill for every stage: organize, rough-cut, audio, grade, graphics, sfx, review, clipper, sde, setup-kit (plus intake, plot, proof-gate, export, check).
- Shared clip categories, bins and colors for Premiere (labels), Resolve (clip colors) and Final Cut (roles).
- Brand fonts (Cormorant Garamond, Cinzel, Italiana — SIL OFL) and logo files, installed by /buwan:setup-kit.
- Kit renderer: any Video Kit component rendered with real names/dates as ProRes 4444 + alpha, 23.976 — identical in every app. Reusable clips (logo, watermark, letterbox, moonrise/wipe mattes, light leak) rendered at setup.
- Starting studio looks Buwan_Warm/Cool/BW.cube and the grade check (black/white levels, brightness, saturation, hue) with calibration from reference stills.

## buwan 1.0.0 · buwan-premiere 1.0.0 — 2026-11-04
- First release: house rules from the Edit Pipeline and Video Component Kit, Premiere / Final Cut / Resolve playbooks, intake, plot (Story-Lock), proof gate, export and setup-check skills.
- Hooks: rule card at session start, read-only `sources/`, automatic proof gate whenever an EDL is written.
- Premiere bridge pinned to premiere-pro-mcp 1.11.5.

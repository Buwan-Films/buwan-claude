# Buwan Films — Claude Code plugins

One studio standard for every Buwan editor, in every editing app. Claude Code loads these rules automatically, so each editor's Claude organizes, cuts, grades and brands a film the same way — following the [Edit Pipeline](https://claude.ai/artifact/2dNyL6Us3Ga6KiAvBhtGtq) and the [Video Component Kit](https://claude.ai/artifact/1ZbTbjgoM68B4MZobbsPic) — whether the editor uses Premiere Pro, Final Cut Pro or DaVinci Resolve.

| Plugin | Who installs it | What it adds |
|---|---|---|
| `buwan` | Every editor | House rules, a skill per pipeline stage, shared clip colors and bins, studio LUTs + grade check, brand fonts and logo, kit graphics renderer, proof gate, source protection, app playbooks |
| `buwan-premiere` | Premiere editors only | The Premiere Pro bridge (premiere-pro-mcp 1.11.5) + the apply layer: everything the engine decided, done inside the open Premiere project (`/buwan-premiere:premiere-apply`, `/buwan-premiere:wedding-day`) |

## The studio flow — plan, shoot, edit, deliver
Every job runs the same four phases, for **wedding, prenup, corporate and commercial / reels** shoots (the project folder ends in the type: `_wedding`, `_prenup`, `_corporate`, `_commercial`): [**Studio flow**](https://claude.ai/artifact/XspJWQPLCpuhofjkyzse7d) (pick a shoot type and a role to see only your steps). Planning happens on the [**Storyboard**](https://claude.ai/artifact/LJpY3x7t19hgkKZuE1Ed9D) page: brief, music, beats, cards and the **shot list** the shooters tick on the day. Its bundle goes into the job at `edit/storyboard/`, and `/buwan:plot`, `/buwan:rough-cut`, `/buwan:graphics` and `/buwan:review` start from it.

- **BTS on every shoot** for Facebook, Instagram, TikTok and YouTube Shorts: clips go into the `5-BTS` camera folder and are copied as shot (no fixes); `/buwan:bts` plans, picks and drafts the posts, a person posts after the earliest post date.
- Who does what (owner, lead shooter, shooters, audio, BTS, data wrangler, editor): [docs/ROLES.md](docs/ROLES.md)
- The steps in order, per shoot type: [docs/STUDIO-WORKFLOW.md](docs/STUDIO-WORKFLOW.md)
- Every studio page (workflow, storyboard, pipelines, video kit, SDE reference): [docs/ARTIFACTS.md](docs/ARTIFACTS.md)

## What happens on a new project
The same for every shoot type: Claude Code makes **enhanced clips** from the raw footage and stops. Only the white balance policy follows the type (weddings and prenups keep natural warmth; corporate and commercial jobs are brand-true). The raw folder is only read; every run writes a new folder next to it, `<raw>_ENHANCED_<date-time>/`, with the same camera/card folders and clip names (HEVC 10-bit `.mov`). No copying, no dedupe, no file organizing, **no grade**.

| | How |
|---|---|
| **Exposure on every clip** | `assemble.js exposure`: a gentle per-clip fix toward the studio brightness band (±1.5 EV max, highlights protected, low-key shots left alone) |
| **White balance on every clip** | same pass: casts read from neutral surfaces, natural warmth kept, blue casts and green/magenta tint pulled back (≤0.5 stops); aerials and mixed light left alone |
| **Shaky — Creative/Glider only** | the best cut of each shaky clip, then a smooth glide (vid.stab). Other cameras untouched |

`assemble.js render` writes it all. Then, when the editor asks:

| Skill | What it makes |
|---|---|
| `/buwan:sync` — new cards + transcripts | only the new clips checked, fixed and rendered into the same `_ENHANCED_` folder, then every clip with speech transcribed on this computer (whisper large-v3-turbo, ~35× real time) → `edit/transcripts/` + `transcripts_report.md` (vows · mass · speech · talk, first words) |
| One-command Premiere import | `assemble.js premiere-import <project>` → bridge step `enhanced`: the `_ENHANCED_` folder into `ENHANCED <date-time>/<camera>` bins, drone Teal, speech clips Mango with their first words in Description (searchable). No sequences |
| `/buwan:multicam` — interviews, vows, speeches | the editor lists a moment's clips → the best audio picked, the angles synced to it by sound, cleaned to −17 LUFS / peaks −6, the dead air cut at the same points on every angle, each angle rendered with its exposure fixed → `<raw>_SPEECH_<date-time>/INTERVIEWS\|VOWS\|SPEECHES/<moment>/`, ready for a multicam |
| `/buwan:grade` — the look | a LUT built from the studio's own film (`assemble.js look --reference <film>`, before/after sheet) or the stock studio LUTs, applied in the editing app |

Also on request: `/buwan:plot` (story), the cut, Premiere bins and labels (`/buwan-premiere:premiere-apply`), graphics, export.

Pipeline pages, one per app — the editor opens theirs before starting: [**Premiere Pro**](https://claude.ai/artifact/HrCot8tdBvKcsVi26Kyz2A) · [**Final Cut Pro**](https://claude.ai/artifact/KDbKXcPbWxx1QmBHUADYmF) (copies in `plugins/buwan/reference/pipeline-*.html`).

## What every editor gets the same
| | How it's shared |
|---|---|
| **Originals** | `sources/`, `RAW_COPY/` and the original card folders are read-only — Claude can't delete, move or overwrite footage |
| **Grade** | Studio LUTs `Buwan_Warm / Cool / BW.cube` (same file in all three apps) + `/buwan:grade` measures every export against the studio targets |
| **Branding** | Brand fonts and logo installed by `/buwan:setup-kit`; every title, lower third and end card rendered from the kit as ProRes 4444 + alpha by the same renderer |
| **Sound** | Every speech clip measured; levelled, denoised and voice-isolated in the Final Cut XML itself, cleaned WAVs for Premiere/Resolve |
| **Cuts (on request)** | `/buwan:plot` Story-Lock, then the engine builds the timeline to the music — measured by the proof gate |

## Editor setup (once per computer)
Requirements: Claude Code, Node.js 20.19+, Python 3.10+ (macOS: `brew install python@3.12`; the Mac's own Python is 3.9), ffmpeg (Windows `winget install Gyan.FFmpeg`, macOS `brew install ffmpeg`), and read access to this repository. For transcription: whisper.cpp (`brew install whisper-cpp`; `/buwan:setup-kit` installs it and downloads the large-v3-turbo model and the voice detector into `~/.buwan/models`).

1. Start Claude Code in your Buwan workspace folder (it has `projects/`).
2. Install:
   ```
   /plugin marketplace add Buwan-Films/buwan-claude
   /plugin install buwan@buwan-films
   ```
   Choose your editing app and type your name when asked.
3. Premiere editors only: `/plugin install buwan-premiere@buwan-films`, then with Premiere closed: `npx -y premiere-pro-mcp@1.11.5 --install-cep`.
4. Restart Claude Code, run `/buwan:setup-kit` (fonts, logo, LUTs, renderer, kit clips — about 5 minutes), restart your editing app.
5. Run `/buwan:check`. Everything must pass before client work.

## Getting updates
```
/plugin marketplace update buwan-films
```
Restart Claude Code. If the CHANGELOG mentions kit changes, run `/buwan:setup-kit` again.

## The pipeline, one skill per stage
| Stage | Skill |
|---|---|
| 00 Plan — storyboard, shot list, music, client sign-off | [Storyboard page](https://claude.ai/artifact/LJpY3x7t19hgkKZuE1Ed9D) → bundle into `edit/storyboard/` |
| New wedding project — **the basics** | `/buwan:basics` (Premiere: `/buwan-premiere:wedding-day`) |
| Interviews / vows / speeches · on request | `/buwan:multicam` (angles synced on the best audio, dead air out → `<raw>_SPEECH_*/`) |
| Grade · on request | `/buwan:grade` (the look, in the app) |
| 02 Story-Lock · on request | `/buwan:plot` |
| 02 Rough cut · on request | `/buwan:rough-cut` → `assemble build` (music-driven timeline + edit map) |
| Proof gate | `/buwan:proof-gate` (also automatic on every EDL) |
| 03 Audio | `/buwan:audio` |
| 04 Grade | `/buwan:grade` |
| 05 Graphics + captions | `/buwan:graphics` |
| 06 SFX | `/buwan:sfx` |
| 07 Review | `/buwan:review` |
| New cards during the day | `/buwan:sync <project>` (only the new clips, checked, fixed and rendered into the same `_ENHANCED_` folder, then the speech clips transcribed) |
| Couple's names | `/buwan:title "Mary Nhor and Jomar"` (kit 07.09: The Wedding of · the names wide-tracked · Buwan Films, over the last wide shot) |
| Logo end card | `/buwan:end-card` (kit 06.08: two blades become one ring, the emblem lands, last shot of every film) |
| 08 Export | `/buwan:export`, then `/buwan:clipper` for reels |
| 09 Deliver — client link, revisions, music licence, backup, archive | `/buwan:deliver` |
| BTS for social, every shoot (alongside) | `/buwan:bts` |
| Same-day edit, the full flow | `/buwan:sde` |
| SDE guide: the storyboard as labels and markers on the timeline (Claude places no clips) | `/buwan:markers` |
| Engine reference | `/buwan:assemble` |

Example: `/buwan:intake 2026-11-15_Santos-Reyes wedding E:\Cards\Santos-Reyes`

### Premiere Pro, any shoot day
`/buwan-premiere:wedding-day 2026-11-15_Santos-Reyes_wedding --footage /Volumes/<SSD>/<raw folder>` — with the project already made and the music placed: the basics (the `_ENHANCED_` folder with every clip, exposure and white balance fixed, shaky glider shots smoothed, `5-BTS` copied as shot, no grade), then it stops. "Import the enhanced folder into Premiere" brings it in (`premiere-import` → bridge step `enhanced`). `/buwan:sync` for each new card. `/buwan:multicam` when you want the vows or an interview synced. Step by step with copyable prompts: the [Premiere Runbook](https://claude.ai/artifact/EB1wxv3VXbFY1b8oitFuik).

### The music-driven SDE in one line
**The SDE is cut by hand, to a guide.** `/buwan:markers <project> [track 2] [track 1]` turns the storyboard into a labeled, empty Final Cut Pro timeline: one label and marker per storyboard beat, grouped under the SDE sections, on the real peaks of your music (or timed by the storyboard alone until the music is downloaded). It writes `edit/sde-guide/SDE Guide.fcpxml`; import it, then cut, grade and finish yourself. Save the storyboard export (Buwan Storyboard page → Export → JSON) in the project folder first. Wedding and corporate shapes; `--app premiere` writes sequence markers for Premiere Pro.

**Buwan MCP server.** The `buwan` plugin starts a small server that gives Claude six studio tools: `sde_markers`, `get_storyboard`, `get_brand_kit`, `log_activity`, `project_status`, `studio_info`. The last two read and write the shared Edit Log in Notion, so any editor's Claude knows where the last one stopped. Setup: run `/buwan:setup-kit` once after updating (it installs the server's Python requirement), and paste the studio's Notion token into the plugin setting "Notion token" (ask the studio owner). Without the token the log stays in the project folder on your machine.

To have Claude build the whole cut instead: put the footage and a `music/` folder (`01_intro.wav`, `02_story.wav`) next to each other, then: `/buwan:sde <project>`. The engine culls, syncs the cameras, organizes, and — after you approve the Story-Lock — builds the timeline cut to your music, with the kiss on the music's peak. Import the FCPXML and refine.

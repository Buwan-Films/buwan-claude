# Maintaining the Buwan rules (studio owner)

The rules live in this repository. The claude.ai artifacts are the visual versions for people.

## Where each rule lives
| Change | Edit |
|---|---|
| Brand, beats, pacing targets, audio specs, deliverables, kit index | `plugins/buwan/skills/house-rules/SKILL.md` |
| Pacing numbers the gate measures | `plugins/buwan/scripts/proof-gate.js` (keep in sync with house-rules) |
| Stage steps | `plugins/buwan/skills/<stage>/SKILL.md` (intake, organize, plot, rough-cut, proof-gate, audio, grade, graphics, sfx, review, export, clipper, sde) |
| App steps | `plugins/buwan/skills/{premiere,final-cut,resolve}/SKILL.md` |
| What's protected | `plugins/buwan/scripts/protect-sources.js` (`sources/`, `RAW_COPY/`, and every path in `~/.buwan/protected-paths.txt`, which `assemble.js workcopy` fills) |
| Working copy, duplicates, hand-off note | `plugins/buwan/assemble/workcopy.py` (`workcopy`, `dedupe`, `handoff`); flagged-bin reasons in `assemble/premiere.py` (`FLAG_REASONS`) |
| The basics: enhanced clips | `plugins/buwan/assemble/render.py` (`VIDEO_BITRATE`, vid.stab settings, `_grade_chain` exposure), `assemble/exposure.py` (band, `MAX_EV`, `HIGHLIGHT_CAP`), `scripts/build-ffmpeg-vidstab.sh`; scope in `skills/basics/SKILL.md` and `buwan-premiere/skills/wedding-day/SKILL.md` |
| Interviews / vows / speeches | `plugins/buwan/assemble/speech.py` (`_score` best audio, `MIN_CONF` sync, `_clean` filter chain, `TARGET_LUFS`, `TARGET_TP`, `FADE`; dead air thresholds in `deadair.py`); skill `skills/multicam/SKILL.md` |
| The look from a studio film | `assemble/look.py` (`TONE_MIX`, `WHITE_OUT`, `SHOULDER_FROM`, `PROTECT_WHITES`, `MAX_SAT_UP`); skill `skills/grade/SKILL.md` |
| Copy by category, exposure fix | `plugins/buwan/assemble/bycategory.py` (folder layout, trims), `assemble/exposure.py` (`MARGIN`, `MAX_EV`, `LOW_KEY_HIGH`, `GAIN`; the band comes from `kit/grade/targets.json`); Premiere side in `buwan.jsx` (`stepRelink`, exposure in `stepGrade`) |
| Shaky creative footage (which cameras count, steady thresholds) | `plugins/buwan/assemble/steady.py` (`CREATIVE_CAMERAS`, `GIMBAL_CAMERAS`, `STEADY_MAX`, `WARP_MAX_MEAN`, `MIN_STEADY_S`, `BEST_CUT_S`; per job: `edit/assemble/gimbal.txt` or `steady --gimbal`); Premiere side in `buwan.jsx` (`stepSteady`) |
| The basics scope (what runs on a new project) | `plugins/buwan/skills/basics/SKILL.md`, `buwan-premiere/skills/wedding-day/SKILL.md`, bridge step `basics` in `buwan.jsx` |
| Studio flow (plan → shoot → edit → deliver, per shoot type and role) | the Studio flow artifact, then save its page as `plugins/buwan/reference/studio-flow.html`; the text version is `docs/STUDIO-WORKFLOW.md` |
| Index of the studio pages | `docs/ARTIFACTS.md` — add a page there when it becomes a studio standard; never list client, booking or login pages (this repository is public) |
| Roles | `docs/ROLES.md` (keep in step with the Studio flow's role filter) |
| Storyboard and shot list | the Storyboard artifact, then save its page as `plugins/buwan/reference/storyboard.html`. Its export (`storyboard.json`: beats, `kind`, `pace`, `cam`, `must`, `got`, `clips`, card `slots`) is read by `skills/plot`, `rough-cut`, `graphics`, `review` — change those when the fields change |
| Shoot types (wedding, prenup, corporate, commercial) | `house-rules/SKILL.md` (beats, pacing, deliverables); `scripts/proof-gate.js` (the `prenup` and `commercial` branches); engine: `assemble/common.py` `shoot_type` (folder suffix, aliases, `edit/assemble/shoot.json`), `assemble/whitebalance.py` `POLICY` (warmth kept per type), `assemble/transcribe.py` `HINTS_BY_SHOOT`, `assemble/speech.py` `TYPES` (moment folders) |
| Delivery, revisions, backup, archive | `skills/deliver/SKILL.md` |
| BTS for social (posting rules, specs, never-post list) | `skills/bts/SKILL.md`, house-rules → "BTS for social"; engine: `assemble/common.py` `BTS_CAMERAS` (which camera folders count as BTS: copied as shot, no fix, no transcript), `premiere_import.py` (bin label Rose) |
| Per-app pipeline pages | `plugins/buwan/reference/pipeline-premiere.html`, `pipeline-final-cut.html` — edit the artifact, save the page here |
| Rule card every session starts with | `plugins/buwan/scripts/session-start.js` |
| Clip categories, bins, colors | `house-rules/SKILL.md` → "Clip categories, bins and colors" (and `skills/organize`); allowed sub-bins in `assemble/premiere.py` (`SUB_BINS`) — keep both in sync |
| Studio looks | `plugins/buwan/kit/luts/*.cube` — replace with LUTs exported from your reference grade (Resolve: right-click node → Generate LUT → 33 Point Cube). `tools/make-luts.py` regenerates the starting looks |
| Grade targets | `plugins/buwan/kit/grade/targets.json` — recalibrate: `node plugins/buwan/scripts/grade-check.js calibrate <reference stills> --look warm --targets plugins/buwan/kit/grade/targets.json` |
| Fonts and logo | `plugins/buwan/kit/fonts`, `plugins/buwan/kit/logo` (fonts are SIL OFL — keep the OFL-*.txt files) |
| Kit graphics | Edit the Video Kit artifact, then save its page as `plugins/buwan/reference/video-kit.html` (and any images into `reference/assets/`). The renderer reads that file, so every editor's graphics update after `/buwan:setup-kit` |
| Assemble engine (cull thresholds, cut-rate targets, b-roll-by-beat table, music levels) | `plugins/buwan/assemble/` — `cull.py` (MIN_SEC, thresholds), `timeline.py` (BEAT_BROLL, targets, defaults in `build_plan`), `fcpxml.py` (writer). Run `assemble.js selftest <folder>` after any change; it must print SELFTEST PASS |
| SDE guide markers (section lengths, cut rates, marker names and notes, colours) | `plugins/buwan/assemble/markers.py` — `MID_SPLIT` (proportions between the peaks), `SECTIONS` (name, note, colour), the targets in `build_plan`. Keep it in step with house-rules → "The SDE shape". `assemble.js selftest` covers it |
| Buwan MCP server (the tools Claude sees) | `plugins/buwan/mcp/server.py`; started by `scripts/launch-buwan-mcp.js`; declared in `plugins/buwan/.claude-plugin/plugin.json` → `mcpServers`. The tool docstrings are what Claude reads: change them with care |
| Brand kit data for the server | `plugins/buwan/kit/brand.json` — change together with house-rules → Brand and the Video Kit page |
| Shared Edit Log (Notion) | `plugins/buwan/kit/studio.json` (database id, step and status names: must match the Notion database's options). The token is NOT in the repo: each editor pastes it into the plugin setting "Notion token". To rotate it: Notion → Settings → Connections → the Buwan integration → new secret, then tell the editors |
| Premiere bridge version | `plugins/buwan-premiere/scripts/launch-premiere-mcp.js` (and reinstall the panel at the same version on every Premiere machine) |

## Releasing a change
1. Edit the files.
2. Bump `version` in the changed plugin's `.claude-plugin/plugin.json` (1.0.0 → 1.0.1 for wording, 1.1.0 for new rules). **Without a version bump, editors stay on the old rules.**
3. Add a line to `CHANGELOG.md`.
4. Commit and push to `main`.
5. Tell editors: `/plugin marketplace update buwan-films`, then restart Claude Code.
6. Update the Edit Pipeline / Video Kit artifact so the picture matches, and copy the new page into `plugins/buwan/reference/`.

## Adding an editor
1. GitHub → this repo → Settings → Collaborators → add their GitHub account (Read access).
2. They follow the README "Editor setup".

## Removing an editor
Remove them as a collaborator. Their installed copy stops updating.

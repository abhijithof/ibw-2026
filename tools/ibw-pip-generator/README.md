# IBW 2026 PIP Card Generator

Speaker PIP cards (Small / Medium / Large) for the LED wall, built from the Figma SVGs in `assets/`.

**Start:** double-click `IBW PIP Generator.bat`, which opens http://localhost:5330.

**From another computer (the PC is the server):**
- `IBW PIP Generator (background).vbs` starts the server with no window and logs to `work/server.log`. Put a shortcut to it in the Startup folder (`shell:startup`) so it runs at login.
- Tailscale on the PC runs `tailscale serve --bg 5330`, so the dashboard is at `https://<pc-name>.<tailnet>.ts.net`. Only devices signed in to the same Tailscale account can open it.
- Since 2026-11-01 it is PUBLIC through Tailscale Funnel (`tailscale funnel --bg 5330`, no login), at https://jeriko.tail13e1d0.ts.net. To go back to tailnet-only: `tailscale funnel --https=443 off`, then `tailscale serve --bg 5330`. Because of this, `/web/` paths are checked to stay inside `generator/web/`.
- The link has a password (login page; cookie kept 30 days). Opened on the PC itself (localhost, no X-Forwarded-For) it never asks. The password is stored as a salted hash in `data/auth.json`; change it in Settings > Change password (logs every other device out), or `python -c "import sys; sys.path.insert(0,'generator'); import server; server.set_password('...')"`. "Open folder" (`/api/open`) works only on the PC.
- Opened remotely, the "Open folder" buttons download a zip instead (`/api/folder.zip`).

## Workflow
1. Add speakers with **+ New speaker**, drop photos on the list (one speaker per photo, named from the file), or **Import CSV** (columns: `name, designation, company, photo`; photo can be a path or a URL).
2. Each photo goes through its photo mode:
   - **ChatGPT enhance** (default): `codex exec` sends the photo to ChatGPT's image model using your ChatGPT sign-in (no API key). It returns a waist-up B/W studio portrait on flat grey. A likeness score (SFace face match against the original, above 0.36 = same person) flags identity drift. About 40 s per photo, one at a time.
   - **Use as-is**: for a photo you already edited in ChatGPT by hand. It's only cut out.
   - **Local only**: no ChatGPT. Real-ESRGAN x2 for small photos, then the cut-out.
   Every mode then runs a BiRefNet HR-matting cut-out with edge-colour refinement (`C:\Users\USER\bg_remover.py`), a neutral B/W grade, and a soft fade on any edge where the photo frame cut the body.
3. The photo is auto-placed so the face matches the template sample's size and position. Drag to move it, scroll to zoom. "Same framing for all sizes" links the three cards.
4. **Export** writes transparent PNGs to `out/<Name>/<Name> - PIP Large.png` and so on. 2x (the default) matches the BG art's resolution. A zip download link appears after each export.

## Sessions (IBW main stage: 4608x1536 walls)
1. Open the **Sessions** tab and **Import CSV** with a session column, one row per speaker: `session, name, designation, company[, photo]`. Rows that share a session are grouped in file order. One row per session also works, with names separated by `;`. A session row with no name becomes a title-only wall. Speakers are matched by name to existing ones (blank fields get filled in), or created.
2. The layout follows the speaker count: 1 = Keynote (PIP Large), 2 = Medium stacked, 3 = Small 2 + 1, 4 = Small 2x2, 5+ = more rows of two (odd last card centred), scaled to fit between the session box and just below the side screens. Long titles stay on one line shrunk a little (to `T.MIN_SHRINK`), else wrap to two lines and shrink as far as needed; never three (the user's rule, 2026-10-31, all brands).
3. Give every speaker a photo in the Speakers tab ("Add photo" jumps there). Reorder with ↑/↓ (left to right, top to bottom).
4. **Export** (or `python scripts/export_walls.py`, which also refreshes `~/Downloads/IBW2026_PIP_Sessions` and its `_Overview.jpg`) writes `out/Sessions/NN - <Session>.png` at 4608x1536 (same as the Figma frames), transparent, with a zip link.

The wall art is `assets/layouts/{keynote,two,three,four}.svg` (Figma exports "PIP-Fireside-1..4 Speaker.svg"; the earlier box-at-the-bottom set is in `assets/layouts/v1_box_bottom/`). The cards on the walls are scaled copies of the L/M/S cards; the scale comes from each diamond border, and the text size/position/divider is measured from the wall's own sample text (`layouts.measure_text`), so a re-export with different card text sizes just works. To update the boxes or screens, re-export the frame from Figma with the sample PIPs in place and overwrite the file. `generator/layouts.py` finds the cards from their diamond borders and strips the sample text. `scripts/selftest_layouts.py` diffs a rebuild against the original. The session text is Jost 580, fitted by `scripts/calibrate_session.py`.

## Events: IBW, IIF, FAF
A session's **event** picks its wall design. The header tabs **IBW · IIF · FAF · All** filter both the speaker and session lists, and a new session takes the open tab's event.
- **IBW** (no event, the main stage): the 4608x1536 walls above.
  - Since 2026-10-30 every IBW session also exports both walls, " - No screen" and " - With screen". The no-screen art is `assets/layouts/{keynote,two,three,four}_plain.svg`, from the user's "PIPI PLANE" folder; it's the same art minus the side screens.
  - The plain walls take their session-box and text limits from the screen version, so the two walls of a session set identical text.
  - `work/regress_ibw.py` checks that the with-screen walls are unchanged; `work/ibw_plain_check.py` checks that each pair matches outside the screens.
- **IIF** (Institutional Forum, Eon stage): 2304x960 walls from `assets/layouts/iif/{one,two,three,four}[_screen].svg`. These are the Figma exports "IIF PIP N Speaker(s)[ - With Screen].svg".
  - Every IIF session exports **both** walls: `NN - <title> - No screen.png` and `NN - <title> - With screen.png` (the black screen box on the right, for talks with slides). This applies to the dashboard export and Package for hand-off; the session page previews the pair. See `layouts.variants`.
  - Updated 2026-10-30: the logo now reads "India Blockchain Week 2026", and the 4-speaker screen wall no longer has the map background. The first set is in `work/iif_v1/`.
  - Updated 2026-10-31 evening from ~/Downloads/"PIP Updates" (`work/iif_v3_build.py`; the files before it are in `work/iif_v3/`):
    - The screen is now an open orange frame (no fill) at the top right, with Hashed Emergent to its left; the bottom lines sit 20 px lower. `one_screen.svg` is the user's file, and 2/3/4 got the same three changes. The frame rect got `rx="0"` because screens are found by `rx=`.
    - 5 speakers without the screen use `five.svg` (3 + 2, the user's "IIF PIP 4 Speakers.svg"). With the screen, 5 uses `five_screen.svg` (v4, below).
    - Long titles follow the user's long-title sample: the box keeps its bottom edge and grows up, at most `IIF_MAX_BOX` (1654 px) wide, with line pitch `IIF_LEAD`.
  - Updated 2026-10-31 night from ~/Downloads/"5 speaker and esutra.svg" (`work/iif_v4_build.py`; the files before it are in `work/iif_v4/`). This supersedes the E-Sutra removal below:
    - E-Sutra is back. On screen walls there is a logo row left of the frame (IBW, E-Sutra, Hashed Emergent), and the frame has round corners (rx 21.28).
    - Walls without the screen keep IBW and Hashed in the corners, with E-Sutra at the top centre (x 1048-1331, y 75-121, per the user's screenshot).
    - `five_screen.svg` is the user's file: 5 speakers beside the screen as 2 + 2 + 1.
    - Its sample title is set on 2 lines; `layouts.text_rows` measures the last line and moves the box top down to a one-line box.
    - IIF screen walls keep the box width, so long titles shrink instead.
  - Updated 2026-10-31 late from ~/Downloads/"WITHOUT LINE.svg" (`work/iif_v5_build.py`; the files before it are in `work/iif_v5/`). All 5 screen walls changed:
    - No background lines behind the logo row.
    - Larger logos: IBW 53-301, E-Sutra 374-727, Hashed 800-994.
    - Square screen frame (stroke 7, `rx="0"` added).
    - Bottom lines 20 px lower.
    - `one_screen.svg` renders identical to the user's file.
  - Updated 2026-11-01 (`work/iif_v6_build.py`; the files before it are in `work/iif_v6/`): the no-screen walls' top-row logos are now the screen walls' size.
  - Final 2026-11-01 (`work/iif_v7_build.py`; files before it in `work/iif_v7/`): `five.svg` is the user's `PIPIPIPIPI.svg` (smaller cards, 28 px title, wrapped sample title). Its logo row (IBW 84.8-316.8, E-Sutra 1009-1235, Hashed 2061-2224.5) is on `one`-`four` too. For a wrapped sample without a screen, `layouts.py` narrows the box to the one-line sample (`self.box`) but keeps the drawn box (`self.paint_box`) for paints/filters and as the widest box a title may take.
    - IBW: 53-301, top left.
    - E-Sutra: 1013-1366, centred where it was.
    - Hashed: 2054-2248, keeping its right edge.
  - Updated 2026-10-31 (the user's request): the E-Sutra logo is removed, and Hashed Emergent moved from the top centre into its top-right spot. `work/iif_logo_swap.py` made the edit by shifting the logo paths' x by 1050 px; the files before it are in `work/iif_v2/`. When nothing sits directly above the session box, its ceiling for wrapped titles is the logo row.
  - The IIF cards exist only on the walls. Each sample card's diamond group stays in place (`layouts.InplaceCard`), the speaker's photo replaces the sample photo (the same sample portrait as the IBW cards, so face placement carries over), and the text is set where the sample's outlines sit.
  - Text weights are fitted by `scripts/calibrate_iif.py` (name 570, designation 450, company 360). The title is Jost 580, fitted by `scripts/calibrate_iif_title.py`. `scripts/selftest_iif.py` compares sample-text rebuilds with the Figma files.
  - 6+ speakers reuse the 4-speaker grid, as on IBW.
- **FAF** (Future Asset Forum): red walls, 4608x1536, in `assets/layouts/faf/{keynote,two,three,four}[_screen].svg`.
  - Since 2026-10-31 these are the user's own designs for all 8 walls ("PIP-Fireside-N Speaker FAF[ WO Screen].svg" from ~/Downloads/PIPIP). They add a "Future Asset Forum" header above the session box. The earlier set, built by `scripts/build_faf_layouts.py` from the 1-speaker design, is in `work/faf_v1/`. Don't rerun that script; it would overwrite the user's files.
  - The 2-speaker FAF cards are smaller (0.873) and their sample text runs past the card, so FAF cards get `TEXT_MARGIN` of slack on the right when the text is picked up.
  - The cards are the IBW templates with the rainbow diamond turned FAF red (`layouts.faf_cards`). `work/faf_v2_selftest.py` renders the sample text against the user's files.
  - Like IIF, every FAF session exports both walls: " - No screen" and " - With screen". The no-screen wall uses its screen version's title limits.
- **Transparent side screens (2026-10-31):** the IBW and FAF screen walls take their screens from ~/Downloads/"IBW Update.svg" and "FAF UPDATE.svg": an outline only, with the background lines cut at the screen edge. `work/screen_swap.py` made the change; the files before it are in `work/screens_v1/`. The user re-sent both files later that night with square corners and an 8 px outline (IBW at full opacity). `work/screen_swap_v2.py` swapped in the new rect, with `rx="0"` added so the screen is still detected; the files before it are in `work/screens_v2/`.
- **Wrapped titles:** a tall session box moves up when it would come within `BOX_GAP` (24 px) of the first card, staying clear of the art above it (the FAF header). If there isn't room for both gaps, it's centred between the two. IBW never needs this; 11 IIF walls moved up 5–24 px.

**Agenda source (2026-10-31):** `scripts/agenda_v2.py` is the current agenda ("IBW 2026 _ Final Agenda.xlsx"), transcribed by hand into its `AGENDA` list. Run it with no arguments to see the differences from `data/`, or with `--apply` to write them. It reuses session ids when stage and title match. The older `scripts/import_agenda.py` is for the first agenda only.

**Agenda update (2026-11-01 evening):** `scripts/agenda_v5.py` applies Day 2 of "IBW 2026 _ Final Agenda (3).xlsx" (only the cells that changed since sheet (2)); the two last FAF sessions are dropped and Infinity D2 renumbered. It also repaired Sharanya Sahai's record (14f5ec6dfa), which had been overwritten with Kanishka Sarkar at 15:33: Kanishka now has her own record (bf069f952d). Backup: `work/backup_agenda_v5/`.
Then `scripts/agenda_v6.py` (the user: "everything based on the sheet") words every Day 2 speaker as in the sheet. Where the sheet words one person differently in different rows, that session has its own wording: session field `speaker_text` = {speaker id: {designation, company}}, applied by `server.session_speakers` (walls, package, review CSV) and shown as a "this session" chip on the session page, editable with its "Wording" link (type `reset` to drop it). Policing the Invisible's moderator is Kanhaiya Singh, as in the sheet. Backup: `work/backup_agenda_v6/`.
`scripts/agenda_v7.py` then merged "Inside the FIU" into India at the Edge (one session in the sheet: Tuhin A. Sinha, Ashima Batra, moderator Bhupendra Chaubey) and took the sheet's Closing / Registration titles. Backup: `work/backup_agenda_v7/`.
`scripts/agenda_v8.py` applies "IBW 2026 _ Final Agenda (4).xlsx" (only Infinity D2 changed): the sheet's times and order, new keynote "“THE VAULTS”: Bridging Technology and Commerce" (Mahek Kewlani, now Regional Director MENA, BIGOD) and the title-only FAF wall "Future Asset Forum Introduction" (EMCEE), Abhinav's keynote at 03:05; Growing Under the Rulebook's moderator is Rohit Aggarwal (5a7e38e490, CTO, Bharatliquid; his form photo link had expired) instead of Harsh Bajpai. Ashima Batra was taken off India at the Edge at the user's word. 56 sessions. Backup: `work/backup_agenda_v8/`.
- **Top-edge stubs removed (2026-11-01 night):** the short vertical lines touching the top edge (IIF x 131/2174, FAF x 200/262/4347/4407, IBW three/four with screen x 262/4347) are gone, at the user's request (`work/top_stubs_v1.py`; files before it in `work/top_stubs_v1/`). The bottom-edge stubs went later too: IIF in `work/iif_v8_build.py`, FAF (x 201/4408) in `work/faf_bottom_stubs_v1.py` (files before it in `work/faf_bottom_stubs_v1/`).
- **IIF centring and title gap (2026-11-02):** on every IIF wall the title box sits `IIF_TITLE_GAP` (76) under the logo row, as on the user's Building Trust wall, and the cards move with it (`Layout.card_slots`). Each row of cards, from its first diamond to the end of its widest text (`Template.text_right`), is centred on the wall's centre (no screen) or the title box's centre (screen); rows with the same card count move together so columns stay aligned (`Layout._centred`). Code before: `work/iif_centre_v1/`. A cut-out that ends above its diamond's bottom corner (chest-up crops: Ramesh Krishnamoorthy, Rishi Nathany) is grown about the face up to `PHOTO_FILL_ZOOM` (1.3) and then lowered until it fills the diamond (`InplaceCard.place`), so no IIF photo shows a cut-off edge.
- **IIF logo row v8 (2026-11-01 night, `work/iif_v8_build.py`; files before it in `work/iif_v8/`):** bottom-corner stubs removed on IIF; IBW, E-Sutra and Hashed share one bottom line and sit symmetrically about the content axis. With the screen: axis x 545 (the session box centre), IBW from x 84.8, Hashed ending at 1005.2, E-Sutra at 72% centred, bottoms at y 166.5. Without: axis 1152, IBW from 84.8, Hashed ending at 2219.2, E-Sutra centred, bottoms at y 141. Box ceilings are unchanged.
- **Long designations wrap (2026-11-01 night):** a designation wider than 1.3x the card's divider (`template.DESIG_WRAP`) goes onto two balanced lines instead of running past it; if two lines would still need shrinking below `MIN_SHRINK`, it takes three. A `|` still forces the break.

Sessions whose event is listed under Settings > "Events on hold" show as on hold and are left out of the package. By default nothing is on hold.

## Dashboard shortcuts
- **Search** (Ctrl+F) filters the list. It matches speaker name, company and session; for sessions it matches title, stage, event and the speakers on them. Enter opens the first hit and Esc clears the search. The dropdown next to it filters further: no photo, errors, on hold, per day/stage and so on.
- **Ticking**:
  - Ctrl+A (outside a text box) or "Tick all" ticks everything currently listed.
  - Shift-click ticks a range.
  - Esc unticks everything.
- **Bulk actions** for ticked items: set the event (which puts sessions on hold or takes them off it), export, or regenerate photos.
- **Session fields**: event, stage, group (the package folder), number and time are all editable on the session page. "Copy text" copies the title and the speaker lines.
- **New photo**: paste an image link, Ctrl+V an image, or drop a file. Older photos (earlier picks, the speaker's form upload) are listed under the photo and can be swapped back with one click. Replaced originals are kept as `photos/<id>/prev-*`.
- **Live sync**: the page checks every 1.5 s for changes to `data/*.json`, `photos/` and `cutouts/` and refreshes, so edits made by scripts show up without a reload. Scripts must write through `server.py` (`update`, `store_photo`, `with LOCK:`). LOCK is a cross-process file lock, so scripts can run while the dashboard is open.
- **Package for hand-off** (Sessions tab) runs `scripts/export_walls.py` in the background. The log goes to `work/package.log`.
  - The package is sorted as `Day 1/Infinity Stage/`, `Day 1/Eon Stage (Institutional Forum)/`, `Day 2/...`; the folders come from each session's Stage field ("<Stage>, Day N"). Sessions with no speakers (breaks, registration, TBA keynotes) go in `No speakers (title only)/Day N/<Stage>/` instead.
  - File names keep readable punctuation: "A: B" becomes "A - B", and "w/" becomes "with".

## Files
- `generator/template.py`: SVG builder. The diamond (BG, mask, inner shadows, border) is kept verbatim from Figma. Text is Jost, with weights, sizes, baselines and letter-spacing fitted to the template's outlined text (`assets/layout_fit.json`, `scripts/calibrate*.py`, `scripts/iou_check.py`).
- `generator/photo.py`: enhance → likeness → cut-out → grade → face box. The ChatGPT prompt is `PROMPT`.
- `generator/render.py`: Playwright/Chromium export, with the photo Lanczos-resampled to its exact output pixels.
- `scripts/selftest.py`: re-renders the template's own sample photo through the builder (the diamond diff should be about 0).

## Codex notes
- The model is set in Settings (`gpt-5.6-luna` ~40 s, `gpt-5.6-terra` ~90 s). The `gpt-6-luna` in `~/.codex/config.toml` is rejected for ChatGPT accounts, so the app always passes `-m`.
- Generated images land in `~/.codex/generated_images/<session>/`. The app picks up the newest one, so jobs run one at a time.
- If ChatGPT enhance errors, check `work/<id>/codex/codex.log`, then run `codex login` again.

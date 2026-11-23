# IBW 2026 stage video generator

Two videos for each IBW 2026 stage, the Screensaver (animated) and the Background loop, from one dashboard:

| Stage | Screen | Screensaver (animated) | Background loop (just the background) |
|---|---|---|---|
| **IBW Video** (Main Day) | 4608×1536 | the sponsor reel (`…_SS1`) | the 2025 reel's colour bands, 15 s |
| **Institutional Forum** | 2304×960 | the sponsor reel | faint dotted map, light passing over it, city ripples, 20 s |
| **Future Asset Forum** | 4608×1536 (Main Stage) | logo + title + credits, 11.7 s | red bands along the top and bottom, faint twinkling stars, 20 s |

## IBW Video: sponsor reel

Rebuilds the IBW 2025 "Main Day SS1" sponsor reel as the 2026 version at **4608×1536, 25 fps**.
Everything is taken from the 2025 video itself: the intro, logo animation, lockups, pills, lines,
background bands and ending. So it matches the original frame for frame, apart from:

- **2025 → 2026** in both lockups. The new "6" is set in Jost Italic, the typeface the original uses,
  and follows the text's tracked position, fade and tint on every frame.
- **Sponsor logos**: the 2025 logos are removed. Yours go in the same rows, with the same per-logo
  fade-in stagger, slow zoom-out, exit drift and ending (all measured from the 2025 video).
- **Ending**: the 2025 reel just stops while the last logos and the pill are still fading. Ours eases
  the logos, pill and line out over ~1.2 s, then fades the whole frame to black over the last second
  (`END_FG` / `END_BG` in engine.py), so it ends clean on a big screen.
- **Bronze tier** (optional). Once the Bronze tier has a logo, Silver leaves the way Gold does in
  2025 and the pill morphs from Silver to Bronze. The Bronze logos then fade in on the Silver stagger,
  followed by the original ending. With Bronze the reel is 29.56 s (739 frames); without it, 25.24 s (631 frames).

## Use

1. Double-click **IBW Reel Generator** on the Desktop (or `IBW Reel Generator.bat`). The dashboard opens at http://localhost:5320.
2. Drop logos into **Title / Platinum / Gold / Silver / Bronze**. PNG, SVG, JPG and WebP all work.
   - Drag the ⋮⋮ handle to reorder logos or move them to another tier.
   - **White** turns a logo into a white silhouette, like the 2025 logos. **Original** keeps its colours.
   - The size slider adjusts a single logo. **Clear** empties a tier, for example to remove the placeholders.
3. Check stills with the buttons under the preview or the frame slider, or use **Quick preview video**.
4. Tick the formats you want, then click **Render video**. Every ticked format is encoded in one pass
   (about 1.5 min for all four) into `out\<date_time>\`. **Show in folder** opens it.

| Format | Use |
|---|---|
| **HAP Q** .mov | Best for the video wall: cleanest gradients. Resolume, Millumin, Watchout, etc. |
| **HAP** .mov | The format the 2025 file came in. Use it if the media server doesn't take HAP Q. |
| ProRes 422 HQ .mov | Master / archive copy, 10-bit 4:2:2. |
| H.264 .mp4 | Sharing and preview (CRF 8). At 4608 px wide it won't play in the Windows built-in player (limit 4096 px); use VLC. |

Encode quality, measured on 2026-10-29 by decoding each file and comparing it with the rendered frames:
- **ProRes 422 HQ** is effectively lossless (about 52 dB). In smooth areas it is within 1 level.
- **H.264** (CRF 8) is about 50 dB.
- **HAP Q** is about 45 dB. In the dark flat areas it averages under 1 level out of 255, with at most 3–5.
  At 8× contrast you can just make out faint large colour patches; that comes from the HAP Q codec itself.
- **HAP** is about 43 dB, and slightly blockier in dark gradients.

So the order for the wall is ProRes (if the media server plays it smoothly at this size) or HAP Q, with HAP
as the fallback. ProRes and H.264 are converted with the BT.709 matrix and tagged BT.709
(primaries / transfer / matrix, `YUV_709` in engine.py). ffmpeg 8 only writes those tags from the frames
themselves, so the plain `-color_*` options were not enough. The Institutional Forum screensaver
dissolves to its plain green (not black) at both ends, so the first and last frames are identical
and the loop meets itself on green.

Capacity per tier: Title 10, Platinum 10, Gold 15, Silver 20, Bronze 20, up to 5 per row. Every tier
works the same way: the logos sit in centred rows under the tier's label, shared evenly across rows
(7 -> 4 + 3, 11 -> 4 + 4 + 3), and the label + logos group is centred on screen. When rows are added
the label moves up to keep the group centred. The label is part of the 2025 plate, so it is lifted
out and pasted back shifted (`move_label` in engine.py). Moves between tiers follow the original
label slides, or ease in place while one tier's logos hand over to the next.

A logo can have a hand-made white version, `logos/files/<id>_white.png`, linked as `file_white` in
`manifest.json`, the same size as its colour master. White mode uses it instead of a flat silhouette.
The 2026 Mudrex, Pi42, Limocoin and Cosmic logos have one, because as plain silhouettes their icons
turn into solid shapes.

## Edit layout (Institutional Forum and Future Asset Forum screensavers)

On the Institutional Forum and Future Asset Forum **Screensaver**, the **Edit layout** button (right of the
mode switch) puts boxes over the preview for the title, date line, headings, logos and credits:

- **Drag** a box to move it, **scroll** over it to resize it, and use the **arrow keys** to nudge the selected
  one (Shift: 10 px). The fields under the preview show the same move in output px and the size in %;
  clicking an element's name jumps to a frame where it is on screen. **Reset** / **Reset all** put elements
  back where the design has them.
- **Text** fields change the words, set again in the stage's own type when you click **Apply text** (a few
  seconds; not while a render runs). `*word*` sets a word in the italic accent; the IIF date line is split
  into parts with `•` or `|`. **Default** goes back to the design's words.
- Edits are stored in `logos_forum/layout.json` and `logos_faf/layout.json` and go into every render.
  With no edits (or after Reset all and Default) the videos are exactly as designed. The IBW Video's
  layout comes from the 2025 plate, so it has no edit mode; its logos are arranged in the tier columns.

## Institutional Forum reel

The switch at the top left of the dashboard (**IBW Video | Institutional Forum**) changes reels.
Each reel has its own logos, preview and outputs.

The forum stage's screen is **2304×960** (2.4 : 1). Its frames are laid out in a 3686×1536 design
space (the IBW wall's height, so type and card sizes carry over) and rendered at 0.625.

The forum reel uses the look of indiablockchainweek.com/institutional-forum: deep green #03110c,
cream #f4f1e8 and gold #c8a86b, with Georgia headlines and tracked Archivo caps. It has no plate:
`generator/forum.py` draws every frame.

1. The site's dotted world map, redrawn as crisp dots, with gold arcs drawing into Mumbai.
2. The lockup: the India Blockchain Week 2026 stacked logo (`assets/forum/src/ibw-full.svg`),
   "IBW *Institutional* Forum 2026", then "1–2 November 2026 · Fairmont Mumbai".
3. One partners page: the heading "*Partners*" in the title's serif, then every logo on cards like the site's,
   centred and fading in with a stagger and a slow zoom. There are no tier names. The logos run in
   dashboard order, column by column and top to bottom within a column (now all four in Gold:
   Blockmaze, CoinSwitch, Mudrex, Liminal), with four per row and up to 12 in all.
4. The ending: the title, then the credits in two columns (centred as a pair, `CREDIT_GAP` apart): "Hosted by" Hashed Emergent and
   "Strategic partner" E-Sutra (`assets/forum/esutra.png`, the white lockup, tinted cream like Hashed).

Logos are in `logos_forum/`. Renders go to `out\Institutional Forum\<date_time>\`.

**Pattern Off / On** (next to the preview tabs, on both reels) adds the forum site's geometric cube pattern
(`assets/forum/src/bg-pattern.svg`) very faintly to the background. The setting is saved in
`logos_forum/manifest.json`. Renders made with it on are named `…_Pattern`, so both versions can
sit side by side. In the IBW reel it only shows in the plate's dark background (pills, lines, text
and colour bands stay clean); strength `PATTERN_OP` in `engine.py` (0.084, raised 20% on 10-29). In the forum reel: `PATTERN_OP` in `forum.py`. The fine line work makes the HAP files
about 25% larger, around 1.9 GB of HAP Q for 20 s.

To change the forum text, edit `TEXT` in `prep/forum_assets.py` and run it again. It renders the
text with Chromium using the site's own fonts, so kerning and italics match the website. The
positions are in `forum.py` (`INTRO_Y`, `OUTRO_Y`). Every page is top-aligned: its content starts `TOP`
(160 px) from the top, because the audience's heads cover the lower part of the stage screen. The
background is lifted for the stage screen (`BG_LIFT`: x1.25 in the middle, x1.30 at the borders), map
included; text and logos are not.

    python -I prep/forum_assets.py   # assets/forum: text sprites, logos, map land mask (needs playwright)

## The videos per stage: Screensaver, Background loop and Logo loop

Every stage has three videos, picked in the dashboard's second row:

- **Screensaver**: the animated video. On IBW and the Institutional Forum it is the sponsor reel (the
  2025 file was `…_SS1`, screensaver 1). On the Future Asset Forum it is the animated title and credits.
- **Background loop**: just the background, with nothing on it. It loops seamlessly: every motion
  repeats a whole number of times per loop, so the media server can loop the file with no jump. The
  **Seam** button shows the last frame, which flows straight into the first.
- **Logo loop** (user 10-31): 20 s of just the stage's logo, looping cleanly:
  - **IBW**: the reel's own opening (light streaks, the India Blockchain Week logo, the IBW 2026
    Conference logo building and leaving), with each logo held longer. It starts and ends on black.
    The holds are spliced into the plate (`LL_SPLICES` in engine.py): the logo, taken from a plate frame
    where it stands still, is lightened over the background loop's bands, which crossfade from and back
    to the plate's over 20 frames.
  - **Institutional Forum**: the IBW logo and "IBW *Institutional* Forum 2026" over the map, with gold
    lines coming in from the cities to Mumbai on and on (each city twice per loop, staggered; fainter
    behind the lockup so the text reads). The lockup rises in at the start and fades out at the end.
    It uses the Screensaver's edit-mode moves for the IBW logo and title.
  - **Future Asset Forum**: the Screensaver's first page held: the Conference logo builds, shrinks into
    place over the title, holds and leaves, over the 20 s band loop (`LOGO_OUT` in faf.py).

- **Countdown** (IBW only, user 10-31): 10 to 0, one number a second, over the background bands (and the
  pattern when it is on). The numbers are set in the plate's own Jost, Black Italic in white with a faint
  glow (user 10-31), half the screen height; each pops in and slips out just before the next. 0 holds, then the frame fades to black: 12 s, played once (`CD_*` in engine.py).

Renders are named `…_SS1` (IBW) / `…_Screensaver`, `…_Background`, `…_Logo_Loop` and `…_Countdown`, plus `_Pattern` with the pattern on.

- **IBW**: the 2025 reel's colour bands, label removed (`LoopScene` in engine.py). They come from
  bronze-plate frames 280–694; the start and end that match best are crossfaded over 40 frames.
- **Institutional Forum** (`LoopScene` in forum.py; brightened by `BG_LIFT` like the reel): kept calm, because PIPs and speaker videos play
  over it. The forum's green is darker towards the edges (`EDGE`), with the dotted map faint (`MAP_OP`)
  and no arcs. Soft bands of light slowly sweep across the map (`WAVES`), lifting the dots as they
  pass. The cities glow, each sending out a slow ripple every 5 s at its own moment (`RIPPLE_P`).
- **Future Asset Forum** (`generator/faf.py`): **Red bands** (the default, user 10-30) is the IBW
  background's look in the forum's red. Light runs along the top and bottom edges and flows clockwise
  around the screen (`BAND_WAVES`: waves around that circuit, each turning a whole number of times per
  loop, so it is seamless). It fades into the void black middle (`BAND_L`, `BAND_GAIN`), where small
  faint stars twinkle. Turn **Red bands** off on the dashboard for the earlier look, which follows
  indiablockchainweek.com/future-asset-forum:
  the site's void black (#050304), a crimson bloom (#e32940 / #9e1024) and slowly circling red nebula,
  plus a few slow embers and stars. The site's molten planet is huge here, rising from the bottom
  edge like a horizon: dark (`PLANET_GAIN`), with a thin white-hot eclipse rim along its top, turning
  slowly. It is all drawn at 4608×1536, so it is sharp on the wall. **Planet Off / On** (shown when Red bands
  is off) removes the planet.
  The screensaver is animated (11.7 s, seamless; quick: each page holds 2 s once it is in, `HOLD`,
  just long enough to read). It opens with the IBW 2026 Conference logo
  (`assets/faf/src/ibw-conference.svg`) building in big in the middle, the way it does in the IBW Main
  Day screensaver (plate frames 129–147): the lotus snaps together piece by piece while it turns
  upright, "IBW 2026" slides in from the right, and the white tag grows out uncovering CONFERENCE
  (`IntroLogo` in faf.py, layers from `prep/faf_intro.py`). It holds, then shrinks up into its place
  as "Future *Asset* Forum" rises in under it word by word (Source Serif Pro Bold, *Asset* in Bold Italic crimson;
  `assets/faf/fonts`); nothing else is on the page.
  That holds, leaves, and hands over to the credits: Hosted by Hashed Emergent × Strategic partner Ryllo (logos in
  `assets/faf/src`; Hashed Emergent is the user's HEML.svg), which hold and leave before the loop point. Timing: `PAGE1` / `PAGE2` in faf.py.
  All of it is drawn at `TYPE_SCALE` (0.8) about the screen centre.
  To change the wording or size, edit `prep/faf_assets.py` and run it again. Renders go to
  `out\Future Asset Forum\`.

## Shareable reference set

    python generator/share_all.py

This renders every stage, mode and variation as a small H.264 MP4, 1920 px wide, to `out\Shareable\<stage>\`.
It covers each stage's screensaver and background loop, with the pattern off and on (Future Asset Forum: the red bands look). The files are for review and sending around. For the wall, render HAP Q / HAP
at full size from the dashboard.

## How it was built (prep/, run once)

The 2025 masters are `IBW_2025_Main_Day_SS1.mov` (HAP, the final edit with 18 Silver logos) and
`R_IBW_2025_Main_Day_SS1.mp4` (H.264).

    python -I prep/analyze.py      <hap.mov>                   # timing, motion, masks, year tracking
    python -I prep/build_plate.py  <hap.mov> --mp4 <h264.mp4>  # assets/plate.mkv (lossless)
    python -I prep/build_bronze.py                             # assets/plate_bronze.mkv (lossless)
    python -I prep/track_label.py                              # label position per frame (both plates)
    python -I prep/make_placeholders.py                        # numbered placeholder logos
    python -I prep/faf_assets.py                               # Future Asset Forum fonts + screensaver type
    python -I prep/faf_intro.py                                # FAF screensaver: Conference logo layers

The plate takes HAP wherever there is detail (sharp text and edges) and the H.264 file in smooth
gradients, where HAP's compression blocks show. It is upscaled 8/7 (1344 → 1536 px tall, sides
trimmed) and stored losslessly, so the only compression is the final export. A six-frame flash
left in the plates from 2025 (frames 481–486, just under the label during Silver) is painted out
at render time (`BLEMISH` in engine.py).

Files: `generator/` (dashboard server, compositor, UI); `logos/` (uploads plus `manifest.json`;
deleted logos go to `logos/deleted/`); `assets/analysis/` (measurements).

Needs Python 3.11 with numpy, opencv-python and Pillow, plus ffmpeg (full build, with HAP) on PATH.

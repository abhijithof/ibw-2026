# IBW 2026 — design & video build kit

Everything built for India Blockchain Week 2026 (Main Day, Institutional Forum / IIF, Future Asset Forum / FAF): print artwork generators, social posts, stage videos, decks and tools.

This is a **snapshot of code + design sources**. Renders, `work/` intermediates, speaker photos/cutouts, `node_modules` and venvs are left out (too big for GitHub) and live in the original project folders under `C:\Users\USER\<project>`. Re-sync with `.\sync.ps1`.

## video/
| Project | What it is |
|---|---|
| `ibw-reel-generator` | Stage videos: reels, background loops, screensavers, Edit layout mode (IIF + FAF). Dashboard on port 5320. |
| `ibw-spiderverse` | AR comic-style promo from a night-walk clip. Edit `ELEMENTS` in `scripts/render.py`. |
| `ibw-kol-compilation` | 27s 3:4 techno KOL reel in Remotion. Bites/captions in `scripts/edl.py`. |
| `ibw-session-videos` | YouTube session cuts (intro + PIP + footage + outro). `day1.json` + `batch.py`. |
| `ibw-interview-sekar` | SB Sekar / Mahalakshmi / Adithya interview edits. `render2.py` + `configs/*.json`. |
| `riverside-edit` | Offstage podcast: Riverside 2-track auto speaker-switch pipeline. Copy `ep6/scripts` for new episodes. |

## print/
| Project | What it is |
|---|---|
| `ibw-entry-branding` | 14x8 sponsor/partner wall. `jsx/build.jsx` (Illustrator). |
| `ibw-pillars` | Ballroom entry pillars v2. |
| `ibw-photo-op` | 12x8 photo-op, v3 Gateway of India arch. |
| `binance-arch` | 15x13 Binance Stage arch, faces A–G. `jsx/build.jsx`. |
| `japap-kiosk` | 35x33 in table vinyl for JAPAP. `jsx/build.jsx`. |
| `ibw-card-display` | 3 vinyl podium panels via Illustrator COM. |
| `ibw-badge` | Badge design. |
| `print-audit` | Printer-feedback fixes: curve fonts, embed BGs, upscale low-res. |

## social/
| Project | What it is |
|---|---|
| `ibw-speaker-posts` | Portrait + square speaker cards from Figma SVGs: photo search → BiRefNet cut-out → `build.py`. |
| `ibw-creator-winners` | Creator Program winners podium post. |
| `ibw-podcast-hosts` | Podcast-station hosts X post. |
| `ibw-sponsors-post` | Plat/gold/silver/bronze sponsor X post. `prep.py` + `build.py`. |

## decks/
| Project | What it is |
|---|---|
| `ibw-opening-deck` | Welcome to IBW2026 opening deck. `build.py`. |
| `ibw-deck-style` | Deck style reference. |
| `partners-svg` | Partner logos recomposed as vector SVG. `build/build.py`. |

## tools/
| Project | What it is |
|---|---|
| `ibw-pip-generator` | PIP cards + session walls (IBW / IIF / FAF tabs). Dashboard on port 5330. |
| `ibw-figma-sorter` | Local Figma plugin for bulk edits (Starter-plan limits). |
| `ibw-platform-prototype` | Platform prototype (Vite). `npm install` first. |
| `ibw-floor-maps` | Interactive floor maps + PNG/SVG export. Edit `src/data.js`. |

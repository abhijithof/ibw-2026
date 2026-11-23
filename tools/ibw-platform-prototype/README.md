# IBW Team Platform: clickable prototype

A clickable demo of the IBW Team Platform (see `PRD.md` and `BRIEF.md`). Everything runs in the browser on mock data. There is no backend and no real login, and nothing is ever sent, posted or emailed.

## Run it

```bash
npm install
npm run dev
```

Open **http://localhost:5340**. The port is fixed (`strictPort`), so if 5340 is busy Vite stops instead of moving to another port.

Other commands:

- `npm run build` runs the type-check and the production build.
- `npm run preview` serves the build on port 5340.

## What's in it

- **Role switcher** (top bar). Pick Speaker, Sponsor, Sponsorship team, Programming, Design & marketing, Operations or Leadership. Each role sees only its own screens and actions. For Speaker and Sponsor, a second picker sets *who* you are signed in as.
- **Demo guide** (top bar). A small panel that walks through the 4 demo flows one step at a time. Each step has a **Go** button that switches role and opens the right screen, and ticks itself off when the step is done. The list icon shows all steps at once.
- **Reset demo data** (top bar). Returns everything to the starting point. State is saved in `localStorage`, so a page refresh keeps your progress.
- Mock data lives in `src/mock/*.ts`. All people and companies are fictional. The only real names are the events IBW, IIF and FAF.
- Each event has its own brand style:
  - **IBW:** Fraunces serif, saffron, framed colour photo.
  - **IIF:** Oswald caps, navy and teal, duotone photo.
  - **FAF:** Space Grotesk and mono, lime on black, round photo.

  The same speaker record renders in all three styles (see Shared data → Events & brand styles).
- Assets are rendered in HTML/CSS at native size: posts 1080×1350 and 1080×1080, PIP cards 1920×1080, and session and sponsor walls 4608×1536 (3:1 LED). Operations' **Download PNG** exports a real PNG at full resolution.
- Each asset version stores a snapshot of the data it was rendered from. A version shows "Before" exactly as it was approved, and later data changes never overwrite an approved version.

## 6-step demo script (about 10 minutes)

Start with **Reset demo data**, then open the **Demo guide**.

1. **Set the scene: Leadership → Dashboard.** Show the per-event counts (ready, waiting for review, changed since approval). Point out that Tomas Lindqvist changed his title after approval, so his assets are already flagged. Nothing was updated by hand.
2. **A speaker fills in their details (Flow 1): Speaker → Leela Ferreira → Speaker portal.** Click the **Too small** and **Black & white** sample photos to show the checks, then **Good photo**. Switch the preview between Post 4:5, Post 1:1 and Stage card. Tick "spelled correctly" and **Submit**. Her card and both posts go into the review queue.
3. **Named approval: Design & marketing → Review queue.** Leela's three assets are waiting for Ananya Rao. Approve them. Then open **Auto-poster**: her posts were scheduled automatically (mock only).
4. **The hero: a late agenda change (Flow 2).** As **Programming** go to Shared data → Sessions. Next to Arjun Khanna on "Tokenised funds", click **Move** and pick "Market structure and liquidity". A notice says 2 session walls are affected, so click **Regenerate now**. Switch to **Design & marketing → Review queue**. Each wall shows before/after and "Speaker removed: Arjun Khanna". Approve both.
5. **Operations gets the file.** Switch to **Operations**. Assets opens on "Ready for download", with both walls marked **New version**. Click **Download PNG** to get a 4608×1536 file. Optional: as Programming, open Shared data → **Change history** to show who moved Arjun and when, with **Undo**.
6. **Sponsors and after the event (Flows 3 and 4).**
   - As **Sponsorship team**, create a new sponsor (e.g. "Quillstone Digital", Gold, IBW). Click **Open as this sponsor** and upload the light and dark SVG samples. The 600px PNG is rejected with a reason. The Gold deliverables update, and the IBW sponsor wall is flagged for regeneration and review.
   - As **Design & marketing → Share kits**, click **Cut clips** on "Market structure and liquidity", then **Send links**.
   - As **Speaker → Priya Natarajan → My share kit**, click **Open private page**. This is the page a speaker gets by email.

## Simplified or mocked in this prototype

- **No real auth.** The role switcher stands in for team logins.
- **Mock publishing and media.** Posting, emails, video cutting and MP4 downloads are simulated. Sponsor reels and print files are listed as deliverables but not rendered.
- **Placeholder photos.** Speaker photos are generated placeholder portraits. Photo checks (size, black and white, illustration, sharpness) really run in the browser on whatever image you upload. "Same person?" is a manual review step.
- **Two clocks.** The calendar uses a fixed demo date (22 Nov 2027). Change history uses your computer's real clock.

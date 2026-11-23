# IBW Team Platform: clickable prototype (mock data)

## What this is
A clickable prototype of the "IBW Team Platform" from the PRD (full PRD text is in `PRD.md` next to this file).
It exists so the owner (a designer/marketer at an events company) can SHOW the team how the platform would work in a review meeting.
It is a demo, not production: no real backend, no real auth, no real posting.

## Must-haves
- Runs locally with one command, on **http://localhost:5340** (ports 5190, 5320, 5330 are taken).
- Stack: Vite + React + TypeScript. Plain CSS or Tailwind; your call. No backend. Mock data in `src/mock/*.ts`.
  State lives in memory, persisted to localStorage, with a "Reset demo data" button.
- **All mock people and companies are fictional** (made-up names, made-up company names, generated avatar placeholders or initials). Do not use real people, real logos, or real brand names except the event names below.
- Events: IBW (main conference, Mumbai), IIF (Institutional Forum), FAF (Future Asset Forum). Each has its own brand style (accent colour + type treatment) so the same speaker renders differently per event.
- Role switcher in the top bar (no real login): Speaker, Sponsor, Sponsorship team, Programming, Design & marketing, Operations, Leadership. Each role sees only what the PRD's roles section allows.

## Screens (map to PRD section 6)
1. **Dashboard (Leadership view):** counts of what is ready / waiting for review / changed since last approval, per event.
2. **Shared data:** tables for events, speakers, sessions, sponsors, partners. Change history with who/when and an Undo button.
3. **Speaker portal:** one form per event; photo upload with mock checks (too small, black and white, illustration → warnings); live preview of the speaker card and post in that event's style; "Confirm name and title" step.
4. **Sponsor portal:** sponsorship team creates sponsor + sets tier; sponsor uploads logo (light/dark); deliverables list for their tier with status.
5. **Asset generation:** render speaker posts (portrait + square), speaker cards, session walls (very wide LED ratio, 3:1, 4608x1536 scaled), sponsor posts. Render in HTML/CSS or SVG from the data. When data changes, affected assets are flagged "needs regeneration".
6. **Review queue:** each asset waits for a named approver; approve → locked; a later data change creates v2 for review with a before/after view (old version is never silently replaced).
7. **Auto-poster:** a calendar of approved posts scheduled to X / LinkedIn / Instagram (mock only, nothing is sent).
8. **Speaker share kits:** a per-speaker private download page listing their session clips (mock thumbnails + durations).

## Demo flows that must work end to end (PRD section 7)
1. Speaker confirmed → speaker fills form → card + post generated → appear in review queue → approved → post shows on the calendar.
2. **Late agenda change (the hero demo):** Programming moves a speaker to another session → affected session walls flag and regenerate → review queue shows before/after → approve → Operations sees the updated file ready to download.
3. New sponsor → tier set → logo uploaded → assets that include that tier get flagged for review.
4. After the event → speaker opens their share-kit page and sees their clips.

Add a small "Demo guide" panel (toggleable) that walks the presenter through flows 1–4 step by step.

## Quality bar
- Looks designed and calm, not a generic admin template: dark UI is fine, generous spacing, one accent per event.
- Works at laptop width (1280–1440px). Phone width is not required.
- No console errors. `npm run build` passes.

## Done means
- `npm install && npm run dev` starts it on port 5340.
- All 4 demo flows work by clicking.
- A short `README.md`: how to run, and a 6-step demo script for presenting it.
- When finished, reply with: the URL, what works, and anything you skipped.

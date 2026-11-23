# IBW Team Platform | PRD

## 1. Summary
One shared platform where speakers, sponsors, and the IBW team enter information once, and every design and video asset is produced from it automatically: speaker posts, speaker cards and session walls for the LED screens, sponsor reels and posts, and after the event, clips for speakers to share.

In 2026 most of these generators were built already, but they run on one laptop and only one person can operate them. This platform puts them in one place, connects them to the source data, and opens them to the whole team.

## 2. Problem (IBW 2026)
- Speaker details were in many places (Airtable form, a Tally form for IIF, a confirmed-speakers sheet, the website). Copied by hand; some rows had names and companies swapped.
- Wrong people and wrong photos: online photos of a different person with the same name; one card briefly overwritten with another person's.
- Late changes: agenda, line-ups, sponsor tiers changed until the night before. Every change meant regenerating walls, posts, reels by hand.
- Sponsor logos arrived by chat, in low quality (~600 px).
- One person, one laptop: every request went through one person; hand-offs were zip folders.
- Post-event video was manual; speakers had no easy way to get their own clips.

## 3. Goals
1. One source of truth for speakers, sessions, sponsors, events. Nothing typed twice.
2. Speakers and sponsors submit and update their own details and files.
3. Every standard asset is generated from the data, and regenerates when data changes.
4. Nothing is published without a person approving it.
5. Any team member can use it.

Non-goals: ticketing/registrations/payments; replacing creative design work; a public website.

## 4. Users
| User | Needs |
| --- | --- |
| Speakers | Submit/update details and photo once, preview their card, download clips after the event |
| Sponsors | Upload logos and brand files once, see what they will receive |
| Sponsorship team | Onboard sponsors, set/change tiers, track deliverables |
| Programming / agenda | Build and change the agenda; see walls update |
| Design & marketing | Generate, review, export all assets; schedule posts |
| Events & operations | Final screen and print files in the right formats |
| Leadership | Status: ready, waiting, changed |

## 5. Existing tools (reused as engines)
Speaker PIP generator (cards + 100+ session walls, LED 4608x1536, IBW/IIF/FAF); speaker post generator (portrait + square); sponsor reel generator (LED formats); sponsor and partner posts; session video pipeline; print check.

## 6. Proposed solution
- A. Shared data: events (IBW, IIF, FAF; later Offstage, Insidr), speakers, sessions, sponsors, partners. Each event has its own brand style. Every change logged (who/when) and undoable. Agenda wording stored exactly as approved.
- B. Speaker portal: one form per event; photo upload with size/sharpness checks and warnings (too small, B&W, illustration); preview of card and post; confirm name/title spelling; later changes flag dependent assets.
- C. Sponsor portal: sponsorship team creates sponsor + tier; sponsor uploads logos (vector, light/dark) and guidelines; sees tier deliverables with status; tier changes update reels/posts/walls/print.
- D. Asset generation: generators run from shared data; regenerate on change; team sees what changed; exports for social, LED, print.
- E. Review and approval: every asset enters a review queue; named approver; approved assets locked; later changes create a new version for review.
- F. Auto-poster: schedule approved posts to X, LinkedIn, Instagram; calendar view per event.
- G. Speaker share kits: clips per speaker after the event; private download page per speaker.

## 7. Key flows
- Speaker confirmed: programming adds speaker to session → speaker fills form, uploads photo, confirms preview → post + card generated into review → approved → post scheduled, card ready for wall.
- Late agenda change: programming moves speaker → affected walls regenerate → review shows before/after → after approval operations downloads updated files.
- New sponsor: create + tier → sponsor uploads logos → affected assets flagged and regenerated for review.
- After the event: session videos → clips per speaker → speaker gets download link.

## 8. Requirements
P0: shared data with history/undo; speaker form with photo checks + preview; sponsor onboarding + logo upload; posts/cards/walls from data; review queue with named approval; team logins with roles.
P1: sponsor reels/posts from data; hosted online; auto-poster with calendar; share kits.
P2: Offstage/Insidr in same data; post performance numbers in dashboard.

## 9. Quality and safety
Roles (speakers edit only their profile; sponsors only their brand files; sponsorship owns tiers; programming owns agenda). No silent overwrites. Human approval for anything with a name/face/logo. Speaker contact details team-only. LED/print specs met. Wall regeneration in minutes.

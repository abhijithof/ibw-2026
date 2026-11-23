import type { AppState, AssetRecord, ChangeEntry, ScheduledPost, Speaker, StoredImage } from '../types';
import { SEED_SPEAKERS } from '../mock/speakers';
import { SEED_SESSIONS } from '../mock/sessions';
import { SEED_PARTNERS, SEED_SPONSORS } from '../mock/sponsors';
import { SEED_PROCESSED_SESSIONS, makeClips } from '../mock/clips';
import { avatarSvg } from '../lib/avatar';
import { logoDataUrl } from '../lib/logo';
import { dataHash, strHash } from '../lib/hash';
import { expectedAssets } from '../lib/assets';

export const STATE_VERSION = 3;

const HOUR = 3600_000;
const DAY = 24 * HOUR;

export function buildSeed(): AppState {
  const now = Date.now();
  const speakers: Speaker[] = SEED_SPEAKERS.map((s) => ({
    ...s,
    shareToken: 'k' + strHash(s.id + 'kit').toString(36).slice(0, 7),
  }));

  const images: Record<string, StoredImage> = {};
  for (const s of speakers) {
    if (s.photoId) {
      images[s.photoId] = {
        id: s.photoId,
        src: avatarSvg(s.id),
        width: 2000,
        height: 2500,
        kind: 'avatar',
        fileName: `${s.id.slice(3)}-headshot.jpg`,
      };
    }
  }
  for (const so of SEED_SPONSORS) {
    for (const variant of ['light', 'dark'] as const) {
      const id = variant === 'light' ? so.logoLightId : so.logoDarkId;
      if (!id) continue;
      const l = logoDataUrl(so.name, variant);
      images[id] = { id, src: l.src, width: l.width, height: l.height, kind: 'vector', fileName: `${so.id.slice(3)}-${variant}.svg` };
    }
  }

  const base: AppState = {
    version: STATE_VERSION,
    role: 'leadership',
    actingSpeakerId: 'sp-leela',
    actingSponsorId: 'so-bramble',
    speakers,
    sessions: structuredClone(SEED_SESSIONS),
    sponsors: structuredClone(SEED_SPONSORS),
    partners: structuredClone(SEED_PARTNERS),
    images,
    history: [],
    assets: {},
    schedule: [],
    autoSchedule: true,
    clips: [],
    clipsProcessed: [...SEED_PROCESSED_SESSIONS],
    kitLinksSent: [],
  };

  /* ---- Assets: v1 was approved two days ago, built from the data as it was then. ---- */
  // Tomas changed his title after approval, so his assets and his session wall are flagged.
  const tomasOld = 'Product Director';
  const past: AppState = structuredClone(base);
  past.speakers.find((s) => s.id === 'sp-tomas')!.title = tomasOld;

  const inReviewIds = new Set([
    'session-wall|IIF|iif-101',
    'session-wall|IIF|iif-102',
    'sponsor-wall|FAF|FAF',
    'speaker-post-portrait|FAF|sp-mei',
    'speaker-post-square|FAF|sp-mei',
    'speaker-card|FAF|sp-mei',
  ]);

  for (const e of expectedAssets(past)) {
    const pending = inReviewIds.has(e.id);
    const created = now - (pending ? 5 * HOUR : 2 * DAY + (strHash(e.id) % 20) * HOUR);
    const rec: AssetRecord = {
      id: e.id,
      kind: e.kind,
      eventId: e.eventId,
      refId: e.refId,
      approver: e.eventId === 'IIF' && e.kind === 'session-wall' ? 'tm-farah' : 'tm-ananya',
      versions: [
        {
          v: 1,
          createdAt: created,
          createdBy: 'Generator',
          reason: 'First version',
          hash: dataHash(e.data),
          data: e.data,
          status: pending ? 'in_review' : 'approved',
          reviewedBy: pending ? undefined : e.eventId === 'IIF' ? 'Farah Qureshi' : 'Ananya Rao',
          reviewedAt: pending ? undefined : created + 3 * HOUR,
        },
      ],
      downloadedV: pending ? undefined : 1,
    };
    base.assets[e.id] = rec;
  }

  /* ---- History ---- */
  const tomasNow = base.speakers.find((s) => s.id === 'sp-tomas')!;
  const tomasBefore = { ...tomasNow, title: tomasOld };
  const larkspur = base.sponsors.find((s) => s.id === 'so-larkspur')!;
  const s102 = base.sessions.find((s) => s.id === 'ibw-102')!;
  const history: ChangeEntry[] = [
    {
      id: 'h-seed-4',
      at: now - 40 * 60_000,
      by: 'Tomas Lindqvist',
      role: 'speaker',
      summary: 'Tomas Lindqvist changed title: “Product Director” → “Director of Product”',
      changes: [{ type: 'speaker', id: 'sp-tomas', before: tomasBefore, after: structuredClone(tomasNow) }],
    },
    {
      id: 'h-seed-3',
      at: now - 26 * HOUR,
      by: 'Kabir Sethi',
      role: 'programming',
      summary: 'Added Leela Ferreira to “Tokenised funds: from pilot to portfolio”',
      changes: [
        { type: 'session', id: 'ibw-102', before: { ...s102, speakerIds: s102.speakerIds.filter((x) => x !== 'sp-leela') }, after: structuredClone(s102) },
      ],
    },
    {
      id: 'h-seed-2',
      at: now - 3 * DAY,
      by: 'Nikhil Bose',
      role: 'sponsorship',
      summary: 'Larkspur Labs tier: Silver → Gold',
      changes: [{ type: 'sponsor', id: 'so-larkspur', before: { ...larkspur, tier: 'Silver' }, after: structuredClone(larkspur) }],
    },
    {
      id: 'h-seed-1',
      at: now - 4 * DAY,
      by: 'Nikhil Bose',
      role: 'sponsorship',
      summary: 'Created sponsor Bramble Exchange (Gold, IBW)',
      changes: [{ type: 'sponsor', id: 'so-bramble', before: null, after: structuredClone(base.sponsors.find((s) => s.id === 'so-bramble')) }],
    },
  ];
  base.history = history;

  /* ---- Calendar: approved posts already scheduled ---- */
  const plan: [string, string, string][] = [
    ['sp-sana', '2027-11-23', '10:00'],
    ['sp-arjun', '2027-11-24', '10:00'],
    ['sp-rohan', '2027-11-25', '13:00'],
    ['sp-priya', '2027-11-26', '10:00'],
    ['sp-daniel', '2027-11-27', '13:00'],
    ['sp-aisha', '2027-11-29', '10:00'],
    ['sp-vikram', '2027-11-30', '13:00'],
  ];
  const schedule: ScheduledPost[] = [];
  for (const [sid, date, time] of plan) {
    schedule.push({ id: `sch-${sid}-p`, assetId: `speaker-post-portrait|IBW|${sid}`, date, time, platforms: ['Instagram'] });
    schedule.push({ id: `sch-${sid}-s`, assetId: `speaker-post-square|IBW|${sid}`, date, time, platforms: ['X', 'LinkedIn'] });
  }
  schedule.push({ id: 'sch-karan', assetId: 'speaker-post-square|IIF|sp-karan', date: '2027-11-24', time: '17:00', platforms: ['LinkedIn'] });
  schedule.push({ id: 'sch-elena', assetId: 'speaker-post-square|IIF|sp-elena', date: '2027-11-26', time: '17:00', platforms: ['LinkedIn', 'X'] });
  schedule.push({ id: 'sch-veridian', assetId: 'sponsor-post|IBW|so-veridian', date: '2027-11-23', time: '17:00', platforms: ['X', 'LinkedIn', 'Instagram'] });
  schedule.push({ id: 'sch-kestrel', assetId: 'sponsor-post|IBW|so-kestrel', date: '2027-11-25', time: '17:00', platforms: ['LinkedIn', 'Instagram'] });
  schedule.push({ id: 'sch-ravi', assetId: 'speaker-post-portrait|FAF|sp-ravi', date: '2027-11-28', time: '10:00', platforms: ['Instagram'] });
  base.schedule = schedule;

  /* ---- Share kits ---- */
  for (const sessionId of SEED_PROCESSED_SESSIONS) {
    const se = base.sessions.find((s) => s.id === sessionId)!;
    for (const spId of se.speakerIds) {
      const sp = base.speakers.find((s) => s.id === spId);
      if (!sp || sp.status !== 'submitted') continue;
      base.clips.push(...makeClips(sessionId, spId));
      if (!base.kitLinksSent.includes(spId)) base.kitLinksSent.push(spId);
    }
  }

  return base;
}

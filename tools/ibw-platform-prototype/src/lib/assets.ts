import type {
  AppState,
  AssetKind,
  AssetRecord,
  AssetState,
  AssetVersion,
  EventId,
  RenderData,
  Sponsor,
  SponsorWallRender,
  Tier,
  WallRender,
} from '../types';
import { EVENT_BY_ID, EVENT_IDS } from '../mock/events';
import { TIERS } from '../mock/sponsors';
import { dataHash } from './hash';
import { dayLabel } from './dates';

export const KIND_META: Record<AssetKind, { label: string; short: string; w: number; h: number; format: string; group: 'social' | 'led' }> = {
  'speaker-post-portrait': { label: 'Speaker post · portrait', short: 'Post 4:5', w: 1080, h: 1350, format: 'Instagram · 1080×1350', group: 'social' },
  'speaker-post-square': { label: 'Speaker post · square', short: 'Post 1:1', w: 1080, h: 1080, format: 'X / LinkedIn · 1080×1080', group: 'social' },
  'speaker-card': { label: 'Speaker card (PIP)', short: 'PIP card', w: 1920, h: 1080, format: 'LED PIP · 1920×1080', group: 'led' },
  'session-wall': { label: 'Session wall', short: 'Session wall', w: 4608, h: 1536, format: 'LED 3:1 · 4608×1536', group: 'led' },
  'sponsor-post': { label: 'Sponsor post', short: 'Sponsor post', w: 1080, h: 1080, format: 'Social · 1080×1080', group: 'social' },
  'sponsor-wall': { label: 'Sponsor wall', short: 'Sponsor wall', w: 4608, h: 1536, format: 'LED 3:1 · 4608×1536', group: 'led' },
};

export const POST_KINDS: AssetKind[] = ['speaker-post-portrait', 'speaker-post-square', 'sponsor-post'];

export function assetId(kind: AssetKind, eventId: EventId, refId: string) {
  return `${kind}|${eventId}|${refId}`;
}

export function logoFor(s: Sponsor, on: 'dark' | 'light'): string | null {
  return on === 'dark' ? s.logoDarkId ?? s.logoLightId : s.logoLightId ?? s.logoDarkId;
}

export interface ExpectedAsset {
  id: string;
  kind: AssetKind;
  eventId: EventId;
  refId: string;
  title: string;
  data: RenderData;
}

export function wallData(state: AppState, sessionId: string): WallRender | null {
  const se = state.sessions.find((s) => s.id === sessionId);
  if (!se) return null;
  const title = state.sponsors.find((s) => s.tier === 'Title' && s.eventIds.includes(se.eventId) && logoFor(s, 'dark'));
  return {
    t: 'wall',
    eventId: se.eventId,
    sessionId: se.id,
    title: se.title,
    dayLabel: dayLabel(se.eventId, se.day),
    time: `${se.start}–${se.end}`,
    stage: se.stage,
    speakers: se.speakerIds
      .map((id) => state.speakers.find((p) => p.id === id))
      .filter((p): p is NonNullable<typeof p> => !!p)
      .map((p) => ({ id: p.id, name: p.name, title: p.title, company: p.company, photoId: p.photoId })),
    presentedBy: title ? { name: title.name, logoId: logoFor(title, 'dark') } : null,
  };
}

export function sponsorWallData(state: AppState, eventId: EventId): SponsorWallRender {
  return {
    t: 'sponsor-wall',
    eventId,
    tiers: TIERS.map((tier: Tier) => ({
      tier,
      sponsors: state.sponsors
        .filter((s) => s.tier === tier && s.eventIds.includes(eventId) && logoFor(s, 'light'))
        .map((s) => ({ name: s.name, logoId: logoFor(s, 'light') })),
    })).filter((t) => t.sponsors.length > 0),
  };
}

export function expectedAssets(state: AppState): ExpectedAsset[] {
  const out: ExpectedAsset[] = [];
  for (const sp of state.speakers) {
    if (sp.status !== 'submitted') continue;
    for (const ev of sp.eventIds) {
      for (const kind of ['speaker-post-portrait', 'speaker-post-square', 'speaker-card'] as AssetKind[]) {
        out.push({
          id: assetId(kind, ev, sp.id),
          kind,
          eventId: ev,
          refId: sp.id,
          title: sp.name,
          data: { t: 'speaker', eventId: ev, name: sp.name, title: sp.title, company: sp.company, photoId: sp.photoId },
        });
      }
    }
  }
  for (const se of state.sessions) {
    const d = wallData(state, se.id)!;
    out.push({ id: assetId('session-wall', se.eventId, se.id), kind: 'session-wall', eventId: se.eventId, refId: se.id, title: se.title, data: d });
  }
  for (const so of state.sponsors) {
    const logo = logoFor(so, 'light');
    if (!logo) continue;
    for (const ev of so.eventIds) {
      out.push({
        id: assetId('sponsor-post', ev, so.id),
        kind: 'sponsor-post',
        eventId: ev,
        refId: so.id,
        title: so.name,
        data: { t: 'sponsor-post', eventId: ev, name: so.name, tier: so.tier, logoId: logo },
      });
    }
  }
  for (const ev of EVENT_IDS) {
    out.push({ id: assetId('sponsor-wall', ev, ev), kind: 'sponsor-wall', eventId: ev, refId: ev, title: `${EVENT_BY_ID[ev].name} sponsor wall`, data: sponsorWallData(state, ev) });
  }
  return out;
}

export function latest(rec?: AssetRecord): AssetVersion | undefined {
  return rec?.versions[rec.versions.length - 1];
}

export function latestApproved(rec?: AssetRecord): AssetVersion | undefined {
  if (!rec) return undefined;
  for (let i = rec.versions.length - 1; i >= 0; i--) if (rec.versions[i]!.status === 'approved') return rec.versions[i];
  return undefined;
}

export function statusOf(rec: AssetRecord | undefined, currentHash: string): AssetState {
  const l = latest(rec);
  if (!l) return 'not_generated';
  if (l.hash !== currentHash) return 'needs_regen';
  if (l.status === 'in_review') return 'in_review';
  if (l.status === 'changes_requested') return 'changes_requested';
  return 'approved';
}

export interface AssetView extends ExpectedAsset {
  hash: string;
  record?: AssetRecord;
  status: AssetState;
  latest?: AssetVersion;
  approved?: AssetVersion;
  /** true when something changed after an approval (needs regen, or a newer version in review) */
  changedSinceApproval: boolean;
}

export function buildViews(state: AppState): AssetView[] {
  return expectedAssets(state).map((e) => {
    const hash = dataHash(e.data);
    const record = state.assets[e.id];
    const status = statusOf(record, hash);
    const l = latest(record);
    const approved = latestApproved(record);
    return {
      ...e,
      hash,
      record,
      status,
      latest: l,
      approved,
      changedSinceApproval: !!approved && (status === 'needs_regen' || (status === 'in_review' && l !== approved)),
    };
  });
}

/* ---------------- human-readable diffs ---------------- */

export function describeDiff(before: RenderData | undefined, after: RenderData): string[] {
  if (!before) return ['First version'];
  const out: string[] = [];
  if (before.t === 'speaker' && after.t === 'speaker') {
    if (before.name !== after.name) out.push(`Name: “${before.name}” → “${after.name}”`);
    if (before.title !== after.title) out.push(`Title: “${before.title}” → “${after.title}”`);
    if (before.company !== after.company) out.push(`Company: “${before.company}” → “${after.company}”`);
    if (before.photoId !== after.photoId) out.push('New photo');
  } else if (before.t === 'wall' && after.t === 'wall') {
    if (before.title !== after.title) out.push(`Session title changed`);
    if (before.dayLabel !== after.dayLabel || before.time !== after.time) out.push(`Time: ${before.dayLabel} ${before.time} → ${after.dayLabel} ${after.time}`);
    if (before.stage !== after.stage) out.push(`Stage: ${before.stage} → ${after.stage}`);
    const bIds = before.speakers.map((s) => s.id);
    const aIds = after.speakers.map((s) => s.id);
    for (const s of after.speakers) if (!bIds.includes(s.id)) out.push(`Speaker added: ${s.name}`);
    for (const s of before.speakers) if (!aIds.includes(s.id)) out.push(`Speaker removed: ${s.name}`);
    for (const s of after.speakers) {
      const b = before.speakers.find((x) => x.id === s.id);
      if (!b) continue;
      if (b.name !== s.name || b.title !== s.title || b.company !== s.company) out.push(`${s.name}: details updated`);
      if (b.photoId !== s.photoId) out.push(`${s.name}: new photo`);
    }
    if (JSON.stringify(before.presentedBy) !== JSON.stringify(after.presentedBy)) out.push('“Presented by” sponsor changed');
  } else if (before.t === 'sponsor-post' && after.t === 'sponsor-post') {
    if (before.tier !== after.tier) out.push(`Tier: ${before.tier} → ${after.tier}`);
    if (before.name !== after.name) out.push(`Name: ${before.name} → ${after.name}`);
    if (before.logoId !== after.logoId) out.push('New logo');
  } else if (before.t === 'sponsor-wall' && after.t === 'sponsor-wall') {
    const flat = (d: SponsorWallRender) => d.tiers.flatMap((t) => t.sponsors.map((s) => ({ ...s, tier: t.tier })));
    const b = flat(before);
    const a = flat(after);
    for (const s of a) {
      const old = b.find((x) => x.name === s.name);
      if (!old) out.push(`Added: ${s.name} (${s.tier})`);
      else if (old.tier !== s.tier) out.push(`${s.name}: ${old.tier} → ${s.tier}`);
      else if (old.logoId !== s.logoId) out.push(`${s.name}: new logo`);
    }
    for (const s of b) if (!a.find((x) => x.name === s.name)) out.push(`Removed: ${s.name}`);
  }
  return out.length ? out : ['Layout refresh (no data change)'];
}

import type {
  AppState,
  AssetKind,
  EntityChange,
  EntityType,
  EventId,
  Partner,
  Platform,
  Role,
  Session,
  Speaker,
  Sponsor,
  StoredImage,
  Tier,
} from '../types';
import { getState, replaceState, resetStorage, setState, setUi, toast, getUi } from './store';
import { buildSeed } from './seed';
import { actorName } from '../roles';
import { assetId, buildViews, describeDiff, latest, latestApproved, POST_KINDS, type AssetView } from '../lib/assets';
import { uid, stableStringify, strHash } from '../lib/hash';
import { addDays } from '../lib/dates';
import { DEMO_TODAY, EVENT_BY_ID } from '../mock/events';
import { makeClips } from '../mock/clips';
import type { AnalyzedImage } from '../lib/photoChecks';
import { TEAM_BY_ID } from '../mock/team';

/* ---------------- helpers ---------------- */

const collection = (s: AppState, type: EntityType): { id: string }[] =>
  type === 'speaker' ? s.speakers : type === 'session' ? s.sessions : type === 'sponsor' ? s.sponsors : s.partners;

function snapshot<T>(v: T): T {
  return JSON.parse(JSON.stringify(v)) as T;
}

/**
 * Apply a data change and log it in one step. `mutate` edits the draft;
 * `touched` lists the entities it changes so before/after can be recorded.
 */
function change(summary: string, touched: { type: EntityType; id: string }[], mutate: (d: AppState) => void) {
  const before = getState();
  const beforeSnaps = touched.map((t) => snapshot(collection(before, t.type).find((e) => e.id === t.id) ?? null));
  setState((d) => {
    mutate(d);
    const changes: EntityChange[] = touched.map((t, i) => ({
      type: t.type,
      id: t.id,
      before: beforeSnaps[i],
      after: snapshot(collection(d, t.type).find((e) => e.id === t.id) ?? null),
    }));
    d.history.unshift({ id: uid('h'), at: Date.now(), by: actorName(before), role: before.role, summary, changes });
  });
  announceAffected(before);
}

/** After a data change, tell the user which approved/reviewed assets are now out of date. */
function announceAffected(prev: AppState) {
  const prevViews = new Map(buildViews(prev).map((v) => [v.id, v.status]));
  const now = buildViews(getState());
  const newlyFlagged = now.filter((v) => v.status === 'needs_regen' && prevViews.get(v.id) !== 'needs_regen');
  if (!newlyFlagged.length) return;
  const walls = newlyFlagged.filter((v) => v.kind === 'session-wall').length;
  const label =
    walls === newlyFlagged.length
      ? `${walls} session wall${walls > 1 ? 's' : ''}`
      : `${newlyFlagged.length} asset${newlyFlagged.length > 1 ? 's' : ''}`;
  const ids = newlyFlagged.map((v) => v.id);
  const role = getState().role;
  toast(
    `${label} affected by this change and flagged “needs regeneration”.`,
    'warn',
    role === 'design' || role === 'programming'
      ? { label: 'Regenerate now', run: () => regenerate(ids) }
      : undefined,
  );
}

/* ---------------- role / identity ---------------- */

export function setRole(role: Role) {
  setState((d) => {
    d.role = role;
  });
}
export function setActingSpeaker(id: string) {
  setState((d) => {
    d.actingSpeakerId = id;
  });
}
export function setActingSponsor(id: string) {
  setState((d) => {
    d.actingSponsorId = id;
  });
}

export function resetDemo() {
  resetStorage();
  replaceState(buildSeed());
  setUi({ focus: null, regenerating: [] });
  toast('Demo data reset to the starting point.', 'ok');
}

/* ---------------- agenda (Programming) ---------------- */

export function moveSpeaker(speakerId: string, fromId: string, toId: string) {
  const s = getState();
  const sp = s.speakers.find((x) => x.id === speakerId)!;
  const from = s.sessions.find((x) => x.id === fromId)!;
  const to = s.sessions.find((x) => x.id === toId)!;
  change(`Moved ${sp.name}: “${from.title}” → “${to.title}”`, [
    { type: 'session', id: fromId },
    { type: 'session', id: toId },
    ...(sp.eventIds.includes(to.eventId) ? [] : [{ type: 'speaker' as const, id: speakerId }]),
  ], (d) => {
    const f = d.sessions.find((x) => x.id === fromId)!;
    const t = d.sessions.find((x) => x.id === toId)!;
    f.speakerIds = f.speakerIds.filter((x) => x !== speakerId);
    if (!t.speakerIds.includes(speakerId)) t.speakerIds.push(speakerId);
    const dsp = d.speakers.find((x) => x.id === speakerId)!;
    if (!dsp.eventIds.includes(t.eventId)) dsp.eventIds.push(t.eventId);
  });
}

export function addSpeakerToSession(speakerId: string, sessionId: string) {
  const s = getState();
  const sp = s.speakers.find((x) => x.id === speakerId)!;
  const se = s.sessions.find((x) => x.id === sessionId)!;
  change(`Added ${sp.name} to “${se.title}”`, [
    { type: 'session', id: sessionId },
    ...(sp.eventIds.includes(se.eventId) ? [] : [{ type: 'speaker' as const, id: speakerId }]),
  ], (d) => {
    const t = d.sessions.find((x) => x.id === sessionId)!;
    if (!t.speakerIds.includes(speakerId)) t.speakerIds.push(speakerId);
    const dsp = d.speakers.find((x) => x.id === speakerId)!;
    if (!dsp.eventIds.includes(t.eventId)) dsp.eventIds.push(t.eventId);
    if (dsp.status === 'invited') dsp.status = 'confirmed';
  });
}

export function removeSpeakerFromSession(speakerId: string, sessionId: string) {
  const s = getState();
  const sp = s.speakers.find((x) => x.id === speakerId)!;
  const se = s.sessions.find((x) => x.id === sessionId)!;
  change(`Removed ${sp.name} from “${se.title}”`, [{ type: 'session', id: sessionId }], (d) => {
    const t = d.sessions.find((x) => x.id === sessionId)!;
    t.speakerIds = t.speakerIds.filter((x) => x !== speakerId);
  });
}

export function updateSession(sessionId: string, patch: Partial<Pick<Session, 'title' | 'day' | 'start' | 'end' | 'stage'>>) {
  const se = getState().sessions.find((x) => x.id === sessionId)!;
  const parts: string[] = [];
  if (patch.title !== undefined && patch.title !== se.title) parts.push('title');
  if ((patch.start && patch.start !== se.start) || (patch.end && patch.end !== se.end) || (patch.day && patch.day !== se.day)) parts.push('time');
  if (patch.stage !== undefined && patch.stage !== se.stage) parts.push('stage');
  if (!parts.length) return;
  change(`Updated ${parts.join(', ')} of “${patch.title ?? se.title}”`, [{ type: 'session', id: sessionId }], (d) => {
    Object.assign(d.sessions.find((x) => x.id === sessionId)!, patch);
  });
}

export function addSpeaker(input: { name: string; title: string; company: string; email: string; sessionId: string }) {
  const s = getState();
  const se = s.sessions.find((x) => x.id === input.sessionId)!;
  const id = 'sp-' + uid('n').slice(2);
  const sp: Speaker = {
    id,
    name: input.name,
    title: input.title,
    company: input.company,
    bio: '',
    email: input.email,
    phone: '',
    eventIds: [se.eventId],
    photoId: null,
    status: 'confirmed',
    nameConfirmed: false,
    shareToken: 'k' + strHash(id + 'kit').toString(36).slice(0, 7),
  };
  setState((d) => {
    d.speakers.push(sp);
  });
  change(`Confirmed ${sp.name} and added to “${se.title}”`, [
    { type: 'speaker', id },
    { type: 'session', id: se.id },
  ], (d) => {
    d.sessions.find((x) => x.id === se.id)!.speakerIds.push(id);
  });
  // first history entry should record the speaker as created
  setState((d) => {
    const h = d.history[0]!;
    h.changes[0]!.before = null;
  });
  return id;
}

/* ---------------- speaker portal ---------------- */

export function storeImage(a: AnalyzedImage, kind: StoredImage['kind'], fileName: string): string {
  const id = uid('img');
  setState((d) => {
    d.images[id] = { id, src: a.src, width: a.width, height: a.height, kind, checks: a.checks, fileName };
  });
  return id;
}

export function updateSpeakerProfile(speakerId: string, patch: Partial<Pick<Speaker, 'name' | 'title' | 'company' | 'bio' | 'phone' | 'photoId'>>, summary?: string) {
  const sp = getState().speakers.find((x) => x.id === speakerId)!;
  const changed = (Object.keys(patch) as (keyof typeof patch)[]).filter((k) => patch[k] !== sp[k]);
  if (!changed.length) return;
  const label = summary ?? `${sp.name} updated ${changed.map((k) => (k === 'photoId' ? 'photo' : k)).join(', ')}`;
  change(label, [{ type: 'speaker', id: speakerId }], (d) => {
    const t = d.speakers.find((x) => x.id === speakerId)!;
    Object.assign(t, patch);
  });
}

/** Speaker confirms name/title spelling and submits: first versions go straight to review. */
export function submitSpeakerForm(speakerId: string) {
  const sp = getState().speakers.find((x) => x.id === speakerId)!;
  const first = sp.status !== 'submitted';
  change(first ? `${sp.name} confirmed name, title and photo` : `${sp.name} re-confirmed details`, [{ type: 'speaker', id: speakerId }], (d) => {
    const t = d.speakers.find((x) => x.id === speakerId)!;
    t.status = 'submitted';
    t.nameConfirmed = true;
  });
  const ids = buildViews(getState())
    .filter((v) => v.refId === speakerId && v.status === 'not_generated')
    .map((v) => v.id);
  if (ids.length) {
    generate(ids, 'Speaker submitted form', sp.name);
    toast(`${ids.length} assets generated for ${sp.name} and sent to the review queue.`, 'ok');
  }
}

/* ---------------- sponsors (Sponsorship / Sponsor) ---------------- */

export function createSponsor(input: { name: string; tier: Tier; eventIds: EventId[]; contactName: string; contactEmail: string }): string {
  const id = 'so-' + uid('n').slice(2);
  const so: Sponsor = { id, ...input, logoLightId: null, logoDarkId: null, guidelinesFile: null };
  setState((d) => {
    d.sponsors.push(so);
  });
  change(`Created sponsor ${so.name} (${so.tier}, ${so.eventIds.join(' + ')})`, [{ type: 'sponsor', id }], () => {});
  setState((d) => {
    d.history[0]!.changes[0]!.before = null;
  });
  return id;
}

export function setSponsorTier(id: string, tier: Tier) {
  const so = getState().sponsors.find((x) => x.id === id)!;
  if (so.tier === tier) return;
  change(`${so.name} tier: ${so.tier} → ${tier}`, [{ type: 'sponsor', id }], (d) => {
    d.sponsors.find((x) => x.id === id)!.tier = tier;
  });
}

export function setSponsorLogo(id: string, variant: 'light' | 'dark', imageId: string) {
  const so = getState().sponsors.find((x) => x.id === id)!;
  change(`${so.name} uploaded ${variant} logo`, [{ type: 'sponsor', id }], (d) => {
    const t = d.sponsors.find((x) => x.id === id)!;
    if (variant === 'light') t.logoLightId = imageId;
    else t.logoDarkId = imageId;
  });
  const ids = buildViews(getState())
    .filter((v) => v.refId === id && v.status === 'not_generated')
    .map((v) => v.id);
  if (ids.length) {
    generate(ids, 'Logo received', so.name);
    toast(`Welcome post for ${so.name} generated and sent to review.`, 'ok');
  }
}

export function setSponsorGuidelines(id: string, fileName: string) {
  const so = getState().sponsors.find((x) => x.id === id)!;
  change(`${so.name} uploaded brand guidelines`, [{ type: 'sponsor', id }], (d) => {
    d.sponsors.find((x) => x.id === id)!.guidelinesFile = fileName;
  });
}

export function addPartner(p: Omit<Partner, 'id'>) {
  const id = 'pa-' + uid('n').slice(2);
  setState((d) => {
    d.partners.push({ id, ...p });
  });
  change(`Added partner ${p.name}`, [{ type: 'partner', id }], () => {});
  setState((d) => {
    d.history[0]!.changes[0]!.before = null;
  });
}

/* ---------------- history / undo ---------------- */

export function undoBlockedReason(state: AppState, entryId: string): string | null {
  const e = state.history.find((h) => h.id === entryId);
  if (!e) return 'Not found';
  if (e.undoneBy) return 'Already undone';
  for (const c of e.changes) {
    const cur = collection(state, c.type).find((x) => x.id === c.id) ?? null;
    if (stableStringify(cur) !== stableStringify(c.after)) return 'Changed again since. Undo the newer change first.';
  }
  return null;
}

export function undo(entryId: string) {
  const prev = getState();
  const entry = prev.history.find((h) => h.id === entryId)!;
  const blocked = undoBlockedReason(prev, entryId);
  if (blocked) {
    toast(blocked, 'warn');
    return;
  }
  setState((d) => {
    const changes: EntityChange[] = [];
    for (const c of entry.changes) {
      const list = collection(d, c.type) as { id: string }[];
      const idx = list.findIndex((x) => x.id === c.id);
      const cur = idx >= 0 ? snapshot(list[idx]) : null;
      if (c.before === null) {
        if (idx >= 0) list.splice(idx, 1);
        // removing a speaker/sponsor: also drop references
        if (c.type === 'speaker') d.sessions.forEach((s) => (s.speakerIds = s.speakerIds.filter((x) => x !== c.id)));
      } else if (idx >= 0) {
        list[idx] = snapshot(c.before) as { id: string };
      } else {
        list.push(snapshot(c.before) as { id: string });
      }
      changes.push({ type: c.type, id: c.id, before: cur, after: c.before === null ? null : snapshot(c.before) });
    }
    const by = actorName(prev);
    d.history.find((h) => h.id === entryId)!.undoneBy = by;
    d.history.unshift({ id: uid('h'), at: Date.now(), by, role: prev.role, summary: `Undo: ${entry.summary}`, changes, isUndo: true });
  });
  toast('Change undone. The log keeps both entries.', 'ok');
  announceAffected(prev);
}

/* ---------------- generation / review ---------------- */

function generate(ids: string[], reason: string, by: string) {
  const views = new Map(buildViews(getState()).map((v) => [v.id, v]));
  setState((d) => {
    for (const id of ids) {
      const v = views.get(id);
      if (!v) continue;
      let rec = d.assets[id];
      if (!rec) {
        rec = d.assets[id] = {
          id,
          kind: v.kind,
          eventId: v.eventId,
          refId: v.refId,
          approver: 'tm-ananya',
          versions: [],
        };
      }
      const prevLatest = rec.versions[rec.versions.length - 1];
      // an unapproved version that never got approved is superseded by the new one
      if (prevLatest && (prevLatest.status === 'in_review' || prevLatest.status === 'changes_requested')) prevLatest.status = 'superseded';
      const base = latestApproved(rec);
      rec.versions.push({
        v: (prevLatest?.v ?? 0) + 1,
        createdAt: Date.now(),
        createdBy: by,
        reason: base ? describeDiff(base.data, v.data).join(' · ') : reason,
        hash: v.hash,
        data: snapshot(v.data),
        status: 'in_review',
      });
    }
  });
}

/** Regenerate flagged assets. Simulates a short render time. */
export function regenerate(ids: string[]) {
  if (!ids.length) return;
  const by = actorName(getState());
  setUi({ regenerating: [...getUi().regenerating, ...ids] });
  window.setTimeout(() => {
    generate(ids, 'Regenerated', by);
    setUi({ regenerating: getUi().regenerating.filter((x) => !ids.includes(x)) });
    toast(`${ids.length} regenerated as new version${ids.length > 1 ? 's' : ''}, waiting in the review queue.`, 'ok', {
      label: 'Open review queue',
      run: () => {
        window.location.hash = '#/review';
      },
    });
  }, 1100);
}

export function generateNow(ids: string[]) {
  generate(ids, 'Generated', actorName(getState()));
}

export function approve(assetIdStr: string) {
  const s = getState();
  const rec = s.assets[assetIdStr];
  const l = latest(rec);
  if (!rec || !l || l.status !== 'in_review') return;
  const by = actorName(s);
  setState((d) => {
    const r = d.assets[assetIdStr]!;
    for (const v of r.versions) if (v.status === 'approved') v.status = 'superseded';
    const lv = r.versions[r.versions.length - 1]!;
    lv.status = 'approved';
    lv.reviewedBy = by;
    lv.reviewedAt = Date.now();
  });
  if (POST_KINDS.includes(rec.kind) && s.autoSchedule) maybeAutoSchedule(assetIdStr);
  else
    toast(
      `v${l.v} approved by ${by} and locked.${rec.kind.endsWith('wall') || rec.kind === 'speaker-card' ? ' Operations can download it.' : ''}`,
      'ok',
    );
}

export function requestChanges(assetIdStr: string, note: string) {
  const by = actorName(getState());
  setState((d) => {
    const lv = d.assets[assetIdStr]!.versions[d.assets[assetIdStr]!.versions.length - 1]!;
    lv.status = 'changes_requested';
    lv.reviewedBy = by;
    lv.reviewedAt = Date.now();
    lv.note = note;
  });
}

export function setApprover(assetIdStr: string, memberId: string) {
  setState((d) => {
    d.assets[assetIdStr]!.approver = memberId;
  });
  toast(`Approver set to ${TEAM_BY_ID[memberId]?.name}.`, 'info');
}

export function markDownloaded(assetIdStr: string, v: number) {
  setState((d) => {
    const r = d.assets[assetIdStr];
    if (r) r.downloadedV = Math.max(r.downloadedV ?? 0, v);
  });
}

/* ---------------- auto-poster ---------------- */

const SLOTS = ['10:00', '13:00', '17:00'];

export function defaultPlatforms(kind: AssetKind): Platform[] {
  if (kind === 'speaker-post-portrait') return ['Instagram'];
  if (kind === 'speaker-post-square') return ['X', 'LinkedIn'];
  return ['X', 'LinkedIn', 'Instagram'];
}

function nextFreeSlot(s: AppState, eventId: EventId): { date: string; time: string } {
  const end = EVENT_BY_ID[eventId].days[0]!;
  let date = addDays(DEMO_TODAY, 1);
  for (let i = 0; i < 40; i++) {
    for (const time of SLOTS) {
      if (!s.schedule.some((p) => p.date === date && p.time === time)) return { date, time };
    }
    date = addDays(date, 1);
    if (date >= end) break;
  }
  return { date: addDays(DEMO_TODAY, 1), time: '17:00' };
}

function maybeAutoSchedule(id: string) {
  const s = getState();
  if (!s.autoSchedule) return;
  if (s.schedule.some((p) => p.assetId === id)) {
    toast('Approved. The scheduled post now uses the new version.', 'ok');
    return;
  }
  const rec = s.assets[id]!;
  // pair portrait + square of the same speaker in the same slot
  const sibling =
    rec.kind === 'speaker-post-portrait'
      ? assetId('speaker-post-square', rec.eventId, rec.refId)
      : rec.kind === 'speaker-post-square'
        ? assetId('speaker-post-portrait', rec.eventId, rec.refId)
        : null;
  const sib = sibling ? s.schedule.find((p) => p.assetId === sibling) : undefined;
  const slot = sib ? { date: sib.date, time: sib.time } : nextFreeSlot(s, rec.eventId);
  setState((d) => {
    d.schedule.push({ id: uid('sch'), assetId: id, date: slot.date, time: slot.time, platforms: defaultPlatforms(rec.kind) });
  });
  toast(`Approved and auto-scheduled for ${slot.date.slice(5).replace('-', '/')} at ${slot.time} (mock).`, 'ok', {
    label: 'View calendar',
    run: () => {
      window.location.hash = '#/poster';
    },
  });
}

export function schedulePost(assetIdStr: string, date: string, time: string, platforms: Platform[]) {
  setState((d) => {
    const existing = d.schedule.find((p) => p.assetId === assetIdStr);
    if (existing) Object.assign(existing, { date, time, platforms });
    else d.schedule.push({ id: uid('sch'), assetId: assetIdStr, date, time, platforms });
  });
}

export function unschedule(scheduleId: string) {
  setState((d) => {
    d.schedule = d.schedule.filter((p) => p.id !== scheduleId);
  });
}

export function setAutoSchedule(on: boolean) {
  setState((d) => {
    d.autoSchedule = on;
  });
}

/* ---------------- share kits ---------------- */

export function processClips(sessionId: string) {
  setUi({ regenerating: [...getUi().regenerating, 'clips:' + sessionId] });
  window.setTimeout(() => {
    setState((d) => {
      const se = d.sessions.find((x) => x.id === sessionId)!;
      for (const spId of se.speakerIds) {
        const sp = d.speakers.find((x) => x.id === spId);
        if (!sp || sp.status !== 'submitted') continue;
        d.clips = d.clips.filter((c) => !(c.sessionId === sessionId && c.speakerId === spId));
        d.clips.push(...makeClips(sessionId, spId));
      }
      if (!d.clipsProcessed.includes(sessionId)) d.clipsProcessed.push(sessionId);
    });
    setUi({ regenerating: getUi().regenerating.filter((x) => x !== 'clips:' + sessionId) });
    toast('Clips cut and grouped per speaker.', 'ok');
  }, 1300);
}

export function sendKitLinks(speakerIds: string[]) {
  setState((d) => {
    for (const id of speakerIds) if (!d.kitLinksSent.includes(id)) d.kitLinksSent.push(id);
  });
  toast(`Private share-kit link sent to ${speakerIds.length} speaker${speakerIds.length > 1 ? 's' : ''} (mock email).`, 'ok');
}

export type { AssetView };

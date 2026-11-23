import type { Clip } from '../types';

/** Session ids whose recordings have already been cut into clips at seed time. */
export const SEED_PROCESSED_SESSIONS = ['ibw-101', 'ibw-102', 'ibw-201', 'iif-102', 'faf-101'];

/** Sessions whose recordings exist but have not been cut yet. */
export const VIDEO_RECEIVED = ['ibw-103', 'ibw-202', 'ibw-301', 'iif-101', 'faf-102'];

const CLIP_TITLES = [
  'Best moment',
  'Opening remarks',
  'Key answer',
  'Quote card clip',
  'Full talk (speaker cut)',
];

function hash(s: string) {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return h >>> 0;
}

/** Deterministic mock clips for one speaker in one session. */
export function makeClips(sessionId: string, speakerId: string): Clip[] {
  const h = hash(sessionId + speakerId);
  const count = 2 + (h % 3);
  const out: Clip[] = [];
  for (let i = 0; i < count; i++) {
    const hh = hash(sessionId + speakerId + i);
    const isFull = i === count - 1;
    out.push({
      id: `clip-${sessionId}-${speakerId}-${i}`,
      sessionId,
      speakerId,
      title: isFull ? CLIP_TITLES[4] : CLIP_TITLES[(hh >>> 3) % 4],
      durationSec: isFull ? 900 + (hh % 1200) : 25 + (hh % 70),
      thumbHue: hh % 360,
    });
  }
  return out;
}

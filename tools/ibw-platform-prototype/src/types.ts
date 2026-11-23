export type EventId = 'IBW' | 'IIF' | 'FAF';

export type Role =
  | 'speaker'
  | 'sponsor'
  | 'sponsorship'
  | 'programming'
  | 'design'
  | 'operations'
  | 'leadership';

export type Tier = 'Title' | 'Platinum' | 'Gold' | 'Silver';

export interface EventInfo {
  id: EventId;
  name: string;
  fullName: string;
  city: string;
  venue: string;
  dates: string;
  /** ISO dates the event runs on (day 1, day 2, ...) */
  days: string[];
  accent: string;
  bg: string;
  ink: string;
  displayFont: string;
  tagline: string;
  typeNote: string;
}

export interface PhotoCheck {
  id: string;
  level: 'ok' | 'warn' | 'error';
  label: string;
  detail: string;
}

/** Stored image (photo or logo). Never deleted, so old asset versions still render. */
export interface StoredImage {
  id: string;
  src: string;
  width: number;
  height: number;
  kind: 'avatar' | 'photo' | 'vector' | 'raster';
  checks?: PhotoCheck[];
  fileName?: string;
}

export interface Speaker {
  id: string;
  name: string;
  title: string;
  company: string;
  bio: string;
  email: string;
  phone: string;
  eventIds: EventId[];
  photoId: string | null;
  /** Status in the speaker journey */
  status: 'invited' | 'confirmed' | 'submitted';
  nameConfirmed: boolean;
  shareToken: string;
}

export interface Session {
  id: string;
  eventId: EventId;
  title: string;
  day: number;
  start: string;
  end: string;
  stage: string;
  speakerIds: string[];
}

export interface Sponsor {
  id: string;
  name: string;
  tier: Tier;
  eventIds: EventId[];
  logoLightId: string | null;
  logoDarkId: string | null;
  guidelinesFile: string | null;
  contactName: string;
  contactEmail: string;
}

export interface Partner {
  id: string;
  name: string;
  kind: 'Media' | 'Community' | 'Ecosystem';
  eventId: EventId;
}

export type EntityType = 'speaker' | 'session' | 'sponsor' | 'partner';

export interface EntityChange {
  type: EntityType;
  id: string;
  before: unknown | null;
  after: unknown | null;
}

export interface ChangeEntry {
  id: string;
  at: number;
  by: string;
  role: Role;
  summary: string;
  changes: EntityChange[];
  undoneBy?: string;
  isUndo?: boolean;
}

export type AssetKind =
  | 'speaker-post-portrait'
  | 'speaker-post-square'
  | 'speaker-card'
  | 'session-wall'
  | 'sponsor-post'
  | 'sponsor-wall';

export type VersionStatus = 'in_review' | 'approved' | 'changes_requested' | 'superseded';

export interface AssetVersion {
  v: number;
  createdAt: number;
  createdBy: string;
  reason: string;
  hash: string;
  data: RenderData;
  status: VersionStatus;
  reviewedBy?: string;
  reviewedAt?: number;
  note?: string;
}

export interface AssetRecord {
  id: string;
  kind: AssetKind;
  eventId: EventId;
  refId: string;
  approver: string; // team member id
  versions: AssetVersion[];
  /** highest version number Operations has downloaded */
  downloadedV?: number;
}

export interface ScheduledPost {
  id: string;
  assetId: string;
  date: string; // ISO date
  time: string; // HH:MM
  platforms: Platform[];
}

export type Platform = 'X' | 'LinkedIn' | 'Instagram';

export interface Clip {
  id: string;
  sessionId: string;
  speakerId: string;
  title: string;
  durationSec: number;
  thumbHue: number;
}

export interface TeamMember {
  id: string;
  name: string;
  role: Role;
}

/* ---------- render data (snapshots stored with each version) ---------- */

export interface SpeakerRender {
  t: 'speaker';
  eventId: EventId;
  name: string;
  title: string;
  company: string;
  photoId: string | null;
}

export interface WallSpeaker {
  id: string;
  name: string;
  title: string;
  company: string;
  photoId: string | null;
}

export interface WallRender {
  t: 'wall';
  eventId: EventId;
  sessionId: string;
  title: string;
  dayLabel: string;
  time: string;
  stage: string;
  speakers: WallSpeaker[];
  presentedBy: { name: string; logoId: string | null } | null;
}

export interface SponsorPostRender {
  t: 'sponsor-post';
  eventId: EventId;
  name: string;
  tier: Tier;
  logoId: string | null;
}

export interface SponsorWallRender {
  t: 'sponsor-wall';
  eventId: EventId;
  tiers: { tier: Tier; sponsors: { name: string; logoId: string | null }[] }[];
}

export type RenderData = SpeakerRender | WallRender | SponsorPostRender | SponsorWallRender;

export type AssetState = 'not_generated' | 'needs_regen' | 'in_review' | 'approved' | 'changes_requested';

export interface AppState {
  version: number;
  role: Role;
  actingSpeakerId: string;
  actingSponsorId: string;
  speakers: Speaker[];
  sessions: Session[];
  sponsors: Sponsor[];
  partners: Partner[];
  images: Record<string, StoredImage>;
  history: ChangeEntry[];
  assets: Record<string, AssetRecord>;
  schedule: ScheduledPost[];
  autoSchedule: boolean;
  clips: Clip[];
  clipsProcessed: string[]; // session ids whose video was cut into clips
  kitLinksSent: string[]; // speaker ids
}

import type { Partner, Sponsor, Tier } from '../types';

/** All companies are fictional. Logos are generated wordmarks (see lib/logo.ts). */
export const SEED_SPONSORS: Sponsor[] = [
  { id: 'so-veridian', name: 'Veridian Chain', tier: 'Title', eventIds: ['IBW'], logoLightId: 'logo:so-veridian:light', logoDarkId: 'logo:so-veridian:dark', guidelinesFile: 'veridian-brand-2027.pdf', contactName: 'Isha Kapoor', contactEmail: 'isha@veridianchain.example' },
  { id: 'so-kestrel', name: 'Kestrelpay', tier: 'Platinum', eventIds: ['IBW'], logoLightId: 'logo:so-kestrel:light', logoDarkId: 'logo:so-kestrel:dark', guidelinesFile: null, contactName: 'Marco Bellini', contactEmail: 'marco@kestrelpay.example' },
  { id: 'so-halcyon', name: 'Halcyon Custody', tier: 'Platinum', eventIds: ['IBW', 'IIF'], logoLightId: 'logo:so-halcyon:light', logoDarkId: 'logo:so-halcyon:dark', guidelinesFile: 'halcyon-guidelines.pdf', contactName: 'Ruth Adeyemi', contactEmail: 'ruth@halcyoncustody.example' },
  { id: 'so-larkspur', name: 'Larkspur Labs', tier: 'Gold', eventIds: ['IBW'], logoLightId: 'logo:so-larkspur:light', logoDarkId: 'logo:so-larkspur:dark', guidelinesFile: null, contactName: 'Jonah Weiss', contactEmail: 'jonah@larkspur.example' },
  { id: 'so-bramble', name: 'Bramble Exchange', tier: 'Gold', eventIds: ['IBW'], logoLightId: null, logoDarkId: null, guidelinesFile: null, contactName: 'Tara Singh', contactEmail: 'tara@bramble.example' },
  { id: 'so-tidewell', name: 'Tidewell', tier: 'Silver', eventIds: ['IBW'], logoLightId: 'logo:so-tidewell:light', logoDarkId: 'logo:so-tidewell:dark', guidelinesFile: null, contactName: 'Omar Haddad', contactEmail: 'omar@tidewell.example' },
  { id: 'so-stillwater', name: 'Stillwater Custodial', tier: 'Title', eventIds: ['IIF'], logoLightId: 'logo:so-stillwater:light', logoDarkId: 'logo:so-stillwater:dark', guidelinesFile: 'stillwater-brand.pdf', contactName: 'Greta Holm', contactEmail: 'greta@stillwater.example' },
  { id: 'so-lumen', name: 'Lumen Fold', tier: 'Title', eventIds: ['FAF'], logoLightId: 'logo:so-lumen:light', logoDarkId: 'logo:so-lumen:dark', guidelinesFile: null, contactName: 'Paolo Ruiz', contactEmail: 'paolo@lumenfold.example' },
  { id: 'so-zephyr', name: 'Zephyr Rails', tier: 'Platinum', eventIds: ['FAF'], logoLightId: 'logo:so-zephyr:light', logoDarkId: 'logo:so-zephyr:dark', guidelinesFile: null, contactName: 'Asha Pillai', contactEmail: 'asha@zephyrrails.example' },
];

export const SEED_PARTNERS: Partner[] = [
  { id: 'pa-ledgerline', name: 'Ledgerline Weekly', kind: 'Media', eventId: 'IBW' },
  { id: 'pa-blockhouse', name: 'Blockhouse Collective', kind: 'Community', eventId: 'IBW' },
  { id: 'pa-assetwire', name: 'Assetwire', kind: 'Media', eventId: 'IIF' },
  { id: 'pa-builders', name: 'Builders of Bandra', kind: 'Community', eventId: 'FAF' },
  { id: 'pa-mesa', name: 'Mesa Fintech Guild', kind: 'Ecosystem', eventId: 'FAF' },
];

export const TIERS: Tier[] = ['Title', 'Platinum', 'Gold', 'Silver'];

export interface Deliverable {
  key: string;
  label: string;
  /** asset kind this deliverable is generated as, if the prototype renders it */
  assetKind?: 'sponsor-post' | 'sponsor-wall' | 'session-wall';
  format: string;
}

export const TIER_DELIVERABLES: Record<Tier, Deliverable[]> = {
  Title: [
    { key: 'wall', label: 'Logo on sponsor wall (hero row)', assetKind: 'sponsor-wall', format: 'LED 4608×1536' },
    { key: 'session', label: '“Presented by” on every session wall', assetKind: 'session-wall', format: 'LED 4608×1536' },
    { key: 'post', label: 'Welcome post', assetKind: 'sponsor-post', format: 'Social 1080×1080' },
    { key: 'reel', label: 'LED sponsor reel, 30s', format: 'LED 4608×1536 video' },
    { key: 'print', label: 'Print backdrop + lanyard', format: 'Print, 300 dpi' },
  ],
  Platinum: [
    { key: 'wall', label: 'Logo on sponsor wall', assetKind: 'sponsor-wall', format: 'LED 4608×1536' },
    { key: 'post', label: 'Welcome post', assetKind: 'sponsor-post', format: 'Social 1080×1080' },
    { key: 'reel', label: 'LED sponsor reel, 15s', format: 'LED 4608×1536 video' },
    { key: 'print', label: 'Print backdrop', format: 'Print, 300 dpi' },
  ],
  Gold: [
    { key: 'wall', label: 'Logo on sponsor wall', assetKind: 'sponsor-wall', format: 'LED 4608×1536' },
    { key: 'post', label: 'Welcome post', assetKind: 'sponsor-post', format: 'Social 1080×1080' },
    { key: 'print', label: 'Print listing', format: 'Print, 300 dpi' },
  ],
  Silver: [
    { key: 'wall', label: 'Logo on sponsor wall', assetKind: 'sponsor-wall', format: 'LED 4608×1536' },
    { key: 'post', label: 'Welcome post', assetKind: 'sponsor-post', format: 'Social 1080×1080' },
  ],
};

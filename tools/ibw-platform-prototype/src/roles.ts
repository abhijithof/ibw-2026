import type { AppState, Role } from './types';
import { TEAM } from './mock/team';

export type RouteId = 'dashboard' | 'data' | 'speaker' | 'sponsor' | 'assets' | 'review' | 'poster' | 'kits';

const TEAM_ROLES: Role[] = ['sponsorship', 'programming', 'design', 'operations', 'leadership'];

export const NAV: { id: RouteId; label: string; hint: string; roles: Role[] }[] = [
  { id: 'dashboard', label: 'Dashboard', hint: 'What is ready, waiting, changed', roles: TEAM_ROLES },
  { id: 'data', label: 'Shared data', hint: 'Events, speakers, sessions, sponsors', roles: TEAM_ROLES },
  { id: 'speaker', label: 'Speaker portal', hint: 'Your details and photo', roles: ['speaker'] },
  { id: 'sponsor', label: 'Sponsor portal', hint: 'Logos, tiers, deliverables', roles: ['sponsor', 'sponsorship'] },
  { id: 'assets', label: 'Assets', hint: 'Generated posts, cards, walls', roles: ['programming', 'design', 'operations', 'sponsorship', 'leadership'] },
  { id: 'review', label: 'Review queue', hint: 'Named approval, before/after', roles: ['design', 'leadership', 'programming', 'sponsorship', 'operations'] },
  { id: 'poster', label: 'Auto-poster', hint: 'Scheduled posts (mock)', roles: ['design', 'leadership'] },
  { id: 'kits', label: 'Share kits', hint: 'Clips for speakers', roles: ['design', 'speaker'] },
];

export function allowedRoutes(role: Role): RouteId[] {
  return NAV.filter((n) => n.roles.includes(role)).map((n) => n.id);
}

export function homeRoute(role: Role): RouteId {
  if (role === 'speaker') return 'speaker';
  if (role === 'sponsor' || role === 'sponsorship') return 'sponsor';
  if (role === 'programming') return 'data';
  if (role === 'design') return 'review';
  if (role === 'operations') return 'assets';
  return 'dashboard';
}

export const can = {
  editAgenda: (r: Role) => r === 'programming',
  editSponsors: (r: Role) => r === 'sponsorship',
  regenerate: (r: Role) => r === 'design' || r === 'programming',
  download: (r: Role) => r === 'operations' || r === 'design',
  schedule: (r: Role) => r === 'design',
  seeContacts: (r: Role) => TEAM_ROLES.includes(r),
  manageKits: (r: Role) => r === 'design',
  reassignApprover: (r: Role) => r === 'design' || r === 'leadership',
  /** owner role of each entity type may undo its changes */
  undo: (r: Role, entityType: string, entryRole: Role) =>
    (entityType === 'session' && r === 'programming') ||
    ((entityType === 'sponsor' || entityType === 'partner') && r === 'sponsorship') ||
    (entityType === 'speaker' && (r === 'programming' || entryRole === r)),
};

export function teamMemberFor(role: Role) {
  return TEAM.find((t) => t.role === role);
}

/** Display name of whoever is acting in the current role. */
export function actorName(state: AppState): string {
  if (state.role === 'speaker') return state.speakers.find((s) => s.id === state.actingSpeakerId)?.name ?? 'Speaker';
  if (state.role === 'sponsor') {
    const so = state.sponsors.find((s) => s.id === state.actingSponsorId);
    return so ? `${so.contactName} (${so.name})` : 'Sponsor';
  }
  return teamMemberFor(state.role)?.name ?? 'Team';
}

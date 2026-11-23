import type { Role, TeamMember } from '../types';

/** Fictional team members. One named person per team role. */
export const TEAM: TeamMember[] = [
  { id: 'tm-ananya', name: 'Ananya Rao', role: 'design' },
  { id: 'tm-farah', name: 'Farah Qureshi', role: 'leadership' },
  { id: 'tm-kabir', name: 'Kabir Sethi', role: 'programming' },
  { id: 'tm-dev', name: 'Dev Malhotra', role: 'operations' },
  { id: 'tm-nikhil', name: 'Nikhil Bose', role: 'sponsorship' },
];

export const TEAM_BY_ID: Record<string, TeamMember> = Object.fromEntries(TEAM.map((t) => [t.id, t]));

export const ROLE_LABEL: Record<Role, string> = {
  speaker: 'Speaker',
  sponsor: 'Sponsor',
  sponsorship: 'Sponsorship team',
  programming: 'Programming',
  design: 'Design & marketing',
  operations: 'Operations',
  leadership: 'Leadership',
};

export const ROLE_ORDER: Role[] = [
  'speaker',
  'sponsor',
  'sponsorship',
  'programming',
  'design',
  'operations',
  'leadership',
];

export const APPROVER_IDS = ['tm-ananya', 'tm-farah'];

import type { EventId, EventInfo } from '../types';

export const EVENTS: EventInfo[] = [
  {
    id: 'IBW',
    name: 'IBW',
    fullName: 'IBW 2027 · Main conference',
    city: 'Mumbai',
    venue: 'Harbourline Convention Centre',
    dates: '2–4 Dec 2027',
    days: ['2027-12-02', '2027-12-03', '2027-12-04'],
    accent: '#F2A33A',
    bg: '#17110C',
    ink: '#F7EEE3',
    displayFont: "'Fraunces Variable', Georgia, serif",
    tagline: 'The main conference',
    typeNote: 'Fraunces serif, warm saffron, full-colour photo in a framed rectangle',
  },
  {
    id: 'IIF',
    name: 'IIF',
    fullName: 'IIF 2027 · Institutional Forum',
    city: 'Mumbai',
    venue: 'Harbourline, Hall 2',
    dates: '1 Dec 2027',
    days: ['2027-12-01'],
    accent: '#63C7D0',
    bg: '#0B1A2B',
    ink: '#E8F1F7',
    displayFont: "'Oswald Variable', 'Arial Narrow', sans-serif",
    tagline: 'Institutional Forum',
    typeNote: 'Oswald condensed caps, navy + teal, duotone photo on a grid',
  },
  {
    id: 'FAF',
    name: 'FAF',
    fullName: 'FAF 2027 · Future Asset Forum',
    city: 'Mumbai',
    venue: 'Harbourline, Studio Deck',
    dates: '5 Dec 2027',
    days: ['2027-12-05'],
    accent: '#C8F25A',
    bg: '#0B0B0C',
    ink: '#F2F2EE',
    displayFont: "'Space Grotesk Variable', 'Helvetica Neue', sans-serif",
    tagline: 'Future Asset Forum',
    typeNote: 'Space Grotesk + mono labels, lime on black, circular photo',
  },
];

export const EVENT_BY_ID: Record<EventId, EventInfo> = Object.fromEntries(
  EVENTS.map((e) => [e.id, e]),
) as Record<EventId, EventInfo>;

export const EVENT_IDS: EventId[] = ['IBW', 'IIF', 'FAF'];

/** The prototype's fixed "today" for calendar purposes. */
export const DEMO_TODAY = '2027-11-22';

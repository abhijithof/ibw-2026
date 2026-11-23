import { strHash } from './hash';

const SKIN = ['#8d5a3b', '#a86b47', '#c68a62', '#e0b08a', '#6f4430', '#b97d58', '#d9a27a'];
const HAIR = ['#1d1612', '#2b1d16', '#3a2a20', '#55402f', '#141414', '#6b4a2f', '#8a8a86'];
const SHIRT = ['#2f3b4c', '#4a3a33', '#2c4a43', '#5a4d6e', '#384152', '#6a4b3a', '#24323a', '#e9e3d8'];
const BG = [
  ['#c9c2b6', '#9d968b'],
  ['#b7c0c6', '#7f8a92'],
  ['#c7bba7', '#8f8270'],
  ['#bfc4b4', '#858b78'],
  ['#c3b6bd', '#8c7e86'],
];

/**
 * A generated placeholder "portrait" (fictional person). Deterministic per seed.
 * Returns an SVG data URL, 800x1000.
 */
export function avatarSvg(seed: string, withBg = true): string {
  const h = strHash(seed);
  const pick = <T,>(arr: T[], shift: number) => arr[(h >>> shift) % arr.length]!;
  const skin = pick(SKIN, 0);
  const hair = pick(HAIR, 4);
  const shirt = pick(SHIRT, 8);
  const [bg1, bg2] = pick(BG, 12);
  const style = (h >>> 16) % 4;
  const headRx = 118 + ((h >>> 20) % 18);
  const headRy = 150 + ((h >>> 22) % 16);

  let hairBack = '';
  let hairFront = '';
  if (style === 0) {
    hairFront = `<path d="M${400 - headRx - 6} 395 Q400 ${245 - 30} ${400 + headRx + 6} 395 Q${400 + headRx - 10} 300 400 285 Q${400 - headRx + 10} 300 ${400 - headRx - 6} 395Z" fill="${hair}"/>`;
  } else if (style === 1) {
    hairBack = `<path d="M${400 - headRx - 30} 380 Q400 170 ${400 + headRx + 30} 380 L${400 + headRx + 40} 700 L${400 - headRx - 40} 700Z" fill="${hair}"/>`;
    hairFront = `<path d="M${400 - headRx - 4} 410 Q${400 - 40} 250 ${400 + headRx + 4} 400 Q${400 + 30} 300 ${400 - headRx - 4} 410Z" fill="${hair}"/>`;
  } else if (style === 2) {
    hairBack = `<circle cx="400" cy="235" r="70" fill="${hair}"/>`;
    hairFront = `<path d="M${400 - headRx - 2} 400 Q400 230 ${400 + headRx + 2} 400 Q400 300 ${400 - headRx - 2} 400Z" fill="${hair}"/>`;
  } else {
    hairFront = `<path d="M${400 - headRx + 4} 360 Q400 250 ${400 + headRx - 4} 360 Q400 320 ${400 - headRx + 4} 360Z" fill="${hair}" opacity="0.85"/>`;
  }

  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 1000" width="800" height="1000">
<defs>
<linearGradient id="b" x1="0" y1="0" x2="0.4" y2="1"><stop offset="0" stop-color="${bg1}"/><stop offset="1" stop-color="${bg2}"/></linearGradient>
<radialGradient id="f" cx="0.42" cy="0.38" r="0.7"><stop offset="0" stop-color="#ffffff" stop-opacity="0.22"/><stop offset="1" stop-color="#000000" stop-opacity="0.12"/></radialGradient>
<linearGradient id="s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${shirt}"/><stop offset="1" stop-color="#000" stop-opacity="0.35"/></linearGradient>
</defs>
${withBg ? '<rect width="800" height="1000" fill="url(#b)"/>' : ''}
${hairBack}
<path d="M110 1000 Q130 760 300 715 L500 715 Q670 760 690 1000Z" fill="${shirt}"/>
<path d="M110 1000 Q130 760 300 715 L500 715 Q670 760 690 1000Z" fill="url(#s)" opacity="0.5"/>
<rect x="350" y="560" width="100" height="180" rx="40" fill="${skin}"/>
<path d="M330 715 L400 800 L470 715Z" fill="#000" opacity="0.15"/>
<ellipse cx="400" cy="440" rx="${headRx}" ry="${headRy}" fill="${skin}"/>
<ellipse cx="400" cy="440" rx="${headRx}" ry="${headRy}" fill="url(#f)"/>
${hairFront}
</svg>`;
  return 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
}

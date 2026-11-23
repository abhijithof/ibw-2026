import { strHash } from './hash';

const MARK_COLORS = ['#3B7BF6', '#E2574C', '#2BAE8C', '#8A5CF6', '#E8A23A', '#1FA5C9', '#D9487D'];

function escapeXml(s: string) {
  return s.replace(/[<>&"']/g, (c) => ({ '<': '&lt;', '>': '&gt;', '&': '&amp;', '"': '&quot;', "'": '&apos;' })[c]!);
}

/**
 * Generated fictional wordmark logo. variant 'light' = dark ink for light backgrounds,
 * 'dark' = white ink for dark backgrounds. Returns SVG source.
 */
export function logoSvgSource(name: string, variant: 'light' | 'dark'): string {
  const h = strHash(name);
  const color = MARK_COLORS[h % MARK_COLORS.length]!;
  const ink = variant === 'light' ? '#16181c' : '#ffffff';
  const shape = (h >>> 5) % 4;
  const w = 120 + name.length * 34;
  let mark = '';
  if (shape === 0) mark = `<circle cx="60" cy="60" r="40" fill="${color}"/><circle cx="60" cy="60" r="16" fill="${variant === 'light' ? '#fff' : '#111'}"/>`;
  else if (shape === 1) mark = `<path d="M60 18 L102 96 L18 96Z" fill="${color}"/>`;
  else if (shape === 2) mark = `<rect x="22" y="22" width="76" height="76" rx="18" fill="${color}"/><rect x="46" y="46" width="28" height="28" rx="6" fill="${variant === 'light' ? '#fff' : '#111'}"/>`;
  else mark = `<path d="M60 16 L100 60 L60 104 L20 60Z" fill="${color}"/>`;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} 120" width="${w}" height="120">${mark}<text x="122" y="78" font-family="Helvetica, Arial, sans-serif" font-size="50" font-weight="700" letter-spacing="-1" fill="${ink}">${escapeXml(name)}</text></svg>`;
}

export function svgToDataUrl(svg: string): string {
  return 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
}

export function logoDataUrl(name: string, variant: 'light' | 'dark'): { src: string; width: number; height: number } {
  const w = 120 + name.length * 34;
  return { src: svgToDataUrl(logoSvgSource(name, variant)), width: w, height: 120 };
}

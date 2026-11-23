import type { PhotoCheck } from '../types';

export interface AnalyzedImage {
  /** downscaled copy to store (max 900px), JPEG or original SVG */
  src: string;
  width: number;
  height: number;
  checks: PhotoCheck[];
  isVector: boolean;
}

function loadImage(src: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error('Could not read that image file.'));
    img.src = src;
  });
}

export function readFileAsDataUrl(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const r = new FileReader();
    r.onload = () => resolve(String(r.result));
    r.onerror = () => reject(new Error('Could not read file'));
    r.readAsDataURL(file);
  });
}

function downscale(img: HTMLImageElement, max: number, mime: 'image/jpeg' | 'image/png' = 'image/jpeg'): string {
  const scale = Math.min(1, max / Math.max(img.naturalWidth, img.naturalHeight));
  const w = Math.round(img.naturalWidth * scale);
  const h = Math.round(img.naturalHeight * scale);
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const ctx = c.getContext('2d')!;
  ctx.drawImage(img, 0, 0, w, h);
  return mime === 'image/png' ? c.toDataURL('image/png') : c.toDataURL('image/jpeg', 0.86);
}

interface PixelStats {
  meanSat: number;
  topColorShare: number;
  sharpness: number;
}

function pixelStats(img: HTMLImageElement): PixelStats {
  const S = 160;
  const c = document.createElement('canvas');
  const ratio = img.naturalWidth / img.naturalHeight;
  c.width = ratio >= 1 ? S : Math.round(S * ratio);
  c.height = ratio >= 1 ? Math.round(S / ratio) : S;
  const ctx = c.getContext('2d', { willReadFrequently: true })!;
  ctx.drawImage(img, 0, 0, c.width, c.height);
  const { data, width, height } = ctx.getImageData(0, 0, c.width, c.height);
  let satSum = 0;
  const buckets = new Map<number, number>();
  const gray = new Float32Array(width * height);
  for (let i = 0, p = 0; i < data.length; i += 4, p++) {
    const r = data[i]!, g = data[i + 1]!, b = data[i + 2]!;
    const mx = Math.max(r, g, b), mn = Math.min(r, g, b);
    satSum += mx === 0 ? 0 : (mx - mn) / mx;
    const key = ((r >> 4) << 8) | ((g >> 4) << 4) | (b >> 4);
    buckets.set(key, (buckets.get(key) ?? 0) + 1);
    gray[p] = 0.299 * r + 0.587 * g + 0.114 * b;
  }
  const n = width * height;
  const top = [...buckets.values()].sort((a, b) => b - a).slice(0, 6).reduce((a, b) => a + b, 0);
  // Laplacian variance as a rough sharpness measure
  let sum = 0, sumSq = 0, cnt = 0;
  for (let y = 1; y < height - 1; y++) {
    for (let x = 1; x < width - 1; x++) {
      const i = y * width + x;
      const lap = 4 * gray[i]! - gray[i - 1]! - gray[i + 1]! - gray[i - width]! - gray[i + width]!;
      sum += lap;
      sumSq += lap * lap;
      cnt++;
    }
  }
  const mean = sum / cnt;
  return { meanSat: satSum / n, topColorShare: top / n, sharpness: sumSq / cnt - mean * mean };
}

/** Real checks run in the browser on the uploaded (or sample) photo. */
export async function analyzePhoto(src: string): Promise<AnalyzedImage> {
  const img = await loadImage(src);
  const w = img.naturalWidth;
  const h = img.naturalHeight;
  const checks: PhotoCheck[] = [];
  const short = Math.min(w, h);
  if (short < 800) {
    checks.push({ id: 'size', level: 'error', label: 'Too small', detail: `${w}×${h}px. LED walls need at least 1000px on the short side.` });
  } else if (short < 1000) {
    checks.push({ id: 'size', level: 'warn', label: 'A little small', detail: `${w}×${h}px. Works for social, may look soft on LED.` });
  } else {
    checks.push({ id: 'size', level: 'ok', label: 'Size', detail: `${w}×${h}px, good for LED and print.` });
  }
  const st = pixelStats(img);
  const bw = st.meanSat < 0.05;
  if (bw) {
    checks.push({ id: 'bw', level: 'warn', label: 'Black and white', detail: 'Cards use colour photos. Please send a colour version.' });
  } else {
    checks.push({ id: 'bw', level: 'ok', label: 'Colour', detail: 'Colour photo.' });
  }
  // grey images collapse into few colour buckets, so only judge colour images here
  const illustration = !bw && st.topColorShare > 0.55;
  if (illustration) {
    checks.push({ id: 'illus', level: 'warn', label: 'Looks like an illustration', detail: 'Large flat colour areas. We need a real photo of you.' });
  } else {
    checks.push({ id: 'illus', level: 'ok', label: 'Photo', detail: 'Looks like a photograph.' });
  }
  if (!illustration) {
    if (st.sharpness < 12) {
      checks.push({ id: 'sharp', level: 'warn', label: 'Looks blurry', detail: 'Low detail. A sharper photo will print better.' });
    } else {
      checks.push({ id: 'sharp', level: 'ok', label: 'Sharpness', detail: 'Sharp enough.' });
    }
  }
  checks.push({ id: 'face', level: 'ok', label: 'Same person?', detail: 'A team member confirms the face matches during review.' });
  return { src: downscale(img, 900), width: w, height: h, checks, isVector: false };
}

/** Logo checks: vector preferred, raster needs ≥1000px wide. */
export async function analyzeLogo(src: string, fileName: string): Promise<AnalyzedImage> {
  const isVector = fileName.toLowerCase().endsWith('.svg') || src.startsWith('data:image/svg');
  const img = await loadImage(src);
  const w = img.naturalWidth || 600;
  const h = img.naturalHeight || 200;
  const checks: PhotoCheck[] = [];
  if (isVector) {
    checks.push({ id: 'vec', level: 'ok', label: 'Vector', detail: 'SVG, scales cleanly to LED and print.' });
    return { src, width: w, height: h, checks, isVector };
  }
  if (w < 1000) {
    checks.push({ id: 'vec', level: 'error', label: 'Low resolution', detail: `${w}px wide. Please upload SVG/PDF, or PNG at least 2000px wide.` });
  } else if (w < 2000) {
    checks.push({ id: 'vec', level: 'warn', label: 'Raster logo', detail: `${w}px wide. Fine for social; vector preferred for LED/print.` });
  } else {
    checks.push({ id: 'vec', level: 'ok', label: 'High-res raster', detail: `${w}px wide.` });
  }
  return { src: downscale(img, 1000, 'image/png'), width: w, height: h, checks, isVector };
}

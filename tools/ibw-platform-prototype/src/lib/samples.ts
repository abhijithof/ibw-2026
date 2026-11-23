import { avatarSvg } from './avatar';
import { logoSvgSource, svgToDataUrl } from './logo';

/**
 * Sample files for presenting without real files at hand.
 * They are drawn on a canvas and then run through the same real checks as uploads.
 */
export type PhotoSample = 'good' | 'small' | 'bw' | 'illustration';

function loadImage(src: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error('sample failed'));
    img.src = src;
  });
}

function seededRandom(seed: number) {
  let s = seed || 1;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

async function drawPhoto(seed: string, w: number, h: number, gray: boolean): Promise<string> {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const ctx = c.getContext('2d')!;
  const rnd = seededRandom(seed.length * 977 + w);
  // soft bokeh background
  const g = ctx.createLinearGradient(0, 0, w * 0.4, h);
  g.addColorStop(0, '#9fb3b8');
  g.addColorStop(1, '#4d5a5e');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, w, h);
  ctx.filter = `blur(${Math.round(w / 60)}px)`;
  for (let i = 0; i < 14; i++) {
    ctx.fillStyle = `hsla(${30 + rnd() * 60}, 60%, ${55 + rnd() * 30}%, ${0.25 + rnd() * 0.35})`;
    ctx.beginPath();
    ctx.arc(rnd() * w, rnd() * h * 0.6, (0.04 + rnd() * 0.08) * w, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.filter = 'none';
  // person
  const person = await loadImage(avatarSvg(seed + '-photo', false));
  ctx.drawImage(person, 0, 0, w, h);
  // studio light
  const light = ctx.createRadialGradient(w * 0.35, h * 0.3, w * 0.05, w * 0.5, h * 0.5, w * 0.9);
  light.addColorStop(0, 'rgba(255,240,220,0.25)');
  light.addColorStop(1, 'rgba(0,0,0,0.25)');
  ctx.fillStyle = light;
  ctx.fillRect(0, 0, w, h);
  // coarse grain that survives downscaling
  const n = document.createElement('canvas');
  n.width = 240;
  n.height = 300;
  const nctx = n.getContext('2d')!;
  const nd = nctx.createImageData(n.width, n.height);
  for (let i = 0; i < nd.data.length; i += 4) {
    const v = Math.floor(rnd() * 255);
    nd.data[i] = v;
    nd.data[i + 1] = v;
    nd.data[i + 2] = v;
    nd.data[i + 3] = 255;
  }
  nctx.putImageData(nd, 0, 0);
  ctx.globalAlpha = 0.14;
  ctx.globalCompositeOperation = 'overlay';
  ctx.drawImage(n, 0, 0, w, h);
  ctx.globalAlpha = 1;
  ctx.globalCompositeOperation = 'source-over';
  if (gray) {
    const d = ctx.getImageData(0, 0, w, h);
    for (let i = 0; i < d.data.length; i += 4) {
      const v = 0.299 * d.data[i]! + 0.587 * d.data[i + 1]! + 0.114 * d.data[i + 2]!;
      d.data[i] = d.data[i + 1] = d.data[i + 2] = v;
    }
    ctx.putImageData(d, 0, 0);
  }
  return c.toDataURL('image/jpeg', 0.9);
}

function drawIllustration(w: number, h: number): string {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const ctx = c.getContext('2d')!;
  ctx.fillStyle = '#f4c95d';
  ctx.fillRect(0, 0, w, h);
  ctx.fillStyle = '#2d6a8f';
  ctx.beginPath();
  ctx.ellipse(w / 2, h * 1.02, w * 0.42, h * 0.32, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = '#e8a87c';
  ctx.beginPath();
  ctx.ellipse(w / 2, h * 0.44, w * 0.17, h * 0.17, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = '#3b2a20';
  ctx.beginPath();
  ctx.ellipse(w / 2, h * 0.34, w * 0.18, h * 0.09, 0, Math.PI, Math.PI * 2);
  ctx.fill();
  return c.toDataURL('image/png');
}

export async function makePhotoSample(kind: PhotoSample, seed: string): Promise<{ src: string; fileName: string }> {
  switch (kind) {
    case 'good':
      return { src: await drawPhoto(seed, 1600, 2000, false), fileName: 'headshot-studio.jpg' };
    case 'small':
      return { src: await drawPhoto(seed, 420, 525, false), fileName: 'linkedin-crop.jpg' };
    case 'bw':
      return { src: await drawPhoto(seed, 1600, 2000, true), fileName: 'headshot-bw.jpg' };
    case 'illustration':
      return { src: drawIllustration(1400, 1750), fileName: 'avatar-cartoon.png' };
  }
}

export type LogoSample = 'vector-light' | 'vector-dark' | 'lowres';

export async function makeLogoSample(kind: LogoSample, name: string): Promise<{ src: string; fileName: string }> {
  const slug = name.toLowerCase().replace(/[^a-z0-9]+/g, '-');
  if (kind === 'vector-light') return { src: svgToDataUrl(logoSvgSource(name, 'light')), fileName: `${slug}-logo-light.svg` };
  if (kind === 'vector-dark') return { src: svgToDataUrl(logoSvgSource(name, 'dark')), fileName: `${slug}-logo-dark.svg` };
  const img = await loadImage(svgToDataUrl(logoSvgSource(name, 'dark')));
  const c = document.createElement('canvas');
  c.width = 600;
  c.height = Math.round((600 * img.naturalHeight) / img.naturalWidth);
  c.getContext('2d')!.drawImage(img, 0, 0, c.width, c.height);
  return { src: c.toDataURL('image/png'), fileName: `${slug}-logo-from-chat.png` };
}

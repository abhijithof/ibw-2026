import { createElement } from 'react';
import { createRoot } from 'react-dom/client';
import { flushSync } from 'react-dom';
import { toPng } from 'html-to-image';
import type { AssetKind, RenderData, StoredImage } from '../types';
import { AssetNative } from '../components/AssetRender';
import { KIND_META } from './assets';

function waitImages(node: HTMLElement) {
  const imgs = Array.from(node.querySelectorAll('img'));
  return Promise.all(
    imgs.map((img) =>
      img.complete ? Promise.resolve() : new Promise<void>((r) => {
        img.onload = () => r();
        img.onerror = () => r();
      }),
    ),
  );
}

/** Renders the asset off-screen at native size and downloads a PNG. */
export async function downloadAssetPng(kind: AssetKind, data: RenderData, images: Record<string, StoredImage>, fileName: string) {
  const meta = KIND_META[kind];
  const host = document.createElement('div');
  host.style.cssText = `position:fixed;left:-100000px;top:0;width:${meta.w}px;height:${meta.h}px;pointer-events:none;`;
  document.body.appendChild(host);
  const root = createRoot(host);
  try {
    flushSync(() => root.render(createElement(AssetNative, { kind, data, images })));
    const node = host.firstElementChild as HTMLElement;
    await document.fonts.ready;
    await waitImages(node);
    let url: string;
    try {
      url = await toPng(node, { width: meta.w, height: meta.h, pixelRatio: 1 });
    } catch {
      url = await toPng(node, { width: meta.w, height: meta.h, pixelRatio: 1, skipFonts: true });
    }
    const a = document.createElement('a');
    a.href = url;
    a.download = fileName;
    document.body.appendChild(a);
    a.click();
    a.remove();
  } finally {
    root.unmount();
    host.remove();
  }
}

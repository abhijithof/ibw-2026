import { useSyncExternalStore } from 'react';

function current(): string {
  const h = window.location.hash.replace(/^#/, '');
  return h || '/';
}

function subscribe(l: () => void) {
  window.addEventListener('hashchange', l);
  return () => window.removeEventListener('hashchange', l);
}

export function useRoute(): { path: string; parts: string[]; query: URLSearchParams } {
  const raw = useSyncExternalStore(subscribe, current);
  const [path, q = ''] = raw.split('?');
  return { path: path!, parts: path!.split('/').filter(Boolean), query: new URLSearchParams(q) };
}

export function navigate(path: string) {
  window.location.hash = '#' + path;
}

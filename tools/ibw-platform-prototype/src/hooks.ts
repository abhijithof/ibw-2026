import { useEffect, useMemo, useRef, useState } from 'react';

/** Width of an element, kept up to date with ResizeObserver. */
export function useWidth<T extends HTMLElement>(fallback = 700) {
  const ref = useRef<T>(null);
  const [w, setW] = useState(fallback);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const ro = new ResizeObserver(([e]) => setW(Math.floor(e!.contentRect.width)));
    ro.observe(el);
    setW(Math.floor(el.getBoundingClientRect().width));
    return () => ro.disconnect();
  }, []);
  return [ref, w] as const;
}
import { useAppState } from './store/store';
import { buildViews, type AssetView } from './lib/assets';

export function useViews(): AssetView[] {
  const s = useAppState();
  return useMemo(() => buildViews(s), [s.speakers, s.sessions, s.sponsors, s.assets]); // eslint-disable-line react-hooks/exhaustive-deps
}

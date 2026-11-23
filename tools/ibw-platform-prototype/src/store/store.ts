import { useSyncExternalStore } from 'react';
import { produce } from 'immer';
import type { AppState } from '../types';
import { buildSeed, STATE_VERSION } from './seed';

const KEY = 'ibw-team-platform-demo';

function load(): AppState | null {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as AppState;
    if (parsed.version !== STATE_VERSION) return null;
    return parsed;
  } catch {
    return null;
  }
}

let state: AppState = load() ?? buildSeed();
const listeners = new Set<() => void>();
let saveTimer: number | undefined;
let warnedQuota = false;

function save() {
  window.clearTimeout(saveTimer);
  saveTimer = window.setTimeout(() => {
    try {
      localStorage.setItem(KEY, JSON.stringify(state));
    } catch {
      if (!warnedQuota) {
        warnedQuota = true;
        toast('Browser storage is full, so changes stay in memory only. Use “Reset demo data” to clear.', 'warn');
      }
    }
  }, 150);
}

export function getState(): AppState {
  return state;
}

export function setState(recipe: (draft: AppState) => void) {
  state = produce(state, recipe);
  save();
  listeners.forEach((l) => l());
}

export function replaceState(next: AppState) {
  state = next;
  save();
  listeners.forEach((l) => l());
}

function subscribe(l: () => void) {
  listeners.add(l);
  return () => listeners.delete(l);
}

export function useAppState(): AppState {
  return useSyncExternalStore(subscribe, getState);
}

/* ---------------- toasts (not persisted) ---------------- */

export interface Toast {
  id: number;
  text: string;
  tone: 'info' | 'ok' | 'warn';
  action?: { label: string; run: () => void };
}

let toasts: Toast[] = [];
const toastListeners = new Set<() => void>();
let toastSeq = 1;

export function toast(text: string, tone: Toast['tone'] = 'info', action?: Toast['action'], ms = 4200) {
  const t: Toast = { id: toastSeq++, text, tone, action };
  toasts = [...toasts, t].slice(-3);
  toastListeners.forEach((l) => l());
  window.setTimeout(() => dismissToast(t.id), action ? ms * 2.2 : ms);
}

export function dismissToast(id: number) {
  toasts = toasts.filter((t) => t.id !== id);
  toastListeners.forEach((l) => l());
}

export function useToasts(): Toast[] {
  return useSyncExternalStore(
    (l) => {
      toastListeners.add(l);
      return () => toastListeners.delete(l);
    },
    () => toasts,
  );
}

/* ---------------- tiny UI store: route + guide + focus ---------------- */

export interface UiState {
  guideOpen: boolean;
  /** item to pre-select when navigating (asset id, speaker id...) */
  focus: string | null;
  regenerating: string[];
}

let ui: UiState = { guideOpen: readGuidePref(), focus: null, regenerating: [] };
const uiListeners = new Set<() => void>();

function readGuidePref(): boolean {
  try {
    return localStorage.getItem(KEY + ':guide') !== '0';
  } catch {
    return true;
  }
}

export function setUi(patch: Partial<UiState>) {
  ui = { ...ui, ...patch };
  if (patch.guideOpen !== undefined) {
    try {
      localStorage.setItem(KEY + ':guide', patch.guideOpen ? '1' : '0');
    } catch {
      /* ignore */
    }
  }
  uiListeners.forEach((l) => l());
}

export function getUi() {
  return ui;
}

export function useUi(): UiState {
  return useSyncExternalStore(
    (l) => {
      uiListeners.add(l);
      return () => uiListeners.delete(l);
    },
    () => ui,
  );
}

export function resetStorage() {
  try {
    localStorage.removeItem(KEY);
  } catch {
    /* ignore */
  }
}

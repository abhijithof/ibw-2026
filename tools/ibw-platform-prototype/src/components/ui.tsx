import { useEffect, useRef, useState, type ReactNode } from 'react';
import type { AssetState, EventId } from '../types';
import { EVENT_BY_ID } from '../mock/events';
import { Icon } from './Icon';
import { dismissToast, useToasts } from '../store/store';
import { initials } from '../lib/hash';

export function EventTag({ id, size = 'md' }: { id: EventId; size?: 'sm' | 'md' }) {
  return (
    <span className={`evtag evtag-${size}`} style={{ ['--ev' as string]: EVENT_BY_ID[id].accent }}>
      <i />
      {id}
    </span>
  );
}

export const STATUS_LABEL: Record<AssetState, string> = {
  not_generated: 'Not generated',
  needs_regen: 'Needs regeneration',
  in_review: 'In review',
  approved: 'Approved',
  changes_requested: 'Changes requested',
};

export function StatusPill({ status, compact }: { status: AssetState; compact?: boolean }) {
  return (
    <span className={`pill st-${status}`}>
      {status === 'approved' && <Icon name="lock" size={12} />}
      {status === 'needs_regen' && <Icon name="alert" size={12} />}
      {status === 'in_review' && <Icon name="eye" size={12} />}
      {!compact && STATUS_LABEL[status]}
      {compact && STATUS_LABEL[status].split(' ')[0]}
    </span>
  );
}

export function Pill({ tone = 'neutral', children }: { tone?: 'neutral' | 'ok' | 'warn' | 'err' | 'info'; children: ReactNode }) {
  return <span className={`pill tone-${tone}`}>{children}</span>;
}

export function Avatar({ src, name, size = 32 }: { src?: string; name: string; size?: number }) {
  return (
    <span className="avatar" style={{ width: size, height: size, fontSize: size * 0.38 }}>
      {src ? <img src={src} alt="" /> : initials(name)}
    </span>
  );
}

export function Drawer({ open, onClose, title, subtitle, children, width = 560, footer }: {
  open: boolean;
  onClose: () => void;
  title: ReactNode;
  subtitle?: ReactNode;
  children: ReactNode;
  width?: number;
  footer?: ReactNode;
}) {
  useEffect(() => {
    if (!open) return;
    const k = (e: KeyboardEvent) => e.key === 'Escape' && onClose();
    window.addEventListener('keydown', k);
    return () => window.removeEventListener('keydown', k);
  }, [open, onClose]);
  if (!open) return null;
  return (
    <div className="drawer-wrap" onMouseDown={onClose}>
      <aside className="drawer" style={{ width }} onMouseDown={(e) => e.stopPropagation()}>
        <header className="drawer-head">
          <div>
            <h3>{title}</h3>
            {subtitle && <p className="muted">{subtitle}</p>}
          </div>
          <button className="btn ghost icon-only" onClick={onClose} aria-label="Close">
            <Icon name="x" />
          </button>
        </header>
        <div className="drawer-body">{children}</div>
        {footer && <footer className="drawer-foot">{footer}</footer>}
      </aside>
    </div>
  );
}

export function Menu({ trigger, children, align = 'left' }: { trigger: (open: boolean) => ReactNode; children: (close: () => void) => ReactNode; align?: 'left' | 'right' }) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const h = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener('mousedown', h);
    return () => document.removeEventListener('mousedown', h);
  }, [open]);
  return (
    <div className="menu" ref={ref}>
      <div onClick={() => setOpen((o) => !o)}>{trigger(open)}</div>
      {open && <div className={`menu-pop ${align}`}>{children(() => setOpen(false))}</div>}
    </div>
  );
}

export function Toasts() {
  const toasts = useToasts();
  return (
    <div className="toasts">
      {toasts.map((t) => (
        <div key={t.id} className={`toast tone-${t.tone}`}>
          <Icon name={t.tone === 'warn' ? 'alert' : t.tone === 'ok' ? 'check' : 'sparkle'} />
          <span>{t.text}</span>
          {t.action && (
            <button
              className="btn sm"
              onClick={() => {
                t.action!.run();
                dismissToast(t.id);
              }}
            >
              {t.action.label}
            </button>
          )}
          <button className="toast-x" onClick={() => dismissToast(t.id)} aria-label="Dismiss">
            <Icon name="x" size={14} />
          </button>
        </div>
      ))}
    </div>
  );
}

export function Empty({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="empty">
      <div className="empty-title">{title}</div>
      {children && <div className="muted">{children}</div>}
    </div>
  );
}

export function PageHead({ title, sub, actions }: { title: string; sub?: ReactNode; actions?: ReactNode }) {
  return (
    <div className="page-head">
      <div>
        <h1>{title}</h1>
        {sub && <p className="page-sub">{sub}</p>}
      </div>
      {actions && <div className="page-actions">{actions}</div>}
    </div>
  );
}

export function Segmented<T extends string>({ value, options, onChange }: { value: T; options: { value: T; label: ReactNode }[]; onChange: (v: T) => void }) {
  return (
    <div className="seg">
      {options.map((o) => (
        <button key={o.value} className={o.value === value ? 'on' : ''} onClick={() => onChange(o.value)}>
          {o.label}
        </button>
      ))}
    </div>
  );
}

export function ReadOnlyNote({ children }: { children: ReactNode }) {
  return (
    <div className="readonly-note">
      <Icon name="lock" size={14} />
      <span>{children}</span>
    </div>
  );
}

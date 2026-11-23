import { useAppState } from '../store/store';
import { NAV, type RouteId } from '../roles';
import { navigate } from '../router';
import { Icon } from './Icon';
import { useViews } from '../hooks';
import { EVENTS } from '../mock/events';

const ICONS: Record<RouteId, string> = {
  dashboard: 'dashboard',
  data: 'data',
  speaker: 'user',
  sponsor: 'building',
  assets: 'layers',
  review: 'review',
  poster: 'calendar',
  kits: 'film',
};

export function Sidebar({ active }: { active: RouteId }) {
  const s = useAppState();
  const views = useViews();
  const reviewCount = views.filter((v) => v.status === 'in_review').length;
  const regenCount = views.filter((v) => v.status === 'needs_regen').length;
  const items = NAV.filter((n) => n.roles.includes(s.role));
  return (
    <nav className="sidebar">
      <div className="brand">
        <div className="brand-mark">
          {EVENTS.map((e) => (
            <i key={e.id} style={{ background: e.accent }} />
          ))}
        </div>
        <div>
          <div className="brand-name">IBW Team Platform</div>
          <div className="brand-sub">Prototype · mock data</div>
        </div>
      </div>
      <div className="nav">
        {items.map((n) => (
          <button key={n.id} className={`nav-item ${active === n.id ? 'on' : ''}`} onClick={() => navigate('/' + n.id)}>
            <Icon name={ICONS[n.id]} size={17} />
            <span className="nav-label">{n.id === 'kits' && s.role === 'speaker' ? 'My share kit' : n.label}</span>
            {n.id === 'review' && reviewCount > 0 && <span className="nav-count">{reviewCount}</span>}
            {n.id === 'assets' && regenCount > 0 && <span className="nav-count warn">{regenCount}</span>}
          </button>
        ))}
      </div>
      <div className="sidebar-foot">
        <div className="muted small">Events</div>
        {EVENTS.map((e) => (
          <div key={e.id} className="side-event">
            <i style={{ background: e.accent }} />
            <span>
              <b>{e.name}</b> {e.tagline === 'The main conference' ? 'Main conference' : e.tagline}
            </span>
          </div>
        ))}
        <div className="muted small side-note">Nothing here is sent, posted or emailed.</div>
      </div>
    </nav>
  );
}

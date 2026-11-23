import { setUi, useAppState, useUi } from '../store/store';
import { resetDemo, setActingSpeaker, setActingSponsor, setRole } from '../store/actions';
import { ROLE_LABEL, ROLE_ORDER } from '../mock/team';
import { actorName } from '../roles';
import { Icon } from './Icon';
import { Menu } from './ui';
import type { Role } from '../types';

const ROLE_HINT: Record<Role, string> = {
  speaker: 'Own profile, photo and share kit',
  sponsor: 'Own logos, files and deliverables',
  sponsorship: 'Onboard sponsors, set tiers',
  programming: 'Owns the agenda',
  design: 'Generate, review, approve, schedule',
  operations: 'Final LED and print files',
  leadership: 'Status at a glance',
};

export function TopBar() {
  const s = useAppState();
  const ui = useUi();
  return (
    <header className="topbar">
      <div className="topbar-left">
        <span className="muted small">Viewing as</span>
        <Menu
          trigger={(open) => (
            <button className={`role-btn ${open ? 'open' : ''}`}>
              <span className={`role-dot r-${s.role}`} />
              <span>{ROLE_LABEL[s.role]}</span>
              <Icon name="chevron" size={14} />
            </button>
          )}
        >
          {(close) => (
            <div className="role-menu">
              <div className="menu-title">Switch role (no real login)</div>
              {ROLE_ORDER.map((r) => (
                <button
                  key={r}
                  className={`menu-item ${r === s.role ? 'on' : ''}`}
                  onClick={() => {
                    setRole(r);
                    close();
                  }}
                >
                  <span className={`role-dot r-${r}`} />
                  <span className="menu-item-main">
                    <span>{ROLE_LABEL[r]}</span>
                    <span className="muted small">{ROLE_HINT[r]}</span>
                  </span>
                  {r === s.role && <Icon name="check" size={14} />}
                </button>
              ))}
            </div>
          )}
        </Menu>
        {s.role === 'speaker' && (
          <label className="identity">
            <span className="muted small">signed in as</span>
            <select value={s.actingSpeakerId} onChange={(e) => setActingSpeaker(e.target.value)}>
              {s.speakers.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                  {p.status !== 'submitted' ? ' (details pending)' : ''}
                </option>
              ))}
            </select>
          </label>
        )}
        {s.role === 'sponsor' && (
          <label className="identity">
            <span className="muted small">signed in as</span>
            <select value={s.actingSponsorId} onChange={(e) => setActingSponsor(e.target.value)}>
              {s.sponsors.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                  {!p.logoLightId || !p.logoDarkId ? ' (logos pending)' : ''}
                </option>
              ))}
            </select>
          </label>
        )}
        {s.role !== 'speaker' && s.role !== 'sponsor' && <span className="whoami">{actorName(s)}</span>}
      </div>
      <div className="topbar-right">
        <button className={`btn ghost ${ui.guideOpen ? 'active' : ''}`} onClick={() => setUi({ guideOpen: !ui.guideOpen })}>
          <Icon name="book" />
          Demo guide
        </button>
        <button
          className="btn ghost"
          onClick={() => {
            if (window.confirm('Reset all demo data to the starting point? Your clicks so far will be cleared.')) resetDemo();
          }}
        >
          <Icon name="reset" />
          Reset demo data
        </button>
      </div>
    </header>
  );
}

import { useAppState } from '../store/store';
import { useViews } from '../hooks';
import { EVENTS } from '../mock/events';
import { PageHead, StatusPill, EventTag } from '../components/ui';
import { navigate } from '../router';
import { relTime } from '../lib/dates';
import { ROLE_LABEL } from '../mock/team';
import { KIND_META } from '../lib/assets';
import { Icon } from '../components/Icon';

export function Dashboard() {
  const s = useAppState();
  const views = useViews();

  const totals = {
    ready: views.filter((v) => v.status === 'approved').length,
    review: views.filter((v) => v.status === 'in_review').length,
    changed: views.filter((v) => v.changedSinceApproval || v.status === 'needs_regen').length,
  };
  const attention = views
    .filter((v) => v.status === 'needs_regen' || v.status === 'changes_requested' || (v.status === 'in_review' && v.changedSinceApproval))
    .slice(0, 7);

  return (
    <div className="page">
      <PageHead
        title="Where things stand"
        sub="Every number is counted live from the shared data and the review queue. Nothing is updated by hand."
      />

      <div className="totals">
        <div className="total">
          <span className="total-n">{totals.ready}</span>
          <span className="total-l"><i className="dot ok" />Ready (approved, current)</span>
        </div>
        <div className="total">
          <span className="total-n">{totals.review}</span>
          <span className="total-l"><i className="dot info" />Waiting for review</span>
        </div>
        <div className="total">
          <span className="total-n">{totals.changed}</span>
          <span className="total-l"><i className="dot warn" />Changed since last approval</span>
        </div>
      </div>

      <div className="event-cards">
        {EVENTS.map((ev) => {
          const vs = views.filter((v) => v.eventId === ev.id);
          const ready = vs.filter((v) => v.status === 'approved').length;
          const review = vs.filter((v) => v.status === 'in_review').length;
          const changed = vs.filter((v) => v.changedSinceApproval || v.status === 'needs_regen').length;
          const other = vs.length - ready - review - vs.filter((v) => v.status === 'needs_regen').length;
          const speakers = s.speakers.filter((p) => p.eventIds.includes(ev.id));
          const submitted = speakers.filter((p) => p.status === 'submitted').length;
          const sponsors = s.sponsors.filter((p) => p.eventIds.includes(ev.id));
          const logos = sponsors.filter((p) => p.logoLightId && p.logoDarkId).length;
          const scheduled = s.schedule.filter((p) => s.assets[p.assetId]?.eventId === ev.id).length;
          const total = Math.max(1, vs.length);
          return (
            <section key={ev.id} className="event-card" style={{ ['--ev' as string]: ev.accent }}>
              <header>
                <div>
                  <div className="event-card-name" style={{ fontFamily: ev.displayFont }}>{ev.name}</div>
                  <div className="muted small">{ev.tagline} · {ev.dates}</div>
                </div>
                <span className="muted small">{vs.length} assets</span>
              </header>
              <div className="stackbar" title="ready / in review / needs regeneration">
                <i className="ok" style={{ width: `${(ready / total) * 100}%` }} />
                <i className="info" style={{ width: `${(review / total) * 100}%` }} />
                <i className="warn" style={{ width: `${(vs.filter((v) => v.status === 'needs_regen').length / total) * 100}%` }} />
                <i className="rest" style={{ width: `${(Math.max(0, other) / total) * 100}%` }} />
              </div>
              <div className="event-nums">
                <button onClick={() => navigate(`/assets?event=${ev.id}&status=approved`)}>
                  <b>{ready}</b>
                  <span>Ready</span>
                </button>
                <button onClick={() => navigate('/review')}>
                  <b>{review}</b>
                  <span>Waiting</span>
                </button>
                <button onClick={() => navigate(`/assets?event=${ev.id}&status=needs_regen`)}>
                  <b className={changed ? 'warn-text' : ''}>{changed}</b>
                  <span>Changed</span>
                </button>
              </div>
              <dl className="event-facts">
                <div>
                  <dt>Speaker details in</dt>
                  <dd>{submitted} / {speakers.length}</dd>
                </div>
                <div>
                  <dt>Sponsor logos in</dt>
                  <dd>{logos} / {sponsors.length}</dd>
                </div>
                <div>
                  <dt>Posts scheduled</dt>
                  <dd>{scheduled}</dd>
                </div>
              </dl>
            </section>
          );
        })}
      </div>

      <div className="two-col">
        <section className="panel">
          <div className="panel-head">
            <h2>Needs attention</h2>
            <span className="muted small">changed after approval, or sent back</span>
          </div>
          {attention.length === 0 && <div className="muted pad">Nothing changed since the last approvals.</div>}
          <ul className="list">
            {attention.map((v) => (
              <li key={v.id} className="list-row clickable" onClick={() => navigate(v.status === 'in_review' ? `/review?id=${encodeURIComponent(v.id)}` : `/assets?status=needs_regen&event=${v.eventId}`)}>
                <EventTag id={v.eventId} size="sm" />
                <div className="list-main">
                  <div className="ellipsis">{v.title}</div>
                  <div className="muted small">{KIND_META[v.kind].label}</div>
                </div>
                <StatusPill status={v.status} />
              </li>
            ))}
          </ul>
        </section>
        <section className="panel">
          <div className="panel-head">
            <h2>Recent changes</h2>
            <button className="btn ghost sm" onClick={() => navigate('/data/history')}>
              Full history <Icon name="arrow" size={13} />
            </button>
          </div>
          <ul className="list">
            {s.history.slice(0, 7).map((h) => (
              <li key={h.id} className="list-row">
                <span className={`role-dot r-${h.role}`} />
                <div className="list-main">
                  <div className="ellipsis-2">{h.summary}</div>
                  <div className="muted small">
                    {h.by} · {ROLE_LABEL[h.role]} · {relTime(h.at)}
                  </div>
                </div>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  );
}

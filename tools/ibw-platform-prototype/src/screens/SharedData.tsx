import { useState } from 'react';
import type { ChangeEntry, EventId, Partner, Session, Speaker, Tier } from '../types';
import { useAppState } from '../store/store';
import {
  addPartner,
  addSpeaker,
  addSpeakerToSession,
  moveSpeaker,
  removeSpeakerFromSession,
  setSponsorTier,
  undo,
  undoBlockedReason,
  updateSession,
} from '../store/actions';
import { can } from '../roles';
import { navigate } from '../router';
import { EVENTS, EVENT_BY_ID } from '../mock/events';
import { TIERS } from '../mock/sponsors';
import { ROLE_LABEL } from '../mock/team';
import { Avatar, Drawer, EventTag, PageHead, Pill, ReadOnlyNote } from '../components/ui';
import { Icon } from '../components/Icon';
import { dayLabel, relTime } from '../lib/dates';
import { AssetPreview } from '../components/AssetRender';

const TABS = [
  { id: 'sessions', label: 'Sessions' },
  { id: 'speakers', label: 'Speakers' },
  { id: 'sponsors', label: 'Sponsors' },
  { id: 'partners', label: 'Partners' },
  { id: 'events', label: 'Events & brand styles' },
  { id: 'history', label: 'Change history' },
];

export function SharedData({ tab = 'sessions' }: { tab?: string }) {
  const s = useAppState();
  return (
    <div className="page">
      <PageHead
        title="Shared data"
        sub="One source of truth. Every asset is generated from these tables, and every change is logged with who and when."
      />
      <div className="tabs">
        {TABS.map((t) => (
          <button key={t.id} className={tab === t.id ? 'on' : ''} onClick={() => navigate('/data/' + t.id)}>
            {t.label}
            {t.id === 'history' && <span className="tab-count">{s.history.length}</span>}
          </button>
        ))}
      </div>
      {tab === 'sessions' && <SessionsTab />}
      {tab === 'speakers' && <SpeakersTab />}
      {tab === 'sponsors' && <SponsorsTab />}
      {tab === 'partners' && <PartnersTab />}
      {tab === 'events' && <EventsTab />}
      {tab === 'history' && <HistoryTab />}
    </div>
  );
}

/* ---------------- sessions ---------------- */

function SessionsTab() {
  const s = useAppState();
  const editable = can.editAgenda(s.role);
  const [moving, setMoving] = useState<{ speaker: Speaker; from: Session } | null>(null);
  const [editing, setEditing] = useState<Session | null>(null);
  const [adding, setAdding] = useState(false);
  const [ev, setEv] = useState<EventId | 'all'>('all');

  const sessions = s.sessions.filter((x) => ev === 'all' || x.eventId === ev);
  return (
    <>
      <div className="toolbar">
        <div className="seg">
          {(['all', 'IBW', 'IIF', 'FAF'] as const).map((e) => (
            <button key={e} className={ev === e ? 'on' : ''} onClick={() => setEv(e)}>
              {e === 'all' ? 'All events' : e}
            </button>
          ))}
        </div>
        <div className="toolbar-right">
          {editable ? (
            <button className="btn" onClick={() => setAdding(true)}>
              <Icon name="plus" /> Confirm new speaker
            </button>
          ) : (
            <ReadOnlyNote>Programming owns the agenda. Switch role to edit.</ReadOnlyNote>
          )}
        </div>
      </div>
      <div className="sessions">
        {sessions.map((se) => {
          const speakersHere = se.speakerIds.map((id) => s.speakers.find((p) => p.id === id)!).filter(Boolean);
          const candidates = s.speakers.filter((p) => !se.speakerIds.includes(p.id));
          return (
            <div key={se.id} className="session-row" style={{ ['--ev' as string]: EVENT_BY_ID[se.eventId].accent }}>
              <div className="session-when">
                <EventTag id={se.eventId} size="sm" />
                <div className="session-time">{se.start}</div>
                <div className="muted small">{dayLabel(se.eventId, se.day)}</div>
                <div className="muted small">{se.stage}</div>
              </div>
              <div className="session-main">
                <div className="session-title">
                  {se.title}
                  {editable && (
                    <button className="btn ghost icon-only sm" title="Edit session" onClick={() => setEditing(se)}>
                      <Icon name="edit" size={14} />
                    </button>
                  )}
                </div>
                <div className="chips">
                  {speakersHere.map((p) => (
                    <span key={p.id} className="chip">
                      <Avatar src={p.photoId ? s.images[p.photoId]?.src : undefined} name={p.name} size={24} />
                      <span>{p.name}</span>
                      {p.status !== 'submitted' && <span className="chip-flag" title="Details not submitted yet">pending</span>}
                      {editable && (
                        <span className="chip-actions">
                          <button onClick={() => setMoving({ speaker: p, from: se })} title="Move to another session">
                            <Icon name="move" size={13} /> Move
                          </button>
                          <button onClick={() => removeSpeakerFromSession(p.id, se.id)} title="Remove from session">
                            <Icon name="x" size={13} />
                          </button>
                        </span>
                      )}
                    </span>
                  ))}
                  {editable && (
                    <select
                      className="chip-add"
                      value=""
                      onChange={(e) => e.target.value && addSpeakerToSession(e.target.value, se.id)}
                    >
                      <option value="">+ Add speaker</option>
                      {candidates.map((p) => (
                        <option key={p.id} value={p.id}>
                          {p.name}
                        </option>
                      ))}
                    </select>
                  )}
                </div>
              </div>
            </div>
          );
        })}
      </div>

      <Drawer
        open={!!moving}
        onClose={() => setMoving(null)}
        title={moving ? `Move ${moving.speaker.name}` : ''}
        subtitle={moving ? <>Currently in “{moving.from.title}”. Both session walls will be flagged.</> : null}
        width={520}
      >
        {moving && (
          <div className="pick-list">
            {s.sessions
              .filter((x) => x.id !== moving.from.id)
              .sort((a, b) => (a.eventId === moving.from.eventId ? -1 : 0) - (b.eventId === moving.from.eventId ? -1 : 0))
              .map((x) => (
                <button
                  key={x.id}
                  className="pick"
                  disabled={x.speakerIds.includes(moving.speaker.id)}
                  onClick={() => {
                    moveSpeaker(moving.speaker.id, moving.from.id, x.id);
                    setMoving(null);
                  }}
                >
                  <EventTag id={x.eventId} size="sm" />
                  <span className="pick-main">
                    <span>{x.title}</span>
                    <span className="muted small">
                      {dayLabel(x.eventId, x.day)} · {x.start} · {x.stage} · {x.speakerIds.length} speakers
                    </span>
                  </span>
                  <Icon name="arrow" size={14} />
                </button>
              ))}
          </div>
        )}
      </Drawer>

      {editing && <EditSession key={editing.id} se={editing} onClose={() => setEditing(null)} />}
      {adding && <AddSpeaker onClose={() => setAdding(false)} />}
    </>
  );
}

function EditSession({ se, onClose }: { se: Session; onClose: () => void }) {
  const [f, setF] = useState({ title: se.title, start: se.start, end: se.end, stage: se.stage, day: se.day });
  const days = EVENT_BY_ID[se.eventId].days.length;
  return (
    <Drawer
      open
      onClose={onClose}
      title="Edit session"
      subtitle="Titles are stored exactly as approved. Edits here regenerate the session wall."
      footer={
        <>
          <button className="btn ghost" onClick={onClose}>Cancel</button>
          <button
            className="btn primary"
            onClick={() => {
              updateSession(se.id, f);
              onClose();
            }}
          >
            Save change
          </button>
        </>
      }
    >
      <div className="form">
        <label className="field">
          <span>Approved title</span>
          <textarea rows={2} value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} />
        </label>
        <div className="field-row">
          <label className="field">
            <span>Day</span>
            <select value={f.day} onChange={(e) => setF({ ...f, day: Number(e.target.value) })}>
              {Array.from({ length: days }, (_, i) => (
                <option key={i} value={i + 1}>{dayLabel(se.eventId, i + 1)}</option>
              ))}
            </select>
          </label>
          <label className="field">
            <span>Start</span>
            <input type="time" value={f.start} onChange={(e) => setF({ ...f, start: e.target.value })} />
          </label>
          <label className="field">
            <span>End</span>
            <input type="time" value={f.end} onChange={(e) => setF({ ...f, end: e.target.value })} />
          </label>
        </div>
        <label className="field">
          <span>Stage</span>
          <input value={f.stage} onChange={(e) => setF({ ...f, stage: e.target.value })} />
        </label>
      </div>
    </Drawer>
  );
}

function AddSpeaker({ onClose }: { onClose: () => void }) {
  const s = useAppState();
  const [f, setF] = useState({ name: '', title: '', company: '', email: '', sessionId: s.sessions[0]!.id });
  const valid = f.name.trim() && f.email.trim();
  return (
    <Drawer
      open
      onClose={onClose}
      title="Confirm a new speaker"
      subtitle="Adds them to a session. They get a link to the speaker portal to fill in their own details and photo."
      footer={
        <>
          <button className="btn ghost" onClick={onClose}>Cancel</button>
          <button
            className="btn primary"
            disabled={!valid}
            onClick={() => {
              addSpeaker(f);
              onClose();
            }}
          >
            Confirm speaker
          </button>
        </>
      }
    >
      <div className="form">
        <label className="field">
          <span>Full name</span>
          <input value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} placeholder="e.g. Kiran Bhatt" />
        </label>
        <div className="field-row">
          <label className="field">
            <span>Title</span>
            <input value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} />
          </label>
          <label className="field">
            <span>Company</span>
            <input value={f.company} onChange={(e) => setF({ ...f, company: e.target.value })} />
          </label>
        </div>
        <label className="field">
          <span>Email (team only)</span>
          <input value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} placeholder="name@company.example" />
        </label>
        <label className="field">
          <span>Session</span>
          <select value={f.sessionId} onChange={(e) => setF({ ...f, sessionId: e.target.value })}>
            {s.sessions.map((x) => (
              <option key={x.id} value={x.id}>
                {x.eventId} · {x.title}
              </option>
            ))}
          </select>
        </label>
      </div>
    </Drawer>
  );
}

/* ---------------- speakers ---------------- */

function SpeakersTab() {
  const s = useAppState();
  const showContacts = can.seeContacts(s.role);
  return (
    <>
      <div className="toolbar">
        <span className="muted small">
          Profile fields are owned by each speaker (they edit them in the speaker portal). Contact details are visible to the team only.
        </span>
      </div>
      <div className="table-wrap">
        <table className="table">
          <thead>
            <tr>
              <th>Speaker</th>
              <th>Title · Company</th>
              <th>Events</th>
              <th>Sessions</th>
              <th>Status</th>
              {showContacts && <th>Contact (team only)</th>}
            </tr>
          </thead>
          <tbody>
            {s.speakers.map((p) => {
              const sess = s.sessions.filter((x) => x.speakerIds.includes(p.id));
              return (
                <tr key={p.id}>
                  <td>
                    <div className="cell-person">
                      <Avatar src={p.photoId ? s.images[p.photoId]?.src : undefined} name={p.name} size={30} />
                      <b>{p.name}</b>
                    </div>
                  </td>
                  <td>
                    <div>{p.title}</div>
                    <div className="muted small">{p.company}</div>
                  </td>
                  <td>
                    <div className="tags">{p.eventIds.map((e) => <EventTag key={e} id={e} size="sm" />)}</div>
                  </td>
                  <td className="small">{sess.map((x) => x.title).join('; ') || <span className="muted">—</span>}</td>
                  <td>
                    {p.status === 'submitted' ? (
                      <Pill tone="ok">Details in</Pill>
                    ) : p.status === 'confirmed' ? (
                      <Pill tone="warn">Waiting on speaker</Pill>
                    ) : (
                      <Pill>Invited</Pill>
                    )}
                  </td>
                  {showContacts && (
                    <td className="small">
                      <div>{p.email}</div>
                      <div className="muted">{p.phone || '—'}</div>
                    </td>
                  )}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </>
  );
}

/* ---------------- sponsors ---------------- */

function SponsorsTab() {
  const s = useAppState();
  const editable = can.editSponsors(s.role);
  return (
    <>
      <div className="toolbar">
        {editable ? (
          <span className="muted small">You own tiers. Changing a tier flags the sponsor wall, posts and (for Title) every session wall.</span>
        ) : (
          <ReadOnlyNote>Sponsorship team owns tiers. Switch role to edit.</ReadOnlyNote>
        )}
      </div>
      <div className="table-wrap">
        <table className="table">
          <thead>
            <tr>
              <th>Sponsor</th>
              <th>Tier</th>
              <th>Events</th>
              <th>Logos</th>
              <th>Guidelines</th>
              <th>Contact</th>
            </tr>
          </thead>
          <tbody>
            {s.sponsors.map((so) => (
              <tr key={so.id}>
                <td>
                  <div className="cell-person">
                    <span className="logo-thumb">
                      {so.logoLightId && s.images[so.logoLightId] ? <img src={s.images[so.logoLightId]!.src} alt="" /> : <span className="muted small">no logo</span>}
                    </span>
                    <b>{so.name}</b>
                  </div>
                </td>
                <td>
                  {editable ? (
                    <select className="inline-select" value={so.tier} onChange={(e) => setSponsorTier(so.id, e.target.value as Tier)}>
                      {TIERS.map((t) => (
                        <option key={t}>{t}</option>
                      ))}
                    </select>
                  ) : (
                    <span className={`tier tier-${so.tier}`}>{so.tier}</span>
                  )}
                </td>
                <td>
                  <div className="tags">{so.eventIds.map((e) => <EventTag key={e} id={e} size="sm" />)}</div>
                </td>
                <td>
                  {so.logoLightId && so.logoDarkId ? (
                    <Pill tone="ok">Light + dark</Pill>
                  ) : so.logoLightId || so.logoDarkId ? (
                    <Pill tone="warn">One of two</Pill>
                  ) : (
                    <Pill tone="warn">Waiting</Pill>
                  )}
                </td>
                <td className="small">{so.guidelinesFile ?? <span className="muted">—</span>}</td>
                <td className="small">
                  <div>{so.contactName}</div>
                  <div className="muted">{so.contactEmail}</div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}

/* ---------------- partners ---------------- */

function PartnersTab() {
  const s = useAppState();
  const editable = can.editSponsors(s.role);
  const [f, setF] = useState<Omit<Partner, 'id'>>({ name: '', kind: 'Media', eventId: 'IBW' });
  return (
    <>
      <div className="table-wrap">
        <table className="table">
          <thead>
            <tr>
              <th>Partner</th>
              <th>Type</th>
              <th>Event</th>
            </tr>
          </thead>
          <tbody>
            {s.partners.map((p) => (
              <tr key={p.id}>
                <td><b>{p.name}</b></td>
                <td>{p.kind}</td>
                <td><EventTag id={p.eventId} size="sm" /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {editable ? (
        <div className="inline-form">
          <input placeholder="Partner name" value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} />
          <select value={f.kind} onChange={(e) => setF({ ...f, kind: e.target.value as Partner['kind'] })}>
            <option>Media</option>
            <option>Community</option>
            <option>Ecosystem</option>
          </select>
          <select value={f.eventId} onChange={(e) => setF({ ...f, eventId: e.target.value as EventId })}>
            {EVENTS.map((e) => (
              <option key={e.id}>{e.id}</option>
            ))}
          </select>
          <button
            className="btn"
            disabled={!f.name.trim()}
            onClick={() => {
              addPartner(f);
              setF({ ...f, name: '' });
            }}
          >
            <Icon name="plus" /> Add partner
          </button>
        </div>
      ) : (
        <div className="toolbar"><ReadOnlyNote>Sponsorship team manages partners.</ReadOnlyNote></div>
      )}
    </>
  );
}

/* ---------------- events ---------------- */

function EventsTab() {
  const s = useAppState();
  const sana = s.speakers.find((p) => p.id === 'sp-sana')!;
  return (
    <>
      <div className="brand-cards">
        {EVENTS.map((ev) => (
          <section key={ev.id} className="brand-card" style={{ ['--ev' as string]: ev.accent }}>
            <div className="brand-swatch" style={{ background: ev.bg }}>
              <span style={{ fontFamily: ev.displayFont, color: ev.accent }}>{ev.name}</span>
              <i style={{ background: ev.accent }} />
            </div>
            <div className="brand-info">
              <b>{ev.fullName}</b>
              <div className="muted small">
                {ev.venue}, {ev.city} · {ev.dates}
              </div>
              <div className="small brand-note">{ev.typeNote}</div>
              <div className="brand-type" style={{ fontFamily: ev.displayFont }}>
                Aa Bb 123
              </div>
            </div>
          </section>
        ))}
      </div>
      <div className="panel" style={{ marginTop: 24 }}>
        <div className="panel-head">
          <h2>Same speaker, three brand styles</h2>
          <span className="muted small">{sana.name}, rendered from one record</span>
        </div>
        <div className="same-speaker">
          {EVENTS.map((ev) => (
            <div key={ev.id}>
              <AssetPreview
                kind="speaker-post-square"
                data={{ t: 'speaker', eventId: ev.id, name: sana.name, title: sana.title, company: sana.company, photoId: sana.photoId }}
                images={s.images}
                width={300}
                className="shadowed"
              />
              <div className="muted small center">{ev.name} style</div>
            </div>
          ))}
        </div>
      </div>
    </>
  );
}

/* ---------------- history ---------------- */

function fmtVal(v: unknown, names: Record<string, string>): string {
  if (v === null || v === undefined || v === '') return '—';
  if (Array.isArray(v)) return v.map((x) => names[String(x)] ?? String(x)).join(', ') || '—';
  if (typeof v === 'string' && (v.startsWith('img-') || v.startsWith('avatar:') || v.startsWith('logo:'))) return 'image';
  return String(v);
}

const FIELD_LABEL: Record<string, string> = {
  speakerIds: 'Speakers',
  photoId: 'Photo',
  logoLightId: 'Light logo',
  logoDarkId: 'Dark logo',
  eventIds: 'Events',
  nameConfirmed: 'Name confirmed',
  guidelinesFile: 'Guidelines',
};

function EntryDiff({ e, names }: { e: ChangeEntry; names: Record<string, string> }) {
  const rows: { field: string; before: string; after: string }[] = [];
  for (const c of e.changes) {
    if (c.before === null || c.after === null) {
      rows.push({ field: c.type, before: c.before === null ? '—' : 'existed', after: c.after === null ? 'removed' : 'created' });
      continue;
    }
    const b = c.before as Record<string, unknown>;
    const a = c.after as Record<string, unknown>;
    for (const k of Object.keys(a)) {
      if (JSON.stringify(a[k]) !== JSON.stringify(b[k])) {
        const label = FIELD_LABEL[k] ?? k;
        rows.push({ field: e.changes.length > 1 ? `${label} · ${names[c.id] ?? c.id}` : label, before: fmtVal(b[k], names), after: fmtVal(a[k], names) });
      }
    }
  }
  if (!rows.length) return null;
  return (
    <div className="diff">
      {rows.map((r, i) => (
        <div key={i} className="diff-row">
          <span className="diff-field">{r.field}</span>
          <span className="diff-before">{r.before}</span>
          <Icon name="arrow" size={12} />
          <span className="diff-after">{r.after}</span>
        </div>
      ))}
    </div>
  );
}

function HistoryTab() {
  const s = useAppState();
  const names: Record<string, string> = {};
  s.speakers.forEach((p) => (names[p.id] = p.name));
  s.sessions.forEach((p) => (names[p.id] = p.title));
  s.sponsors.forEach((p) => (names[p.id] = p.name));
  return (
    <div className="history">
      {s.history.map((h) => {
        const blocked = undoBlockedReason(s, h.id);
        const type = h.changes[0]?.type ?? 'session';
        const allowed = can.undo(s.role, type, h.role);
        return (
          <div key={h.id} className={`history-row ${h.undoneBy ? 'undone' : ''}`}>
            <span className={`role-dot r-${h.role}`} />
            <div className="history-main">
              <div className="history-summary">
                {h.isUndo && <Pill tone="info">Undo</Pill>} {h.summary}
              </div>
              <div className="muted small">
                <b>{h.by}</b> · {ROLE_LABEL[h.role]} · {relTime(h.at)} · {new Date(h.at).toLocaleString()}
                {h.undoneBy && <> · undone by {h.undoneBy}</>}
              </div>
              <EntryDiff e={h} names={names} />
            </div>
            <div className="history-actions">
              {!h.isUndo && !h.undoneBy && (
                <button
                  className="btn sm"
                  disabled={!!blocked || !allowed}
                  title={!allowed ? `Only the owner of ${type}s can undo this` : blocked ?? 'Restore the previous values'}
                  onClick={() => undo(h.id)}
                >
                  <Icon name="undo" size={14} /> Undo
                </button>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}

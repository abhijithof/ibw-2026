import { useState } from 'react';
import type { EventId, Platform, ScheduledPost } from '../types';
import { useAppState } from '../store/store';
import { defaultPlatforms, schedulePost, setAutoSchedule, unschedule } from '../store/actions';
import { can } from '../roles';
import { useViews } from '../hooks';
import { DEMO_TODAY, EVENTS, EVENT_BY_ID } from '../mock/events';
import { addDays, fmtDate, parseISO } from '../lib/dates';
import { KIND_META, POST_KINDS, latestApproved, type AssetView } from '../lib/assets';
import { AssetPreview } from '../components/AssetRender';
import { Drawer, EventTag, PageHead, Segmented } from '../components/ui';
import { Icon } from '../components/Icon';

const PLATFORMS: Platform[] = ['X', 'LinkedIn', 'Instagram'];
const P_SHORT: Record<Platform, string> = { X: 'X', LinkedIn: 'in', Instagram: 'IG' };
const START = '2027-11-22'; // Monday
const WEEKS = 3;

export function Poster() {
  const s = useAppState();
  const views = useViews();
  const [ev, setEv] = useState<EventId | 'all'>('all');
  const [editing, setEditing] = useState<{ asset: AssetView; post?: ScheduledPost } | null>(null);
  const editable = can.schedule(s.role);

  const byId = new Map(views.map((v) => [v.id, v]));
  const posts = s.schedule
    .map((p) => ({ p, v: byId.get(p.assetId) }))
    .filter((x): x is { p: ScheduledPost; v: AssetView } => !!x.v && !!latestApproved(x.v.record) && (ev === 'all' || x.v.eventId === ev));

  const unscheduled = views.filter(
    (v) => POST_KINDS.includes(v.kind) && v.approved && !s.schedule.some((p) => p.assetId === v.id) && (ev === 'all' || v.eventId === ev),
  );

  const eventDays = new Map<string, { id: EventId; day: number }[]>();
  EVENTS.forEach((e) => e.days.forEach((d, i) => eventDays.set(d, [...(eventDays.get(d) ?? []), { id: e.id, day: i + 1 }])));

  const days = Array.from({ length: WEEKS * 7 }, (_, i) => addDays(START, i));

  return (
    <div className="page">
      <PageHead
        title="Auto-poster"
        sub="Approved posts, scheduled to X, LinkedIn and Instagram. Only approved versions can be scheduled; a newer approved version replaces the old one in its slot."
        actions={
          <label className="switch">
            <input type="checkbox" checked={s.autoSchedule} disabled={!editable} onChange={(e) => setAutoSchedule(e.target.checked)} />
            <span className="switch-track" />
            <span>Auto-schedule new approvals</span>
          </label>
        }
      />
      <div className="mock-banner">
        <Icon name="alert" size={15} /> Prototype: nothing is sent to any platform. The calendar shows what would go out.
      </div>
      <div className="toolbar">
        <Segmented
          value={ev}
          onChange={setEv}
          options={[{ value: 'all', label: 'All events' }, ...EVENTS.map((e) => ({ value: e.id, label: e.id }))]}
        />
        <span className="muted small">{posts.length} scheduled · today is {fmtDate(DEMO_TODAY)} 2027 (demo clock)</span>
      </div>

      <div className="poster">
        <div className="cal">
          {['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].map((d) => (
            <div key={d} className="cal-dow">{d}</div>
          ))}
          {days.map((d) => {
            const dayPosts = posts.filter((x) => x.p.date === d).sort((a, b) => a.p.time.localeCompare(b.p.time));
            const evs = eventDays.get(d) ?? [];
            const date = parseISO(d);
            return (
              <div key={d} className={`cal-day ${d === DEMO_TODAY ? 'today' : ''} ${d < DEMO_TODAY ? 'past' : ''}`}>
                <div className="cal-date">
                  <span>{date.getUTCDate() === 1 || d === START ? fmtDate(d, false) : date.getUTCDate()}</span>
                  {d === DEMO_TODAY && <span className="today-tag">today</span>}
                </div>
                {evs.map((e) => (
                  <div key={e.id} className="cal-event" style={{ ['--ev' as string]: EVENT_BY_ID[e.id].accent }}>
                    {e.id} · day {e.day}
                  </div>
                ))}
                {dayPosts.map(({ p, v }) => (
                  <button
                    key={p.id}
                    className="cal-post"
                    style={{ ['--ev' as string]: EVENT_BY_ID[v.eventId].accent }}
                    onClick={() => setEditing({ asset: v, post: p })}
                    title={`${v.title} · ${KIND_META[v.kind].label}`}
                  >
                    <span className="cal-post-time">{p.time}</span>
                    <span className="cal-post-name ellipsis">{v.title}</span>
                    <span className="cal-post-plats">
                      {p.platforms.map((pl) => (
                        <i key={pl}>{P_SHORT[pl]}</i>
                      ))}
                      {v.approved!.v > 1 && <i className="vtag">v{v.approved!.v}</i>}
                    </span>
                  </button>
                ))}
              </div>
            );
          })}
        </div>

        <aside className="poster-side">
          <div className="section-label">Approved, not scheduled</div>
          {unscheduled.length === 0 && <div className="muted small">Everything approved is on the calendar.</div>}
          <ul className="list compact">
            {unscheduled.map((v) => (
              <li key={v.id} className="list-row side-row">
                <div className="list-main">
                  <div className="ellipsis">{v.title}</div>
                  <div className="muted small">
                    <EventTag id={v.eventId} size="sm" /> {KIND_META[v.kind].short}
                  </div>
                </div>
                {editable && (
                  <button className="btn sm" onClick={() => setEditing({ asset: v })}>
                    Schedule
                  </button>
                )}
              </li>
            ))}
          </ul>
          <div className="section-label" style={{ marginTop: 20 }}>Waiting for approval</div>
          <div className="muted small">
            {views.filter((v) => POST_KINDS.includes(v.kind) && v.status === 'in_review').length} posts are in the review queue and will appear here once approved.
          </div>
        </aside>
      </div>

      {editing && <ScheduleDrawer key={editing.asset.id} asset={editing.asset} post={editing.post} editable={editable} onClose={() => setEditing(null)} />}
    </div>
  );
}

function ScheduleDrawer({ asset, post, editable, onClose }: { asset: AssetView; post?: ScheduledPost; editable: boolean; onClose: () => void }) {
  const s = useAppState();
  const [date, setDate] = useState(post?.date ?? addDays(DEMO_TODAY, 1));
  const [time, setTime] = useState(post?.time ?? '10:00');
  const [plats, setPlats] = useState<Platform[]>(post?.platforms ?? defaultPlatforms(asset.kind));
  const ap = asset.approved!;
  return (
    <Drawer
      open
      onClose={onClose}
      title={asset.title}
      subtitle={`${KIND_META[asset.kind].label} · v${ap.v} approved by ${ap.reviewedBy}`}
      width={560}
      footer={
        editable ? (
          <>
            {post && (
              <button
                className="btn ghost"
                onClick={() => {
                  unschedule(post.id);
                  onClose();
                }}
              >
                <Icon name="trash" size={14} /> Remove from calendar
              </button>
            )}
            <button
              className="btn primary"
              disabled={!plats.length}
              onClick={() => {
                schedulePost(asset.id, date, time, plats);
                onClose();
              }}
            >
              {post ? 'Save' : 'Schedule'}
            </button>
          </>
        ) : undefined
      }
    >
      <div className="center pad">
        <AssetPreview kind={asset.kind} data={ap.data} images={s.images} width={asset.kind === 'speaker-post-portrait' ? 280 : 320} className="shadowed" />
      </div>
      {asset.status !== 'approved' && (
        <div className="notice warn">
          <Icon name="alert" /> A newer version is {asset.status === 'in_review' ? 'in review' : 'pending'}. Until it is approved, v{ap.v} is what would post.
        </div>
      )}
      <div className="form">
        <div className="field-row">
          <label className="field">
            <span>Date</span>
            <input type="date" value={date} disabled={!editable} onChange={(e) => setDate(e.target.value)} />
          </label>
          <label className="field">
            <span>Time (IST)</span>
            <input type="time" value={time} disabled={!editable} onChange={(e) => setTime(e.target.value)} />
          </label>
        </div>
        <div className="field">
          <span>Platforms</span>
          <div className="checks-inline">
            {PLATFORMS.map((p) => (
              <label key={p} className="checkbox">
                <input
                  type="checkbox"
                  disabled={!editable}
                  checked={plats.includes(p)}
                  onChange={(e) => setPlats(e.target.checked ? [...plats, p] : plats.filter((x) => x !== p))}
                />
                <span>{p}</span>
              </label>
            ))}
          </div>
        </div>
      </div>
    </Drawer>
  );
}

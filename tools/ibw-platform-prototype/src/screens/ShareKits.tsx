import type { AppState, Clip, Speaker } from '../types';
import { toast, useAppState, useUi } from '../store/store';
import { processClips, sendKitLinks } from '../store/actions';
import { VIDEO_RECEIVED } from '../mock/clips';
import { EVENT_BY_ID } from '../mock/events';
import { dayLabel, fmtDuration } from '../lib/dates';
import { Avatar, EventTag, PageHead, Pill } from '../components/ui';
import { Icon } from '../components/Icon';
import { navigate } from '../router';

export function kitUrl(sp: Speaker) {
  return `${window.location.origin}${window.location.pathname}#/kit/${sp.shareToken}`;
}

export function ClipGrid({ clips, s }: { clips: Clip[]; s: AppState }) {
  return (
    <div className="clip-grid">
      {clips.map((c) => {
        const sp = s.speakers.find((x) => x.id === c.speakerId);
        const se = s.sessions.find((x) => x.id === c.sessionId);
        const photo = sp?.photoId ? s.images[sp.photoId]?.src : undefined;
        return (
          <div key={c.id} className="clip">
            <div className="clip-thumb" style={{ ['--hue' as string]: c.thumbHue }}>
              {photo && <img src={photo} alt="" />}
              <span className="clip-play"><Icon name="play" size={18} /></span>
              <span className="clip-dur">{fmtDuration(c.durationSec)}</span>
              {se && <span className="clip-ev">{se.eventId}</span>}
            </div>
            <div className="clip-meta">
              <div className="clip-title">{c.title}</div>
              <div className="muted small ellipsis">{se?.title}</div>
            </div>
            <div className="clip-actions">
              <button className="btn sm" onClick={() => toast(`Download started: ${c.title} (mock, 1080p MP4)`, 'ok')}>
                <Icon name="download" size={14} /> MP4
              </button>
              <button className="btn sm ghost" onClick={() => toast('Vertical 9:16 cut queued (mock)', 'info')}>
                9:16
              </button>
            </div>
          </div>
        );
      })}
    </div>
  );
}

export function ShareKits() {
  const s = useAppState();
  return s.role === 'speaker' ? <MyKit /> : <KitAdmin />;
}

function MyKit() {
  const s = useAppState();
  const sp = s.speakers.find((x) => x.id === s.actingSpeakerId);
  if (!sp) return null;
  const clips = s.clips.filter((c) => c.speakerId === sp.id);
  const url = kitUrl(sp);
  return (
    <div className="page">
      <PageHead title="My share kit" sub="Your clips from the event, ready to post. This page is private to you." />
      <div className="timetravel"><Icon name="clock" size={14} /> Demo time-travel: shown as if the events are over.</div>
      <div className="kit-link">
        <Icon name="link" />
        <code>{url}</code>
        <button
          className="btn sm"
          onClick={() => {
            navigator.clipboard?.writeText(url).then(
              () => toast('Private link copied.', 'ok'),
              () => toast('Copy not allowed here; select the link instead.', 'warn'),
            );
          }}
        >
          Copy
        </button>
        <button className="btn sm primary" onClick={() => navigate('/kit/' + sp.shareToken)}>
          Open private page
        </button>
      </div>
      {clips.length ? (
        <ClipGrid clips={clips} s={s} />
      ) : (
        <div className="empty">
          <div className="empty-title">Your clips aren’t ready yet</div>
          <div className="muted">After your session, the team cuts the recording and your clips appear here.</div>
        </div>
      )}
    </div>
  );
}

function KitAdmin() {
  const s = useAppState();
  const ui = useUi();
  const sessions = s.sessions.filter((x) => s.clipsProcessed.includes(x.id) || VIDEO_RECEIVED.includes(x.id));
  return (
    <div className="page">
      <PageHead
        title="Share kits"
        sub="Session recordings are cut into clips per speaker. Each speaker gets a private download page."
      />
      <div className="timetravel"><Icon name="clock" size={14} /> Demo time-travel: shown as if the events are over.</div>
      <div className="kit-sessions">
        {sessions.map((se) => {
          const done = s.clipsProcessed.includes(se.id);
          const busy = ui.regenerating.includes('clips:' + se.id);
          const spk = se.speakerIds.map((id) => s.speakers.find((x) => x.id === id)!).filter((x) => x && x.status === 'submitted');
          const unsent = spk.filter((x) => !s.kitLinksSent.includes(x.id) && s.clips.some((c) => c.speakerId === x.id));
          const clipCount = s.clips.filter((c) => c.sessionId === se.id).length;
          return (
            <section key={se.id} className="kit-session" style={{ ['--ev' as string]: EVENT_BY_ID[se.eventId].accent }}>
              <div className="kit-session-head">
                <EventTag id={se.eventId} size="sm" />
                <div className="list-main">
                  <b>{se.title}</b>
                  <div className="muted small">
                    {dayLabel(se.eventId, se.day)} · {se.start} · {se.stage}
                  </div>
                </div>
                {done ? <Pill tone="ok">{clipCount} clips cut</Pill> : <Pill tone="info">Recording received</Pill>}
                {!done && (
                  <button className="btn sm primary" disabled={busy} onClick={() => processClips(se.id)}>
                    <Icon name={busy ? 'refresh' : 'film'} size={14} className={busy ? 'spin' : ''} />
                    {busy ? 'Cutting…' : 'Cut clips'}
                  </button>
                )}
                {done && unsent.length > 0 && (
                  <button className="btn sm primary" onClick={() => sendKitLinks(unsent.map((x) => x.id))}>
                    <Icon name="send" size={14} /> Send links ({unsent.length})
                  </button>
                )}
              </div>
              <div className="kit-speakers">
                {spk.map((p) => {
                  const n = s.clips.filter((c) => c.speakerId === p.id && c.sessionId === se.id).length;
                  const sent = s.kitLinksSent.includes(p.id);
                  return (
                    <div key={p.id} className="kit-speaker">
                      <Avatar src={p.photoId ? s.images[p.photoId]?.src : undefined} name={p.name} size={28} />
                      <div className="list-main">
                        <div>{p.name}</div>
                        <div className="muted small">{done ? `${n} clips` : 'waiting for cut'}{sent && done ? ' · link sent' : ''}</div>
                      </div>
                      {done && (
                        <button className="btn ghost sm" onClick={() => navigate('/kit/' + p.shareToken)} title="Open this speaker's private page">
                          <Icon name="eye" size={14} />
                        </button>
                      )}
                    </div>
                  );
                })}
              </div>
            </section>
          );
        })}
      </div>
    </div>
  );
}

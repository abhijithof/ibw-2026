import { useAppState } from '../store/store';
import { EVENT_BY_ID } from '../mock/events';
import { ClipGrid } from './ShareKits';
import { navigate } from '../router';
import { Icon } from '../components/Icon';
import { fmtDuration } from '../lib/dates';

/** The private page a speaker opens from their email. No login, no app chrome. */
export function KitPage({ token }: { token: string }) {
  const s = useAppState();
  const sp = s.speakers.find((x) => x.shareToken === token);
  if (!sp) {
    return (
      <div className="kitpage">
        <div className="kitpage-inner">
          <h1>Link not found</h1>
          <p className="muted">This share-kit link is not valid.</p>
          <button className="btn" onClick={() => navigate('/')}>Back to the platform</button>
        </div>
      </div>
    );
  }
  const clips = s.clips.filter((c) => c.speakerId === sp.id);
  const ev = EVENT_BY_ID[sp.eventIds[0] ?? 'IBW'];
  const total = clips.reduce((a, c) => a + c.durationSec, 0);
  return (
    <div className="kitpage" style={{ ['--ev' as string]: ev.accent }}>
      <div className="kitpage-bar">
        <span className="muted small">Private link · only people with this link can see this page</span>
        <button className="btn ghost sm" onClick={() => window.history.length > 1 ? window.history.back() : navigate('/')}>
          <Icon name="x" size={14} /> Close preview
        </button>
      </div>
      <div className="kitpage-inner">
        <div className="kitpage-head">
          <div className="kitpage-mark" style={{ fontFamily: ev.displayFont, color: ev.accent }}>
            {sp.eventIds.join(' · ')} <span>2027</span>
          </div>
          <h1>Thank you, {sp.name.split(' ')[0]}.</h1>
          <p className="muted">
            Here are your clips from {sp.eventIds.map((e) => EVENT_BY_ID[e].name).join(' and ')}. Download them, post them, tag us.
          </p>
          <div className="kitpage-stats">
            <span><b>{clips.length}</b> clips</span>
            <span><b>{fmtDuration(total)}</b> total</span>
            <span><b>1080p</b> MP4 · 9:16 on request</span>
          </div>
        </div>
        {clips.length ? (
          <ClipGrid clips={clips} s={s} />
        ) : (
          <div className="empty">
            <div className="empty-title">Your clips are on their way</div>
            <div className="muted">We’ll email you when they are ready.</div>
          </div>
        )}
      </div>
    </div>
  );
}

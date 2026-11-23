import { useState } from 'react';
import type { AssetKind, EventId, Speaker } from '../types';
import { useAppState } from '../store/store';
import { submitSpeakerForm, updateSpeakerProfile } from '../store/actions';
import { EVENT_BY_ID } from '../mock/events';
import { AssetPreview } from '../components/AssetRender';
import { PhotoUpload } from '../components/PhotoUpload';
import { PageHead, StatusPill, Segmented } from '../components/ui';
import { Icon } from '../components/Icon';
import { useViews } from '../hooks';
import { KIND_META } from '../lib/assets';
import { toast } from '../store/store';

export function SpeakerPortal() {
  const s = useAppState();
  const sp = s.speakers.find((p) => p.id === s.actingSpeakerId);
  if (!sp) return <div className="page">Pick a speaker in the top bar.</div>;
  return <SpeakerForm key={sp.id} sp={sp} />;
}

type PreviewKind = 'speaker-card' | 'speaker-post-portrait' | 'speaker-post-square';

function SpeakerForm({ sp }: { sp: Speaker }) {
  const s = useAppState();
  const views = useViews();
  const [eventId, setEventId] = useState<EventId>(sp.eventIds[0] ?? 'IBW');
  const [draft, setDraft] = useState({ name: sp.name, title: sp.title, company: sp.company, bio: sp.bio, phone: sp.phone, photoId: sp.photoId });
  const [confirmed, setConfirmed] = useState(false);
  const [kind, setKind] = useState<PreviewKind>('speaker-post-portrait');

  const first = sp.status !== 'submitted';
  const photo = draft.photoId ? s.images[draft.photoId] : undefined;
  const photoBlocked = photo?.checks?.some((c) => c.level === 'error');
  const dirty =
    draft.name !== sp.name || draft.title !== sp.title || draft.company !== sp.company || draft.bio !== sp.bio || draft.phone !== sp.phone || draft.photoId !== sp.photoId;
  const nameChanged = draft.name !== sp.name || draft.title !== sp.title;
  const needsConfirm = first || nameChanged;
  const canSubmit = !!draft.name.trim() && !!draft.title.trim() && !!draft.photoId && !photoBlocked && (!needsConfirm || confirmed) && (first || dirty);

  const myViews = views.filter((v) => v.refId === sp.id);
  const sessions = s.sessions.filter((x) => x.speakerIds.includes(sp.id));
  const ev = EVENT_BY_ID[eventId];
  const data = { t: 'speaker' as const, eventId, name: draft.name || 'Your name', title: draft.title || 'Your title', company: draft.company, photoId: draft.photoId };

  function submit() {
    const patch = { name: draft.name.trim(), title: draft.title.trim(), company: draft.company.trim(), bio: draft.bio, phone: draft.phone, photoId: draft.photoId };
    updateSpeakerProfile(sp.id, patch, first ? `${sp.name} filled in the speaker form` : undefined);
    if (first) submitSpeakerForm(sp.id);
    else toast('Saved. Approved versions stay live; the team reviews new versions before anything changes.', 'ok');
    setConfirmed(false);
  }

  return (
    <div className="page">
      <PageHead
        title={first ? `Welcome, ${sp.name.split(' ')[0]}` : `Your speaker profile`}
        sub={
          first
            ? 'Fill this in once. Your details are shared across every event you speak at, so nothing is typed twice.'
            : 'Your details are live. Changes create new versions for the team to review. Nothing is replaced without approval.'
        }
      />

      <div className="event-forms">
        <span className="muted small">One form per event:</span>
        {sp.eventIds.map((e) => (
          <button key={e} className={`event-form-tab ${e === eventId ? 'on' : ''}`} style={{ ['--ev' as string]: EVENT_BY_ID[e].accent }} onClick={() => setEventId(e)}>
            <i />
            {EVENT_BY_ID[e].fullName}
          </button>
        ))}
        {sp.eventIds.length > 1 && <span className="muted small">Shared fields fill both forms.</span>}
      </div>

      <div className="portal">
        <div className="portal-form">
          <section className="step">
            <div className="step-head">
              <span className="step-n">1</span>
              <h3>Your details</h3>
            </div>
            <div className="form">
              <label className="field">
                <span>Full name, as it should appear</span>
                <input value={draft.name} onChange={(e) => setDraft({ ...draft, name: e.target.value })} />
              </label>
              <div className="field-row">
                <label className="field">
                  <span>Title</span>
                  <input value={draft.title} onChange={(e) => setDraft({ ...draft, title: e.target.value })} />
                </label>
                <label className="field">
                  <span>Company</span>
                  <input value={draft.company} onChange={(e) => setDraft({ ...draft, company: e.target.value })} />
                </label>
              </div>
              <label className="field">
                <span>Short bio <em className="muted">(for the website and host notes)</em></span>
                <textarea rows={2} value={draft.bio} onChange={(e) => setDraft({ ...draft, bio: e.target.value })} />
              </label>
              <label className="field">
                <span>Phone <em className="muted">(only the team sees this)</em></span>
                <input value={draft.phone} onChange={(e) => setDraft({ ...draft, phone: e.target.value })} />
              </label>
            </div>
          </section>

          <section className="step">
            <div className="step-head">
              <span className="step-n">2</span>
              <h3>Your photo</h3>
            </div>
            <PhotoUpload seed={sp.id} current={photo} onPicked={(id) => setDraft({ ...draft, photoId: id })} />
          </section>

          <section className="step">
            <div className="step-head">
              <span className="step-n">3</span>
              <h3>Confirm name and title</h3>
            </div>
            <div className="confirm-box">
              <div className="confirm-name">{draft.name || '—'}</div>
              <div className="confirm-title">
                {draft.title || '—'}
                {draft.company && <>, {draft.company}</>}
              </div>
              <div className="muted small">This exact spelling goes on your card, posts and the LED walls.</div>
            </div>
            {needsConfirm && (
              <label className="checkbox">
                <input type="checkbox" checked={confirmed} onChange={(e) => setConfirmed(e.target.checked)} />
                <span>My name and title are spelled correctly</span>
              </label>
            )}
            <div className="submit-row">
              <button className="btn primary lg" disabled={!canSubmit} onClick={submit}>
                <Icon name="send" />
                {first ? 'Submit to the team' : 'Save changes'}
              </button>
              <span className="muted small">
                {!draft.photoId
                  ? 'Add a photo to continue.'
                  : photoBlocked
                    ? 'This photo is too small. Please upload a larger one.'
                    : needsConfirm && !confirmed
                      ? 'Confirm the spelling to continue.'
                      : !first && !dirty
                        ? 'No changes yet.'
                        : 'Ready.'}
              </span>
            </div>
          </section>

          {!first && (
            <section className="step">
              <div className="step-head">
                <span className="step-n"><Icon name="eye" size={13} /></span>
                <h3>Status of your assets</h3>
              </div>
              <ul className="list compact">
                {myViews.map((v) => (
                  <li key={v.id} className="list-row">
                    <span className="evtag evtag-sm" style={{ ['--ev' as string]: EVENT_BY_ID[v.eventId].accent }}><i />{v.eventId}</span>
                    <div className="list-main">{KIND_META[v.kind].label}</div>
                    <StatusPill status={v.status} />
                  </li>
                ))}
              </ul>
              <div className="muted small" style={{ marginTop: 10 }}>
                Sessions: {sessions.map((x) => `${x.title} (${x.eventId})`).join('; ') || 'none yet'}
              </div>
            </section>
          )}
        </div>

        <aside className="portal-preview" style={{ ['--ev' as string]: ev.accent }}>
          <div className="preview-head">
            <div>
              <div className="preview-label">Live preview · {ev.name} style</div>
              <div className="muted small">{ev.typeNote}</div>
            </div>
          </div>
          <Segmented<PreviewKind>
            value={kind}
            onChange={setKind}
            options={[
              { value: 'speaker-post-portrait', label: 'Post 4:5' },
              { value: 'speaker-post-square', label: 'Post 1:1' },
              { value: 'speaker-card', label: 'Stage card' },
            ]}
          />
          <div className="preview-stage">
            <AssetPreview kind={kind as AssetKind} data={data} images={s.images} width={kind === 'speaker-card' ? 440 : kind === 'speaker-post-square' ? 380 : 340} className="shadowed" />
          </div>
          <div className="muted small center">{KIND_META[kind].format}</div>
          {sp.eventIds.length > 1 && (
            <div className="other-styles">
              <div className="muted small">Same details in your other event:</div>
              <div className="other-row">
                {sp.eventIds
                  .filter((e) => e !== eventId)
                  .map((e) => (
                    <button key={e} onClick={() => setEventId(e)} title={`Show ${e} style`}>
                      <AssetPreview kind="speaker-post-square" data={{ ...data, eventId: e }} images={s.images} width={150} />
                    </button>
                  ))}
              </div>
            </div>
          )}
        </aside>
      </div>
    </div>
  );
}

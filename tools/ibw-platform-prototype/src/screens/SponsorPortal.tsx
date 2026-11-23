import { useState } from 'react';
import type { AppState, EventId, Sponsor, Tier } from '../types';
import { useAppState } from '../store/store';
import { createSponsor, setActingSponsor, setRole, setSponsorGuidelines, setSponsorLogo, setSponsorTier } from '../store/actions';
import { toast } from '../store/store';
import { TIERS, TIER_DELIVERABLES } from '../mock/sponsors';
import { EVENTS } from '../mock/events';
import { Drawer, EventTag, PageHead, Pill, ReadOnlyNote } from '../components/ui';
import { Icon } from '../components/Icon';
import { LogoUpload } from '../components/PhotoUpload';
import { AssetPreview } from '../components/AssetRender';
import { useViews } from '../hooks';
import { assetId, latest, latestApproved, sponsorWallData, type AssetView } from '../lib/assets';

type DelStatus = { label: string; tone: 'ok' | 'warn' | 'info' | 'neutral' };

function deliverableStatus(s: AppState, views: AssetView[], so: Sponsor, ev: EventId, key: string, kind?: string): DelStatus {
  const hasLogo = !!(so.logoLightId || so.logoDarkId);
  if (!hasLogo) return { label: 'Waiting for logo', tone: 'warn' };
  if (kind === 'sponsor-post') {
    const v = views.find((x) => x.id === assetId('sponsor-post', ev, so.id));
    if (!v || v.status === 'not_generated') return { label: 'Not generated', tone: 'neutral' };
    if (v.status === 'approved') return { label: s.schedule.some((p) => p.assetId === v.id) ? 'Approved · scheduled' : 'Approved', tone: 'ok' };
    if (v.status === 'in_review') return { label: 'In review', tone: 'info' };
    return { label: 'Updating', tone: 'warn' };
  }
  if (kind === 'sponsor-wall') {
    const rec = s.assets[assetId('sponsor-wall', ev, ev)];
    const has = (d: unknown) => !!d && (d as { tiers: { tier: Tier; sponsors: { name: string }[] }[] }).tiers.some((t) => t.tier === so.tier && t.sponsors.some((x) => x.name === so.name));
    if (has(latestApproved(rec)?.data)) return { label: 'Approved · on LED', tone: 'ok' };
    const l = latest(rec);
    if (l?.status === 'in_review' && has(l.data)) return { label: 'In review', tone: 'info' };
    return { label: 'Flagged for regeneration', tone: 'warn' };
  }
  if (kind === 'session-wall') {
    const walls = views.filter((v) => v.kind === 'session-wall' && v.eventId === ev);
    const ok = walls.filter((v) => (v.approved?.data as { presentedBy?: { name: string } | null })?.presentedBy?.name === so.name).length;
    return ok === walls.length ? { label: `On all ${walls.length} walls`, tone: 'ok' } : { label: `${ok} of ${walls.length} walls approved`, tone: 'info' };
  }
  void key;
  return { label: 'Queued (generator not in prototype)', tone: 'neutral' };
}

export function SponsorPortal() {
  const s = useAppState();
  return s.role === 'sponsor' ? <SponsorSelf /> : <SponsorTeam />;
}

/* ---------------- sponsorship team view ---------------- */

function SponsorTeam() {
  const s = useAppState();
  const views = useViews();
  const [creating, setCreating] = useState(false);
  const [open, setOpen] = useState<string | null>(null);
  const editable = s.role === 'sponsorship';
  return (
    <div className="page">
      <PageHead
        title="Sponsors"
        sub="Sponsorship owns sponsors and tiers. Sponsors upload their own logos and files through their portal."
        actions={
          editable ? (
            <button className="btn primary" onClick={() => setCreating(true)}>
              <Icon name="plus" /> New sponsor
            </button>
          ) : (
            <ReadOnlyNote>Read only</ReadOnlyNote>
          )
        }
      />
      <div className="sponsor-grid">
        {s.sponsors.map((so) => {
          const dels = so.eventIds.flatMap((ev) => TIER_DELIVERABLES[so.tier].map((d) => deliverableStatus(s, views, so, ev, d.key, d.assetKind)));
          const done = dels.filter((d) => d.tone === 'ok').length;
          const logo = so.logoLightId ? s.images[so.logoLightId] : undefined;
          return (
            <section key={so.id} className={`sponsor-card ${open === so.id ? 'open' : ''}`}>
              <div className="sponsor-card-top">
                <div className="sponsor-logo-box">{logo ? <img src={logo.src} alt="" /> : <span className="muted small">Logo not uploaded</span>}</div>
                <div className="sponsor-card-info">
                  <b>{so.name}</b>
                  <div className="tags">
                    {so.eventIds.map((e) => <EventTag key={e} id={e} size="sm" />)}
                    {editable ? (
                      <select className="inline-select" value={so.tier} onChange={(e) => setSponsorTier(so.id, e.target.value as Tier)}>
                        {TIERS.map((t) => <option key={t}>{t}</option>)}
                      </select>
                    ) : (
                      <span className={`tier tier-${so.tier}`}>{so.tier}</span>
                    )}
                  </div>
                </div>
              </div>
              <div className="progress">
                <i style={{ width: `${(done / Math.max(1, dels.length)) * 100}%` }} />
              </div>
              <div className="sponsor-card-foot">
                <span className="muted small">{done} of {dels.length} deliverables done</span>
                <button className="btn ghost sm" onClick={() => setOpen(open === so.id ? null : so.id)}>
                  {open === so.id ? 'Hide' : 'Deliverables'}
                </button>
              </div>
              {open === so.id && <DeliverableList so={so} />}
            </section>
          );
        })}
      </div>
      {creating && <NewSponsor onClose={() => setCreating(false)} />}
    </div>
  );
}

function NewSponsor({ onClose }: { onClose: () => void }) {
  const [f, setF] = useState({ name: '', tier: 'Gold' as Tier, eventIds: ['IBW'] as EventId[], contactName: '', contactEmail: '' });
  const valid = f.name.trim() && f.eventIds.length;
  return (
    <Drawer
      open
      onClose={onClose}
      title="New sponsor"
      subtitle="Creates the sponsor and sends them a private link to upload logos and brand files."
      footer={
        <>
          <button className="btn ghost" onClick={onClose}>Cancel</button>
          <button
            className="btn primary"
            disabled={!valid}
            onClick={() => {
              const id = createSponsor({ ...f, name: f.name.trim(), contactName: f.contactName || 'Sponsor contact', contactEmail: f.contactEmail || 'brand@sponsor.example' });
              onClose();
              toast(`${f.name} created at ${f.tier}. Upload link sent (mock).`, 'ok', {
                label: 'Open as this sponsor',
                run: () => {
                  setActingSponsor(id);
                  setRole('sponsor');
                },
              });
            }}
          >
            Create sponsor
          </button>
        </>
      }
    >
      <div className="form">
        <label className="field">
          <span>Company name</span>
          <input autoFocus value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} placeholder="e.g. Quillstone Digital" />
        </label>
        <div className="field">
          <span>Tier</span>
          <div className="seg">
            {TIERS.map((t) => (
              <button key={t} className={f.tier === t ? 'on' : ''} onClick={() => setF({ ...f, tier: t })}>
                {t}
              </button>
            ))}
          </div>
          <div className="muted small" style={{ marginTop: 6 }}>
            {f.tier} includes: {TIER_DELIVERABLES[f.tier].map((d) => d.label.toLowerCase()).join(', ')}.
          </div>
        </div>
        <div className="field">
          <span>Events</span>
          <div className="checks-inline">
            {EVENTS.map((e) => (
              <label key={e.id} className="checkbox">
                <input
                  type="checkbox"
                  checked={f.eventIds.includes(e.id)}
                  onChange={(ev) => setF({ ...f, eventIds: ev.target.checked ? [...f.eventIds, e.id] : f.eventIds.filter((x) => x !== e.id) })}
                />
                <span>{e.fullName}</span>
              </label>
            ))}
          </div>
        </div>
        <div className="field-row">
          <label className="field">
            <span>Contact name</span>
            <input value={f.contactName} onChange={(e) => setF({ ...f, contactName: e.target.value })} />
          </label>
          <label className="field">
            <span>Contact email</span>
            <input value={f.contactEmail} onChange={(e) => setF({ ...f, contactEmail: e.target.value })} />
          </label>
        </div>
      </div>
    </Drawer>
  );
}

function DeliverableList({ so }: { so: Sponsor }) {
  const s = useAppState();
  const views = useViews();
  return (
    <div className="deliverables">
      {so.eventIds.map((ev) => (
        <div key={ev}>
          {so.eventIds.length > 1 && <EventTag id={ev} size="sm" />}
          <ul>
            {TIER_DELIVERABLES[so.tier].map((d) => {
              const st = deliverableStatus(s, views, so, ev, d.key, d.assetKind);
              return (
                <li key={d.key}>
                  <span className={`del-dot ${st.tone}`} />
                  <div className="list-main">
                    <div>{d.label}</div>
                    <div className="muted small">{d.format}</div>
                  </div>
                  <Pill tone={st.tone}>{st.label}</Pill>
                </li>
              );
            })}
          </ul>
        </div>
      ))}
    </div>
  );
}

/* ---------------- sponsor's own view ---------------- */

function SponsorSelf() {
  const s = useAppState();
  const so = s.sponsors.find((x) => x.id === s.actingSponsorId);
  if (!so) return <div className="page">Pick a sponsor in the top bar.</div>;
  const ev = so.eventIds[0]!;
  const light = so.logoLightId ? s.images[so.logoLightId] : undefined;
  const dark = so.logoDarkId ? s.images[so.logoDarkId] : undefined;
  const logoForPost = so.logoLightId ?? so.logoDarkId;
  return (
    <div className="page">
      <PageHead
        title={so.name}
        sub="Upload your logos and brand files once. Everything we produce for you is generated from them and approved by our team."
      />
      <div className="sponsor-self">
        <div className="sponsor-self-main">
          <section className="panel">
            <div className="panel-head">
              <h2>Your package</h2>
              <span className="tags">
                {so.eventIds.map((e) => <EventTag key={e} id={e} size="sm" />)}
                <span className={`tier tier-${so.tier}`}>{so.tier}</span>
              </span>
            </div>
            <div className="muted small pad-x">Your tier is set by the IBW sponsorship team ({'Nikhil Bose'}). Ask them to change it.</div>
            <DeliverableList so={so} />
          </section>
          <section className="panel">
            <div className="panel-head">
              <h2>Logos</h2>
              <span className="muted small">Light and dark versions</span>
            </div>
            <div className="pad">
              <LogoUpload name={so.name} variant="light" current={light} onPicked={(id) => setSponsorLogo(so.id, 'light', id)} />
              <LogoUpload name={so.name} variant="dark" current={dark} onPicked={(id) => setSponsorLogo(so.id, 'dark', id)} />
            </div>
          </section>
          <section className="panel">
            <div className="panel-head">
              <h2>Brand guidelines</h2>
            </div>
            <div className="pad row-between">
              <span>{so.guidelinesFile ? <><Icon name="check" size={14} /> {so.guidelinesFile}</> : <span className="muted">Not uploaded yet</span>}</span>
              <button className="btn sm" onClick={() => setSponsorGuidelines(so.id, `${so.name.toLowerCase().replace(/\s+/g, '-')}-brand-guidelines.pdf`)}>
                <Icon name="upload" size={14} /> Upload PDF (sample)
              </button>
            </div>
          </section>
        </div>
        <aside className="sponsor-self-preview">
          <div className="preview-label">How you’ll appear</div>
          {logoForPost ? (
            <>
              <AssetPreview kind="sponsor-post" data={{ t: 'sponsor-post', eventId: ev, name: so.name, tier: so.tier, logoId: logoForPost }} images={s.images} width={300} className="shadowed" />
              <div className="muted small center">Welcome post · 1080×1080</div>
              <AssetPreview kind="sponsor-wall" data={sponsorWallData(s, ev)} images={s.images} width={300} className="shadowed" />
              <div className="muted small center">{ev} sponsor wall · LED 4608×1536</div>
            </>
          ) : (
            <div className="empty small">Upload a logo to see your welcome post and your place on the LED sponsor wall.</div>
          )}
        </aside>
      </div>
    </div>
  );
}

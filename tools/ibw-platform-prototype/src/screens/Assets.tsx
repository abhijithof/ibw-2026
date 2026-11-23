import { useState } from 'react';
import type { AssetKind, AssetState, AssetVersion, EventId } from '../types';
import { useAppState, useUi, toast } from '../store/store';
import { generateNow, markDownloaded, regenerate } from '../store/actions';
import { can } from '../roles';
import { navigate } from '../router';
import { useViews } from '../hooks';
import { KIND_META, type AssetView } from '../lib/assets';
import { downloadAssetPng } from '../lib/exportAsset';
import { AssetPreview } from '../components/AssetRender';
import { Drawer, Empty, EventTag, PageHead, Pill, Segmented, StatusPill, STATUS_LABEL } from '../components/ui';
import { Icon } from '../components/Icon';
import { relTime } from '../lib/dates';
import { TEAM_BY_ID } from '../mock/team';

type KindFilter = 'all' | 'speaker' | 'card' | 'wall' | 'sponsor';
const KIND_GROUPS: Record<KindFilter, AssetKind[] | null> = {
  all: null,
  speaker: ['speaker-post-portrait', 'speaker-post-square'],
  card: ['speaker-card'],
  wall: ['session-wall'],
  sponsor: ['sponsor-post', 'sponsor-wall'],
};

export async function downloadVersion(v: AssetView, ver: AssetVersion, images: Parameters<typeof downloadAssetPng>[2]) {
  const meta = KIND_META[v.kind];
  const name = `${v.eventId}_${v.kind}_${v.refId}_v${ver.v}_${meta.w}x${meta.h}.png`;
  try {
    await downloadAssetPng(v.kind, ver.data, images, name);
    markDownloaded(v.id, ver.v);
    toast(`Downloaded ${name}`, 'ok');
  } catch {
    toast('Export failed in this browser. Try again.', 'warn');
  }
}

export function Assets({ query }: { query: URLSearchParams }) {
  const s = useAppState();
  const views = useViews();
  const ui = useUi();
  const isOps = s.role === 'operations';
  const [mode, setMode] = useState<'all' | 'ready'>(query.get('view') === 'ready' || isOps ? 'ready' : 'all');
  const [ev, setEv] = useState<EventId | 'all'>((query.get('event') as EventId) || 'all');
  const [kind, setKind] = useState<KindFilter>('all');
  const [status, setStatus] = useState<AssetState | 'all'>((query.get('status') as AssetState) || 'all');
  const [open, setOpen] = useState<string | null>(null);

  const flagged = views.filter((v) => v.status === 'needs_regen');
  const filtered = views.filter(
    (v) =>
      (ev === 'all' || v.eventId === ev) &&
      (!KIND_GROUPS[kind] || KIND_GROUPS[kind]!.includes(v.kind)) &&
      (status === 'all' || v.status === status),
  );
  const flaggedInView = filtered.filter((v) => v.status === 'needs_regen' && !ui.regenerating.includes(v.id));
  const openView = views.find((v) => v.id === open);

  return (
    <div className="page">
      <PageHead
        title={mode === 'ready' ? 'Approved files' : 'Generated assets'}
        sub={
          mode === 'ready'
            ? 'Only approved versions can be downloaded. When an approved file is replaced by a newer approved version, it is marked “New version”.'
            : 'Rendered from shared data in each event’s brand style. When data changes, affected assets are flagged and regenerated as a new version for review.'
        }
        actions={
          <Segmented
            value={mode}
            onChange={setMode}
            options={[
              { value: 'all', label: 'All assets' },
              { value: 'ready', label: 'Ready for download' },
            ]}
          />
        }
      />

      {mode === 'all' ? (
        <>
          <div className="toolbar">
            <div className="filters">
              <Segmented
                value={ev}
                onChange={setEv}
                options={[{ value: 'all', label: 'All events' }, { value: 'IBW', label: 'IBW' }, { value: 'IIF', label: 'IIF' }, { value: 'FAF', label: 'FAF' }]}
              />
              <select value={kind} onChange={(e) => setKind(e.target.value as KindFilter)}>
                <option value="all">All types</option>
                <option value="speaker">Speaker posts</option>
                <option value="card">Speaker cards (PIP)</option>
                <option value="wall">Session walls (3:1)</option>
                <option value="sponsor">Sponsor posts + walls</option>
              </select>
              <select value={status} onChange={(e) => setStatus(e.target.value as AssetState | 'all')}>
                <option value="all">Any status</option>
                {(Object.keys(STATUS_LABEL) as AssetState[]).map((k) => (
                  <option key={k} value={k}>
                    {STATUS_LABEL[k]} ({views.filter((v) => v.status === k).length})
                  </option>
                ))}
              </select>
            </div>
            <div className="toolbar-right">
              {can.regenerate(s.role) && flaggedInView.length > 0 && (
                <button className="btn primary" onClick={() => regenerate(flaggedInView.map((v) => v.id))}>
                  <Icon name="refresh" /> Regenerate {flaggedInView.length} flagged
                </button>
              )}
              {!can.regenerate(s.role) && flagged.length > 0 && <span className="muted small">{flagged.length} flagged · Design or Programming can regenerate</span>}
            </div>
          </div>
          {filtered.length === 0 && <Empty title="Nothing matches these filters" />}
          <div className="asset-grid">
            {filtered.map((v) => (
              <AssetCard key={v.id} v={v} busy={ui.regenerating.includes(v.id)} onOpen={() => setOpen(v.id)} />
            ))}
          </div>
        </>
      ) : (
        <ReadyList onOpen={setOpen} />
      )}

      {openView && <AssetDetail v={openView} onClose={() => setOpen(null)} />}
    </div>
  );
}

function AssetCard({ v, busy, onOpen }: { v: AssetView; busy: boolean; onOpen: () => void }) {
  const s = useAppState();
  const wide = v.kind === 'session-wall' || v.kind === 'sponsor-wall';
  const shown = v.status === 'needs_regen' || v.status === 'not_generated' ? v.data : v.latest!.data;
  return (
    <button className={`asset-card ${wide ? 'wide' : ''} as-${v.status}`} onClick={onOpen}>
      <div className="asset-thumb">
        <AssetPreview kind={v.kind} data={shown} images={s.images} width={wide ? 440 : v.kind === 'speaker-post-portrait' ? 176 : 200} />
        {busy && (
          <div className="thumb-busy">
            <Icon name="refresh" className="spin" /> Rendering…
          </div>
        )}
      </div>
      <div className="asset-meta">
        <div className="asset-title ellipsis">{v.title}</div>
        <div className="asset-sub">
          <EventTag id={v.eventId} size="sm" />
          <span className="muted small">{KIND_META[v.kind].short}</span>
          {v.latest && <span className="muted small">v{v.latest.v}</span>}
        </div>
        <StatusPill status={v.status} />
      </div>
    </button>
  );
}

function ReadyList({ onOpen }: { onOpen: (id: string) => void }) {
  const s = useAppState();
  const views = useViews();
  const [busy, setBusy] = useState<string | null>(null);
  const approved = views.filter((v) => v.approved);
  const fresh = approved.filter((v) => (v.record?.downloadedV ?? 0) < v.approved!.v);
  const groups: { label: string; items: AssetView[] }[] = [
    { label: 'LED · session walls', items: approved.filter((v) => v.kind === 'session-wall') },
    { label: 'LED · sponsor walls', items: approved.filter((v) => v.kind === 'sponsor-wall') },
    { label: 'LED · speaker PIP cards', items: approved.filter((v) => v.kind === 'speaker-card') },
    { label: 'Social', items: approved.filter((v) => KIND_META[v.kind].group === 'social') },
  ];
  return (
    <>
      <div className="ready-banner">
        <Icon name="download" />
        <div>
          <b>{fresh.length} file{fresh.length === 1 ? '' : 's'} with a new approved version</b>
          <div className="muted small">Shown first in each group. Downloading clears the badge.</div>
        </div>
      </div>
      {groups.map((g) => (
        <section key={g.label} className="panel ready-group">
          <div className="panel-head">
            <h2>{g.label}</h2>
            <span className="muted small">{g.items.length} approved</span>
          </div>
          <ul className="list">
            {[...g.items]
              .sort((a, b) => Number((b.record?.downloadedV ?? 0) < b.approved!.v) - Number((a.record?.downloadedV ?? 0) < a.approved!.v))
              .map((v) => {
                const ap = v.approved!;
                const isNew = (v.record?.downloadedV ?? 0) < ap.v;
                const pending = v.latest && v.latest !== ap ? v.latest : null;
                const wide = v.kind === 'session-wall' || v.kind === 'sponsor-wall';
                return (
                  <li key={v.id} className={`list-row ready-row ${isNew ? 'is-new' : ''}`}>
                    <button className="ready-thumb" onClick={() => onOpen(v.id)}>
                      <AssetPreview kind={v.kind} data={ap.data} images={s.images} width={wide ? 186 : 70} />
                    </button>
                    <div className="list-main">
                      <div className="ellipsis">
                        {v.title} {isNew && ap.v > 1 && <Pill tone="info">New version</Pill>}
                      </div>
                      <div className="muted small">
                        <EventTag id={v.eventId} size="sm" /> {KIND_META[v.kind].format} · v{ap.v} approved by {ap.reviewedBy} {ap.reviewedAt ? relTime(ap.reviewedAt) : ''}
                      </div>
                      {pending && (
                        <div className="small warn-text">
                          v{pending.v} is {pending.status === 'in_review' ? 'in review' : 'being revised'}; v{ap.v} stays the official file until approved.
                        </div>
                      )}
                      {!pending && v.status === 'needs_regen' && <div className="small warn-text">Data changed; a new version will follow. v{ap.v} stays official until then.</div>}
                    </div>
                    {can.download(s.role) ? (
                      <button
                        className={`btn sm ${isNew ? 'primary' : ''}`}
                        disabled={busy === v.id}
                        onClick={async () => {
                          setBusy(v.id);
                          await downloadVersion(v, ap, s.images);
                          setBusy(null);
                        }}
                      >
                        <Icon name={busy === v.id ? 'refresh' : 'download'} size={14} className={busy === v.id ? 'spin' : ''} />
                        {busy === v.id ? 'Exporting…' : 'Download PNG'}
                      </button>
                    ) : (
                      <span className="muted small">view only</span>
                    )}
                  </li>
                );
              })}
          </ul>
        </section>
      ))}
    </>
  );
}

function AssetDetail({ v, onClose }: { v: AssetView; onClose: () => void }) {
  const s = useAppState();
  const ui = useUi();
  const [busy, setBusy] = useState(false);
  const meta = KIND_META[v.kind];
  const wide = v.kind === 'session-wall' || v.kind === 'sponsor-wall';
  const shown = v.status === 'needs_regen' || v.status === 'not_generated' ? v.data : v.latest!.data;
  const regenerating = ui.regenerating.includes(v.id);
  return (
    <Drawer
      open
      onClose={onClose}
      width={wide ? 940 : 720}
      title={v.title}
      subtitle={
        <>
          {meta.label} · {meta.format}
        </>
      }
      footer={
        <>
          {v.status === 'in_review' && (
            <button className="btn" onClick={() => navigate(`/review?id=${encodeURIComponent(v.id)}`)}>
              <Icon name="eye" /> Open in review
            </button>
          )}
          {can.download(s.role) && v.approved && (
            <button
              className="btn"
              disabled={busy}
              onClick={async () => {
                setBusy(true);
                await downloadVersion(v, v.approved!, s.images);
                setBusy(false);
              }}
            >
              <Icon name="download" /> {busy ? 'Exporting…' : `Download v${v.approved.v} (approved)`}
            </button>
          )}
          {can.regenerate(s.role) && (v.status === 'needs_regen' || v.status === 'not_generated') && (
            <button
              className="btn primary"
              disabled={regenerating}
              onClick={() => (v.status === 'not_generated' ? generateNow([v.id]) : regenerate([v.id]))}
            >
              <Icon name="refresh" className={regenerating ? 'spin' : ''} /> {regenerating ? 'Rendering…' : v.status === 'not_generated' ? 'Generate' : 'Regenerate as new version'}
            </button>
          )}
        </>
      }
    >
      <div className="detail-status">
        <EventTag id={v.eventId} />
        <StatusPill status={v.status} />
        {v.record && <span className="muted small">Approver: {TEAM_BY_ID[v.record.approver]?.name}</span>}
      </div>
      {v.status === 'needs_regen' && (
        <div className="notice warn">
          <Icon name="alert" />
          <div>
            The data behind this asset changed. Preview below shows the <b>new data</b>. {v.approved && <>The approved v{v.approved.v} stays locked and in use until a new version is approved.</>}
          </div>
        </div>
      )}
      <div className="detail-preview">
        <AssetPreview kind={v.kind} data={shown} images={s.images} width={wide ? 880 : v.kind === 'speaker-card' ? 640 : 420} className="shadowed" />
      </div>
      <h4 className="section-label">Versions</h4>
      {!v.record?.versions.length && <div className="muted small">No versions yet.</div>}
      <ol className="versions">
        {[...(v.record?.versions ?? [])].reverse().map((ver) => (
          <li key={ver.v} className={`version v-${ver.status}`}>
            <span className="version-n">v{ver.v}</span>
            <div className="list-main">
              <div>
                {ver.status === 'approved' && <><Icon name="lock" size={12} /> Approved by {ver.reviewedBy}</>}
                {ver.status === 'in_review' && <>Waiting for {TEAM_BY_ID[v.record!.approver]?.name}</>}
                {ver.status === 'superseded' && <>Superseded{ver.reviewedBy ? ` · was approved by ${ver.reviewedBy}` : ''}</>}
                {ver.status === 'changes_requested' && <>Changes requested by {ver.reviewedBy}: “{ver.note}”</>}
              </div>
              <div className="muted small">
                {ver.reason} · generated {relTime(ver.createdAt)} by {ver.createdBy}
              </div>
            </div>
          </li>
        ))}
      </ol>
    </Drawer>
  );
}

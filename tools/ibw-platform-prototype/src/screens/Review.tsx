import { useEffect, useState } from 'react';
import { useAppState } from '../store/store';
import { approve, requestChanges, setApprover } from '../store/actions';
import { useViews, useWidth } from '../hooks';
import { can } from '../roles';
import { KIND_META, describeDiff, type AssetView } from '../lib/assets';
import { AssetPreview } from '../components/AssetRender';
import { Empty, EventTag, PageHead, Pill, Segmented } from '../components/ui';
import { Icon } from '../components/Icon';
import { APPROVER_IDS, ROLE_LABEL, TEAM_BY_ID } from '../mock/team';
import { relTime } from '../lib/dates';

type Tab = 'waiting' | 'changes' | 'approved';

export function Review({ focus }: { focus: string | null }) {
  const s = useAppState();
  const views = useViews();
  const [tab, setTab] = useState<Tab>('waiting');
  const lists: Record<Tab, AssetView[]> = {
    waiting: views
      .filter((v) => v.status === 'in_review')
      .sort((a, b) => Number(b.changedSinceApproval) - Number(a.changedSinceApproval) || b.latest!.createdAt - a.latest!.createdAt),
    changes: views.filter((v) => v.status === 'changes_requested'),
    approved: views
      .filter((v) => v.status === 'approved' && v.latest?.reviewedAt)
      .sort((a, b) => (b.latest!.reviewedAt ?? 0) - (a.latest!.reviewedAt ?? 0))
      .slice(0, 20),
  };
  const list = lists[tab];
  const [sel, setSel] = useState<string | null>(focus ?? list[0]?.id ?? null);

  // keep a valid selection when items leave the list (e.g. after approving)
  useEffect(() => {
    if (!list.some((v) => v.id === sel)) setSel(list[0]?.id ?? null);
  }, [list, sel]);

  const current = list.find((v) => v.id === sel) ?? null;

  return (
    <div className="page page-review">
      <PageHead
        title="Review queue"
        sub="Every asset with a name, face or logo waits for a named approver. Approved versions are locked; later changes arrive here as a new version with before/after."
        actions={
          <Segmented
            value={tab}
            onChange={(t) => {
              setTab(t);
              setSel(lists[t][0]?.id ?? null);
            }}
            options={[
              { value: 'waiting', label: <>Waiting <span className="seg-count">{lists.waiting.length}</span></> },
              { value: 'changes', label: <>Changes requested <span className="seg-count">{lists.changes.length}</span></> },
              { value: 'approved', label: 'Recently approved' },
            ]}
          />
        }
      />
      <div className="review">
        <div className="review-list">
          {list.length === 0 && <Empty title={tab === 'waiting' ? 'Queue is clear' : 'Nothing here'}>{tab === 'waiting' ? 'New and changed assets will show up here.' : null}</Empty>}
          {list.map((v) => (
            <button key={v.id} className={`review-item ${v.id === sel ? 'on' : ''}`} onClick={() => setSel(v.id)}>
              <div className="review-thumb">
                <AssetPreview kind={v.kind} data={v.latest!.data} images={s.images} width={v.kind.endsWith('wall') ? 96 : 40} />
              </div>
              <div className="list-main">
                <div className="ellipsis">{v.title}</div>
                <div className="review-item-meta">
                  <EventTag id={v.eventId} size="sm" />
                  <span className="muted small">{KIND_META[v.kind].short} · v{v.latest!.v}</span>
                  {v.changedSinceApproval && <span className="changed-dot" title="Changed after approval">changed</span>}
                </div>
              </div>
            </button>
          ))}
        </div>
        <div className="review-detail">{current ? <ReviewDetail key={current.id} v={current} /> : <Empty title="Select an item" />}</div>
      </div>
    </div>
  );
}

function ReviewDetail({ v }: { v: AssetView }) {
  const s = useAppState();
  const [note, setNote] = useState('');
  const [asking, setAsking] = useState(false);
  const after = v.latest!;
  const before = v.approved && v.approved !== after ? v.approved : undefined;
  const meta = KIND_META[v.kind];
  const wide = v.kind.endsWith('wall');
  const approver = TEAM_BY_ID[v.record!.approver]!;
  const canAct = s.role === approver.role && after.status === 'in_review';
  const diffs = describeDiff(before?.data, after.data);
  const [ref, cw] = useWidth<HTMLDivElement>();
  const wallW = Math.min(760, cw);
  const postW = before ? Math.min(v.kind === 'speaker-card' ? 360 : 300, Math.floor((cw - 22) / 2)) : Math.min(v.kind === 'speaker-card' ? 560 : 380, cw);

  return (
    <div className="rd" ref={ref}>
      <div className="rd-head">
        <div>
          <div className="rd-title">{v.title}</div>
          <div className="muted small">
            <EventTag id={v.eventId} size="sm" /> {meta.label} · {meta.format} · v{after.v} generated {relTime(after.createdAt)}
          </div>
        </div>
        <div className="rd-approver">
          <span className="muted small">Approver</span>
          {can.reassignApprover(s.role) && after.status === 'in_review' ? (
            <select value={approver.id} onChange={(e) => setApprover(v.id, e.target.value)}>
              {APPROVER_IDS.map((id) => (
                <option key={id} value={id}>
                  {TEAM_BY_ID[id]!.name} · {ROLE_LABEL[TEAM_BY_ID[id]!.role]}
                </option>
              ))}
            </select>
          ) : (
            <b>{approver.name}</b>
          )}
        </div>
      </div>

      <div className="rd-changes">
        <span className="section-label">{before ? `What changed since v${before.v}` : 'New asset'}</span>
        <ul>
          {diffs.map((d, i) => (
            <li key={i}>{d}</li>
          ))}
        </ul>
      </div>

      <div className={`compare ${wide ? 'stacked' : 'side'}`}>
        {before && (
          <figure>
            <figcaption>
              <span className="cap-tag before">Before · v{before.v}</span>
              <span className="muted small">
                <Icon name="lock" size={12} /> approved by {before.reviewedBy}, still the live version
              </span>
            </figcaption>
            <AssetPreview kind={v.kind} data={before.data} images={s.images} width={wide ? wallW : postW} className="shadowed" />
          </figure>
        )}
        <figure>
          <figcaption>
            <span className="cap-tag after">{before ? `After · v${after.v}` : `v${after.v}`}</span>
            <span className="muted small">{after.status === 'approved' ? `approved by ${after.reviewedBy}` : 'waiting for approval'}</span>
          </figcaption>
          <AssetPreview kind={v.kind} data={after.data} images={s.images} width={wide ? wallW : postW} className="shadowed" />
        </figure>
      </div>

      {after.status === 'in_review' && (
        <div className="rd-actions">
          {asking ? (
            <div className="ask">
              <input autoFocus placeholder="What needs to change? e.g. photo is of a different person" value={note} onChange={(e) => setNote(e.target.value)} />
              <button className="btn ghost" onClick={() => setAsking(false)}>Cancel</button>
              <button
                className="btn"
                disabled={!note.trim()}
                onClick={() => {
                  requestChanges(v.id, note.trim());
                  setAsking(false);
                  setNote('');
                }}
              >
                Send back
              </button>
            </div>
          ) : (
            <>
              <div className="muted small rd-who">
                {canAct ? (
                  <>
                    You are <b>{approver.name}</b>. Approving locks v{after.v}
                    {before ? ` and replaces v${before.v} as the official file` : ''}.
                  </>
                ) : (
                  <>
                    <Icon name="lock" size={12} /> Waiting for <b>{approver.name}</b>. Switch role to {ROLE_LABEL[approver.role]} to approve.
                  </>
                )}
              </div>
              <button className="btn" disabled={!canAct} onClick={() => setAsking(true)}>
                Request changes
              </button>
              <button className="btn primary" disabled={!canAct} onClick={() => approve(v.id)}>
                <Icon name="check" /> Approve as {approver.name.split(' ')[0]}
              </button>
            </>
          )}
        </div>
      )}
      {after.status === 'approved' && (
        <div className="notice ok">
          <Icon name="lock" /> Approved by {after.reviewedBy} {after.reviewedAt ? relTime(after.reviewedAt) : ''}. Locked: later data changes create a new version.
        </div>
      )}
      {after.status === 'changes_requested' && (
        <div className="notice warn">
          <Icon name="alert" /> {after.reviewedBy} asked for changes: “{after.note}”. Fix the data (e.g. the speaker re-uploads a photo) and a new version is generated.
          <Pill tone="warn">v{after.v}</Pill>
        </div>
      )}
    </div>
  );
}

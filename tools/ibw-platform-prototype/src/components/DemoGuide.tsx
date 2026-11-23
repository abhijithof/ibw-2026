import { useEffect, useState, type ReactNode } from 'react';
import type { AppState, Role } from '../types';
import { getState, setUi, useAppState, useUi } from '../store/store';
import { setActingSpeaker, setActingSponsor, setRole } from '../store/actions';
import { navigate } from '../router';
import { Icon } from './Icon';
import { ROLE_LABEL } from '../mock/team';
import { SEED_SPONSORS } from '../mock/sponsors';
import { latest } from '../lib/assets';

interface Step {
  text: ReactNode;
  role?: Role;
  go?: string | ((s: AppState) => string);
  prep?: () => void;
  done?: (s: AppState) => boolean;
}

interface Flow {
  id: number;
  title: string;
  why: string;
  steps: Step[];
}

const leelaIds = ['speaker-post-portrait|IBW|sp-leela', 'speaker-post-square|IBW|sp-leela', 'speaker-card|IBW|sp-leela'];
const wallIds = ['session-wall|IBW|ibw-102', 'session-wall|IBW|ibw-202'];

function newestSponsorWithoutLogo(s: AppState) {
  const created = s.sponsors.filter((x) => !SEED_SPONSORS.some((y) => y.id === x.id));
  const pick = [...created].reverse().find((x) => !x.logoLightId || !x.logoDarkId) ?? created[created.length - 1];
  return pick ?? s.sponsors.find((x) => x.id === 'so-bramble')!;
}

const FLOWS: Flow[] = [
  {
    id: 1,
    title: 'Speaker confirmed → post on the calendar',
    why: 'Speakers enter details once; assets are generated and nothing goes out without approval.',
    steps: [
      {
        text: <>Become <b>Speaker · Leela Ferreira</b>. Programming already put her on “Tokenised funds”, but she hasn’t sent details.</>,
        role: 'speaker',
        prep: () => setActingSpeaker('sp-leela'),
        go: '/speaker',
      },
      {
        text: <>Upload a photo. Try the <b>Too small</b> and <b>Black &amp; white</b> samples to show the checks, then pick <b>Good photo</b>.</>,
      },
      {
        text: <>Show the live preview and switch the brand tabs. Tick <b>“spelled correctly”</b> and click <b>Submit</b>.</>,
        done: (s) => s.speakers.find((x) => x.id === 'sp-leela')?.status === 'submitted',
      },
      {
        text: <>Become <b>Design &amp; marketing</b>. In Review queue, Leela’s card and posts are waiting for Ananya Rao. <b>Approve</b> each one.</>,
        role: 'design',
        go: '/review',
        done: (s) => leelaIds.every((id) => latest(s.assets[id])?.status === 'approved'),
      },
      {
        text: <>Open <b>Auto-poster</b>. Her posts were scheduled automatically (mock only).</>,
        role: 'design',
        go: '/poster',
        done: (s) => s.schedule.some((p) => p.assetId.endsWith('|sp-leela')),
      },
    ],
  },
  {
    id: 2,
    title: 'Late agenda change (hero demo)',
    why: 'One change in the agenda updates every wall it touches, with before/after review.',
    steps: [
      {
        text: <>Become <b>Programming</b>. In Shared data → Sessions, find “Tokenised funds”. Click <b>Move</b> next to Arjun Khanna and pick “Market structure and liquidity”.</>,
        role: 'programming',
        go: '/data/sessions',
        done: (s) => !!s.sessions.find((x) => x.id === 'ibw-202')?.speakerIds.includes('sp-arjun'),
      },
      {
        text: <>A notice says <b>2 session walls</b> are affected. Click <b>Regenerate now</b> (or Assets → “Needs regeneration”).</>,
        go: '/assets?status=needs_regen',
        done: (s) => wallIds.every((id) => (latest(s.assets[id])?.v ?? 1) >= 2),
      },
      {
        text: <>Become <b>Design &amp; marketing</b> → Review queue. Each wall shows <b>before / after</b> and what changed. <b>Approve</b> both.</>,
        role: 'design',
        go: '/review',
        done: (s) => wallIds.every((id) => { const l = latest(s.assets[id]); return !!l && l.v >= 2 && l.status === 'approved'; }),
      },
      {
        text: <>Become <b>Operations</b> → Assets. The updated walls are marked <b>New version</b>. Click <b>Download PNG</b> (4608×1536).</>,
        role: 'operations',
        go: '/assets?view=ready',
        done: (s) => wallIds.every((id) => (s.assets[id]?.downloadedV ?? 0) >= 2),
      },
      {
        text: <>Optional: Shared data → <b>History</b> shows who moved Arjun and when, with <b>Undo</b>.</>,
        role: 'programming',
        go: '/data/history',
      },
    ],
  },
  {
    id: 3,
    title: 'New sponsor → logo → flagged assets',
    why: 'Sponsorship owns tiers, sponsors own their logos, and affected assets are flagged.',
    steps: [
      {
        text: <>Become <b>Sponsorship team</b>. Click <b>New sponsor</b>, e.g. “Quillstone Digital”, tier <b>Gold</b>, event IBW.</>,
        role: 'sponsorship',
        go: '/sponsor',
        done: (s) => s.sponsors.length > SEED_SPONSORS.length,
      },
      {
        text: <>Become <b>Sponsor</b> (signed in as the new sponsor). Upload a <b>light</b> and a <b>dark</b> logo. Try the 600px PNG to show the warning.</>,
        role: 'sponsor',
        prep: () => setActingSponsor(newestSponsorWithoutLogo(getState()).id),
        go: '/sponsor',
        done: (s) => s.sponsors.some((x) => !SEED_SPONSORS.some((y) => y.id === x.id) && x.logoLightId && x.logoDarkId),
      },
      {
        text: <>The <b>Gold deliverables</b> list updates. The IBW sponsor wall is now flagged and the welcome post is in review.</>,
      },
      {
        text: <>Become <b>Design &amp; marketing</b> → Assets. <b>Regenerate</b> the IBW sponsor wall, then approve both in Review queue.</>,
        role: 'design',
        go: '/assets?status=needs_regen',
        done: (s) => latest(s.assets['sponsor-wall|IBW|IBW'])?.status === 'approved' && (latest(s.assets['sponsor-wall|IBW|IBW'])?.v ?? 1) >= 2,
      },
    ],
  },
  {
    id: 4,
    title: 'After the event: share kits',
    why: 'Session videos become clips per speaker, each with a private download page.',
    steps: [
      {
        text: <>Become <b>Design &amp; marketing</b> → Share kits. On “Market structure and liquidity” click <b>Cut clips</b>, then <b>Send links</b>.</>,
        role: 'design',
        go: '/kits',
        done: (s) => s.clipsProcessed.includes('ibw-202'),
      },
      {
        text: <>Become <b>Speaker · Priya Natarajan</b> → My share kit. Her clips are listed with durations and downloads.</>,
        role: 'speaker',
        prep: () => setActingSpeaker('sp-priya'),
        go: '/kits',
      },
      {
        text: <>Open her <b>private link</b>. This is the page the speaker gets by email, with no login.</>,
        go: (s) => '/kit/' + (s.speakers.find((x) => x.id === 'sp-priya')?.shareToken ?? ''),
      },
    ],
  },
];

export function DemoGuide() {
  const ui = useUi();
  const s = useAppState();
  const [flowId, setFlowId] = useState(2);
  const [ticked, setTicked] = useState<Record<string, boolean>>({});
  const [min, setMin] = useState(false);
  const [listMode, setListMode] = useState(false);
  const [explicit, setExplicit] = useState<number | null>(null);
  const flow = FLOWS.find((f) => f.id === flowId)!;
  const doneFlags = flow.steps.map((st, i) => st.done?.(s) ?? ticked[`${flow.id}-${i}`] ?? false);
  const doneKey = doneFlags.join(',');

  // when the step being shown gets completed, move on to the next open step
  useEffect(() => {
    if (explicit !== null && doneFlags[explicit]) setExplicit(null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [doneKey]);

  if (!ui.guideOpen) return null;
  const firstOpen = doneFlags.findIndex((d) => !d);
  const idx = explicit ?? (firstOpen === -1 ? flow.steps.length - 1 : firstOpen);
  const allDone = firstOpen === -1;

  const run = (st: Step) => {
    if (st.role && getState().role !== st.role) setRole(st.role);
    st.prep?.();
    if (st.go) navigate(typeof st.go === 'function' ? st.go(getState()) : st.go);
  };

  if (min) {
    return (
      <button className="guide-pill" onClick={() => setMin(false)}>
        <Icon name="book" /> Demo guide · Flow {flowId}
      </button>
    );
  }

  const renderStep = (st: Step, i: number) => {
    const key = `${flow.id}-${i}`;
    const done = doneFlags[i];
    return (
      <li key={key} className={`${done ? 'done' : ''} ${!listMode ? 'single' : ''}`}>
        <button
          className="guide-check"
          title={st.done ? 'Ticks itself when done' : 'Tick when done'}
          onClick={() => !st.done && setTicked((t) => ({ ...t, [key]: !t[key] }))}
        >
          {done ? <Icon name="check" size={13} /> : i + 1}
        </button>
        <div className="guide-step-body">
          <div>{st.text}</div>
          {(st.go || st.role || st.prep) && (
            <button className="guide-go" onClick={() => run(st)}>
              {st.role ? `Go as ${ROLE_LABEL[st.role]}` : 'Go'}
              <Icon name="arrow" size={13} />
            </button>
          )}
          {!st.done && !listMode && !done && (
            <button className="guide-tick" onClick={() => setTicked((t) => ({ ...t, [key]: true }))}>
              Mark done
            </button>
          )}
        </div>
      </li>
    );
  };

  return (
    <aside className={`guide ${listMode ? 'list' : ''}`}>
      <header className="guide-head">
        <div className="guide-title">
          <Icon name="book" />
          Demo guide
        </div>
        <div className="guide-tabs">
          {FLOWS.map((f) => (
            <button
              key={f.id}
              className={f.id === flowId ? 'on' : ''}
              title={f.title}
              onClick={() => {
                setFlowId(f.id);
                setExplicit(null);
              }}
            >
              {f.id}
            </button>
          ))}
        </div>
        <div className="guide-head-actions">
          <button className={`btn ghost icon-only sm ${listMode ? 'active' : ''}`} title={listMode ? 'Show one step' : 'Show all steps'} onClick={() => setListMode((m) => !m)}>
            <Icon name="review" size={14} />
          </button>
          <button className="btn ghost icon-only sm" title="Minimise" onClick={() => setMin(true)}>
            <Icon name="chevron" size={14} />
          </button>
          <button className="btn ghost icon-only sm" title="Close" onClick={() => setUi({ guideOpen: false })}>
            <Icon name="x" size={14} />
          </button>
        </div>
      </header>
      <div className="guide-flow">
        <div className="guide-flow-title">{flow.title}</div>
        {listMode && <div className="muted small">{flow.why}</div>}
      </div>
      {listMode ? (
        <ol className="guide-steps">{flow.steps.map(renderStep)}</ol>
      ) : (
        <>
          <ol className="guide-steps">{renderStep(flow.steps[idx]!, idx)}</ol>
          <footer className="guide-nav">
            <div className="guide-dots">
              {flow.steps.map((_, i) => (
                <button key={i} className={`${doneFlags[i] ? 'done' : ''} ${i === idx ? 'on' : ''}`} onClick={() => setExplicit(i)} aria-label={`Step ${i + 1}`} />
              ))}
              <span className="muted small">{allDone ? 'Flow complete' : `Step ${idx + 1} of ${flow.steps.length}`}</span>
            </div>
            <div className="guide-arrows">
              <button className="btn ghost icon-only sm" disabled={idx === 0} onClick={() => setExplicit(idx - 1)} aria-label="Previous step">
                <Icon name="arrow" size={14} className="flip" />
              </button>
              <button className="btn ghost icon-only sm" disabled={idx === flow.steps.length - 1} onClick={() => setExplicit(idx + 1)} aria-label="Next step">
                <Icon name="arrow" size={14} />
              </button>
            </div>
          </footer>
        </>
      )}
      {listMode && <footer className="guide-foot muted small">“Reset demo data” in the top bar restarts every flow.</footer>}
    </aside>
  );
}

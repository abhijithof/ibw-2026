import { forwardRef, type ReactNode } from 'react';
import type { AssetKind, EventId, RenderData, StoredImage, WallSpeaker } from '../types';
import { EVENT_BY_ID } from '../mock/events';
import { KIND_META } from '../lib/assets';
import { initials } from '../lib/hash';

type Images = Record<string, StoredImage>;

function EventMark({ eventId }: { eventId: EventId }) {
  const ev = EVENT_BY_ID[eventId];
  return (
    <div className="A-mark">
      <span className="A-mark-name">{ev.name}</span>
      <span className="A-mark-year">2027</span>
    </div>
  );
}

function Meta({ eventId }: { eventId: EventId }) {
  const ev = EVENT_BY_ID[eventId];
  return (
    <div className="A-meta">
      <span>{ev.tagline}</span>
      <span>
        {ev.city} · {ev.dates}
      </span>
    </div>
  );
}

function Photo({ id, name, images, className = '' }: { id: string | null; name: string; images: Images; className?: string }) {
  const img = id ? images[id] : undefined;
  return (
    <div className={`A-photo ${className}`}>
      {img ? (
        <img src={img.src} alt="" draggable={false} />
      ) : (
        <div className="A-photo-empty">
          <span>{initials(name)}</span>
          <small>Photo pending</small>
        </div>
      )}
      <div className="A-photo-tint" />
    </div>
  );
}

function Logo({ id, name, images }: { id: string | null; name: string; images: Images }) {
  const img = id ? images[id] : undefined;
  return img ? <img className="A-logo" src={img.src} alt={name} draggable={false} /> : <span className="A-logo-text">{name}</span>;
}

function Bg() {
  return (
    <>
      <div className="A-bg" />
      <div className="A-pattern" />
    </>
  );
}

function SpeakerPost({ data, images, square }: { data: Extract<RenderData, { t: 'speaker' }>; images: Images; square: boolean }) {
  return (
    <>
      <Bg />
      <div className="A-top">
        <EventMark eventId={data.eventId} />
        <Meta eventId={data.eventId} />
      </div>
      <Photo id={data.photoId} name={data.name} images={images} className="A-photo-main" />
      <div className="A-text">
        <div className="A-eyebrow">{square ? 'Joining us on stage' : 'Speaker'}</div>
        <div className="A-name">{data.name}</div>
        <div className="A-role">
          {data.title}
          <span className="A-co">{data.company}</span>
        </div>
      </div>
    </>
  );
}

function SpeakerCard({ data, images }: { data: Extract<RenderData, { t: 'speaker' }>; images: Images }) {
  return (
    <>
      <Bg />
      <Photo id={data.photoId} name={data.name} images={images} className="A-photo-main" />
      <div className="A-text">
        <div className="A-eyebrow">Now speaking</div>
        <div className="A-name">{data.name}</div>
        <div className="A-role">
          {data.title}
          <span className="A-co">{data.company}</span>
        </div>
      </div>
      <div className="A-corner">
        <EventMark eventId={data.eventId} />
      </div>
    </>
  );
}

function WallTile({ s, images }: { s: WallSpeaker; images: Images }) {
  return (
    <div className="W-tile">
      <Photo id={s.photoId} name={s.name} images={images} className="W-photo" />
      <div className="W-name">{s.name}</div>
      <div className="W-role">{s.title}</div>
      <div className="W-co">{s.company}</div>
    </div>
  );
}

function SessionWall({ data, images }: { data: Extract<RenderData, { t: 'wall' }>; images: Images }) {
  const n = Math.max(1, data.speakers.length);
  return (
    <>
      <Bg />
      <div className="W-left">
        <EventMark eventId={data.eventId} />
        <div className="W-when">
          <span>{data.dayLabel}</span>
          <span>{data.time}</span>
          <span>{data.stage}</span>
        </div>
        <div className="W-title">{data.title}</div>
        {data.presentedBy && (
          <div className="W-presented">
            <span>Presented by</span>
            <Logo id={data.presentedBy.logoId} name={data.presentedBy.name} images={images} />
          </div>
        )}
      </div>
      <div className={`W-speakers n${Math.min(n, 4)}`}>
        {data.speakers.length === 0 && <div className="W-empty">Speakers to be announced</div>}
        {data.speakers.map((s) => (
          <WallTile key={s.id} s={s} images={images} />
        ))}
      </div>
    </>
  );
}

function SponsorPost({ data, images }: { data: Extract<RenderData, { t: 'sponsor-post' }>; images: Images }) {
  return (
    <>
      <Bg />
      <div className="A-top">
        <EventMark eventId={data.eventId} />
        <Meta eventId={data.eventId} />
      </div>
      <div className="SP-eyebrow">Welcome, our {data.tier} sponsor</div>
      <div className="SP-panel">
        <Logo id={data.logoId} name={data.name} images={images} />
      </div>
      <div className="SP-foot">{data.name}</div>
    </>
  );
}

function SponsorWall({ data, images }: { data: Extract<RenderData, { t: 'sponsor-wall' }>; images: Images }) {
  return (
    <>
      <Bg />
      <div className="W-left">
        <EventMark eventId={data.eventId} />
        <div className="W-title">With thanks to our partners</div>
        <Meta eventId={data.eventId} />
      </div>
      <div className="SW-tiers">
        {data.tiers.map((t) => (
          <div key={t.tier} className={`SW-row swt-${t.tier}`}>
            <div className="SW-label">{t.tier}</div>
            <div className="SW-logos">
              {t.sponsors.map((s) => (
                <div key={s.name} className="SW-tile">
                  <Logo id={s.logoId} name={s.name} images={images} />
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </>
  );
}

/** Renders an asset at its native pixel size. */
export const AssetNative = forwardRef<HTMLDivElement, { kind: AssetKind; data: RenderData; images: Images }>(function AssetNative(
  { kind, data, images },
  ref,
) {
  const meta = KIND_META[kind];
  let body: ReactNode = null;
  if (data.t === 'speaker') {
    body = kind === 'speaker-card' ? <SpeakerCard data={data} images={images} /> : <SpeakerPost data={data} images={images} square={kind === 'speaker-post-square'} />;
  } else if (data.t === 'wall') body = <SessionWall data={data} images={images} />;
  else if (data.t === 'sponsor-post') body = <SponsorPost data={data} images={images} />;
  else body = <SponsorWall data={data} images={images} />;
  return (
    <div ref={ref} className={`A ev-${data.eventId} k-${kind}`} style={{ width: meta.w, height: meta.h }}>
      {body}
    </div>
  );
});

/** Scales a native-size asset down to `width` CSS pixels. */
export const AssetPreview = forwardRef<
  HTMLDivElement,
  { kind: AssetKind; data: RenderData; images: Images; width: number; className?: string }
>(function AssetPreview({ kind, data, images, width, className = '' }, ref) {
  const meta = KIND_META[kind];
  const scale = width / meta.w;
  return (
    <div className={`scaled ${className}`} style={{ width, height: Math.round(meta.h * scale) }}>
      <div style={{ transform: `scale(${scale})`, transformOrigin: '0 0', width: meta.w, height: meta.h }}>
        <AssetNative ref={ref} kind={kind} data={data} images={images} />
      </div>
    </div>
  );
});

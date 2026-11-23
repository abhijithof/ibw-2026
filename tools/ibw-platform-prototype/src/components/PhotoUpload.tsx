import { useRef, useState } from 'react';
import type { PhotoCheck, StoredImage } from '../types';
import { analyzeLogo, analyzePhoto, readFileAsDataUrl } from '../lib/photoChecks';
import { makeLogoSample, makePhotoSample, type LogoSample, type PhotoSample } from '../lib/samples';
import { storeImage } from '../store/actions';
import { Icon } from './Icon';

export function Checks({ checks }: { checks: PhotoCheck[] }) {
  return (
    <ul className="checks">
      {checks.map((c) => (
        <li key={c.id} className={`check ${c.level}`}>
          <Icon name={c.level === 'ok' ? 'check' : 'alert'} size={14} />
          <div>
            <b>{c.label}</b>
            <span className="muted"> · {c.detail}</span>
          </div>
        </li>
      ))}
    </ul>
  );
}

const PHOTO_SAMPLES: { kind: PhotoSample; label: string }[] = [
  { kind: 'good', label: 'Good photo' },
  { kind: 'small', label: 'Too small' },
  { kind: 'bw', label: 'Black & white' },
  { kind: 'illustration', label: 'Illustration' },
];

/** Photo picker with real in-browser checks. Calls onPicked with the stored image id. */
export function PhotoUpload({ seed, current, onPicked }: { seed: string; current: StoredImage | undefined; onPicked: (imageId: string) => void }) {
  const input = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  async function handle(src: string, fileName: string) {
    setBusy(true);
    setErr(null);
    try {
      const a = await analyzePhoto(src);
      onPicked(storeImage(a, 'photo', fileName));
    } catch (e) {
      setErr((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="upload">
      <div
        className={`dropzone ${busy ? 'busy' : ''}`}
        onClick={() => input.current?.click()}
        onDragOver={(e) => e.preventDefault()}
        onDrop={async (e) => {
          e.preventDefault();
          const f = e.dataTransfer.files[0];
          if (f) handle(await readFileAsDataUrl(f), f.name);
        }}
      >
        {current ? (
          <img className="dz-thumb" src={current.src} alt="" />
        ) : (
          <span className="dz-icon"><Icon name="image" size={22} /></span>
        )}
        <div>
          <b>{busy ? 'Checking photo…' : current ? 'Replace photo' : 'Upload a photo'}</b>
          <div className="muted small">
            {current ? `${current.fileName ?? 'photo'} · ${current.width}×${current.height}px` : 'JPG or PNG, at least 1000px on the short side. Drop a file or click.'}
          </div>
        </div>
        <input
          ref={input}
          type="file"
          accept="image/*"
          hidden
          onChange={async (e) => {
            const f = e.target.files?.[0];
            if (f) handle(await readFileAsDataUrl(f), f.name);
            e.target.value = '';
          }}
        />
      </div>
      <div className="samples">
        <span className="muted small">No file handy? Try a sample:</span>
        {PHOTO_SAMPLES.map((s) => (
          <button
            key={s.kind}
            className="btn sm ghost"
            disabled={busy}
            onClick={async () => {
              const smp = await makePhotoSample(s.kind, seed);
              handle(smp.src, smp.fileName);
            }}
          >
            {s.label}
          </button>
        ))}
      </div>
      {err && <div className="err-text small">{err}</div>}
      {current?.checks && <Checks checks={current.checks} />}
    </div>
  );
}

const LOGO_SAMPLES: { kind: LogoSample; label: string; variant: 'light' | 'dark' }[] = [
  { kind: 'vector-light', label: 'SVG, light', variant: 'light' },
  { kind: 'vector-dark', label: 'SVG, dark', variant: 'dark' },
  { kind: 'lowres', label: '600px PNG from chat', variant: 'dark' },
];

export function LogoUpload({ name, variant, current, onPicked }: { name: string; variant: 'light' | 'dark'; current: StoredImage | undefined; onPicked: (id: string) => void }) {
  const input = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [rejected, setRejected] = useState<{ fileName: string; checks: PhotoCheck[] } | null>(null);
  async function handle(src: string, fileName: string) {
    setBusy(true);
    try {
      const a = await analyzeLogo(src, fileName);
      if (a.checks.some((c) => c.level === 'error')) {
        // too low quality to put on LED or print: show why, keep the current logo
        setRejected({ fileName, checks: a.checks });
        return;
      }
      setRejected(null);
      onPicked(storeImage(a, a.isVector ? 'vector' : 'raster', fileName));
    } finally {
      setBusy(false);
    }
  }
  const samples = LOGO_SAMPLES.filter((s) => s.variant === variant || s.kind === 'lowres');
  return (
    <div className={`logo-upload ${variant}`}>
      <div className="logo-stage" onClick={() => input.current?.click()}>
        {current ? <img src={current.src} alt="" /> : <span className="muted small">{busy ? 'Checking…' : 'Click to upload'}</span>}
        <input
          ref={input}
          type="file"
          accept=".svg,image/svg+xml,image/png,image/jpeg"
          hidden
          onChange={async (e) => {
            const f = e.target.files?.[0];
            if (f) handle(await readFileAsDataUrl(f), f.name);
            e.target.value = '';
          }}
        />
      </div>
      <div className="logo-meta">
        <b>{variant === 'light' ? 'Logo for light backgrounds' : 'Logo for dark backgrounds'}</b>
        <div className="muted small">{current ? current.fileName : 'SVG or PDF preferred. PNG at 2000px+ also works.'}</div>
        <div className="samples">
          {samples.map((s) => (
            <button
              key={s.kind}
              className="btn sm ghost"
              disabled={busy}
              onClick={async () => {
                const smp = await makeLogoSample(s.kind, name);
                handle(smp.src, smp.fileName);
              }}
            >
              {s.label}
            </button>
          ))}
        </div>
        {rejected ? (
          <>
            <div className="err-text small">Not used: {rejected.fileName}</div>
            <Checks checks={rejected.checks} />
          </>
        ) : (
          current?.checks && <Checks checks={current.checks} />
        )}
      </div>
    </div>
  );
}

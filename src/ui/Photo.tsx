import { useEffect, useRef, useState } from 'react';
import { captionNow, savePicture } from '../photo/take';
import { drawCaption, loadFaces } from '../photo/caption';
import { SHAPES, usePhoto } from '../photo/store';
import { useBoot } from '../state/boot';
import { useClock, useView } from '../state/store';
import { CloseIcon, PhotoIcon } from './icons';

/** Clears the screen for a picture, or puts everything back. */
export function togglePhoto() {
  const { over, setOver, notify } = useView.getState();
  if (over === 'photo') return setOver(null);
  const { failure, ready } = useBoot.getState();
  if (failure) return notify('There is no picture to save, because the 3D scene isn’t running.');
  if (ready) setOver('photo');
}

/** Seconds without a touch before the controls leave the picture alone. */
const QUIET = 4;

/** The frame, its caption and the few controls it needs. Everything else on the screen is gone. */
export function PhotoMode() {
  const on = useView((s) => s.over === 'photo');
  return on ? <Finder /> : null;
}

function Finder() {
  const { shape, caption, job } = usePhoto();
  const [quiet, setQuiet] = useState(false);
  const save = useRef<HTMLButtonElement>(null);

  // Whoever came by keyboard starts at the button that matters, and goes back to where they were.
  useEffect(() => {
    const from = document.activeElement;
    if (!(from instanceof HTMLElement) || !from.matches(':focus-visible')) return;
    save.current?.focus();
    return () => {
      requestAnimationFrame(() => from.focus({ preventScroll: true }));
    };
  }, []);

  useEffect(() => {
    let id = 0;
    const wake = () => {
      setQuiet(false);
      clearTimeout(id);
      id = window.setTimeout(() => setQuiet(true), QUIET * 1000);
    };
    wake();
    const kinds = ['pointermove', 'pointerdown', 'keydown', 'focusin'] as const;
    kinds.forEach((k) => window.addEventListener(k, wake));
    return () => {
      clearTimeout(id);
      kinds.forEach((k) => window.removeEventListener(k, wake));
    };
  }, []);

  return (
    <div className="photo" data-quiet={quiet && !job ? '' : undefined}>
      {caption && <Caption />}
      {job && <div className="frame photo__blink" />}
      <div className="photo__bar" role="group" aria-label="Photo mode">
        <button className="ib photo__close" onClick={togglePhoto} aria-label="Leave photo mode" title="Leave photo mode (Esc)"><CloseIcon /></button>
        <div className="photo__shapes" role="group" aria-label="Shape of the picture">
          {SHAPES.map((s) => (
            <button key={s.id} className="view" aria-pressed={shape === s.id} onClick={() => usePhoto.setState({ shape: s.id })}>
              <i style={{ aspectRatio: s.ratio ?? undefined }} data-full={s.ratio === null || undefined} />{s.name}
            </button>
          ))}
        </div>
        <label className="photo__caption-switch">
          <input type="checkbox" role="switch" checked={caption} onChange={(e) => usePhoto.setState({ caption: e.target.checked })} />
          <span>Caption</span>
        </label>
        <button className="cta photo__save" ref={save} onClick={() => void savePicture()} aria-busy={job !== null}>
          <PhotoIcon />{job ? 'Saving…' : 'Save picture'}
        </button>
      </div>
    </div>
  );
}

/** Drawn by the same hand that writes it on the saved picture. */
function Caption() {
  const ref = useRef<HTMLCanvasElement>(null);
  const minute = useClock((s) => Math.floor(s.elapsed / 60));
  const place = useView((s) => `${s.camera} ${s.cutaway} ${s.today}`);
  useEffect(() => {
    const c = ref.current!;
    const draw = () => {
      const { width, height } = c.getBoundingClientRect();
      const unit = window.devicePixelRatio || 1;
      c.width = Math.round(width * unit);
      c.height = Math.round(height * unit);
      const ctx = c.getContext('2d');
      if (ctx && width) drawCaption(ctx, c.width, c.height, c.width / width, captionNow());
    };
    draw();
    void loadFaces().then(draw);
    const seen = new ResizeObserver(draw);
    seen.observe(c);
    return () => seen.disconnect();
  }, [minute, place]);
  return <canvas className="frame photo__caption" ref={ref} aria-hidden="true" />;
}

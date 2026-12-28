import { viewName } from '../cameras/views';
import { isRoom } from '../rooms/info';
import { DEPTH } from '../wreck/words';
import { formatClock, formatDate, shipTime } from '../simulation/clock';
import { useBoot } from '../state/boot';
import { useClock, usePrefs, useView, type ResolvedQuality } from '../state/store';
import { drawCaption, loadFaces, type CaptionInfo } from './caption';
import { usePhoto, type Job } from './store';

/** The long side aimed at, and a ceiling on drawn pixels, so that no graphics card is asked for more than it has. */
const LONG = 3840;
const MOST: Record<ResolvedQuality, number> = { high: 8.4e6, medium: 5.4e6, low: 3e6 };
const MOST_ON_A_PHONE = 5e6;

/** How finely to draw a frame of this size, never more coarsely than the screen does. */
export function finest(w: number, h: number, screen: number, quality: ResolvedQuality, phone: boolean, maxSide: number): number {
  const most = phone ? Math.min(MOST[quality], MOST_ON_A_PHONE) : MOST[quality];
  return Math.max(screen, Math.min(LONG / Math.max(w, h), Math.sqrt(most / (w * h)), maxSide / Math.max(w, h)));
}

export function captionNow(): CaptionInfo {
  const t = useClock.getState().elapsed;
  const { camera, cutaway, today } = useView.getState();
  if (today) return { time: 'Today', half: '', where: `${viewName(camera)}, in the wreck · ${DEPTH.toLocaleString('en-US')} m down`, title: 'Titanic’s Final Hours', kind: 'Drawn from reports of dives' };
  const { hour12, minute, meridiem } = shipTime(t);
  const place = cutaway ? 'Inside the hull' : isRoom(camera) ? viewName(camera) : null;
  return {
    time: `${hour12}:${String(minute).padStart(2, '0')}`,
    half: meridiem,
    where: place ? `${formatDate(t)} · ${place}` : formatDate(t),
    title: 'Titanic’s Final Hours',
    kind: cutaway ? 'Illustrative flooding model' : camera === 'underwater' ? 'Illustrative view' : 'Interactive 3D reconstruction',
  };
}

/** The frame on screen, drawn again as finely as this computer can. */
function finerFrame(): Promise<HTMLCanvasElement> {
  return new Promise((resolve, reject) => {
    const shown = document.querySelector<HTMLCanvasElement>('.canvas canvas');
    if (!shown) return reject(new Error('no scene'));
    const { width, height } = shown.getBoundingClientRect();
    const { dpr } = useBoot.getState();
    const gl = shown.getContext('webgl2');
    const maxSide = Math.min(gl?.getParameter(gl.MAX_TEXTURE_SIZE) ?? 4096, 8192);
    const target = finest(width, height, dpr, usePrefs.getState().resolvedQuality, matchMedia('(pointer: coarse)').matches, maxSide);
    const done = (fn: () => void) => {
      clearTimeout(late);
      if (usePhoto.getState().job === job) usePhoto.setState({ job: null });
      fn();
    };
    const job: Job = {
      dpr: target,
      finer: target / dpr,
      take: (frame) => {
        const out = document.createElement('canvas');
        out.width = frame.width;
        out.height = frame.height;
        const ctx = out.getContext('2d', { alpha: false });
        if (!ctx) return done(() => reject(new Error('no canvas')));
        ctx.drawImage(frame, 0, 0);
        if (usePhoto.getState().caption) drawCaption(ctx, out.width, out.height, target, captionNow());
        done(() => resolve(out));
      },
    };
    const late = setTimeout(() => done(() => reject(new Error('timed out'))), 15_000);
    usePhoto.setState({ job });
  });
}

const nameNow = () => useView.getState().today ? `titanic-wreck-${useView.getState().camera}.jpg` : `titanic-${formatClock(useClock.getState().elapsed, true).toLowerCase().replace(/[^0-9apm]+/g, '-')}.jpg`;

function download(file: File) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(file);
  a.download = file.name;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 60_000);
}

/** Phones keep pictures through their own share sheet. Elsewhere the picture is downloaded. */
export async function savePicture(): Promise<void> {
  if (usePhoto.getState().job) return;
  const { notify, clearNotice } = useView.getState();
  clearNotice();
  try {
    const name = nameNow();
    await loadFaces();
    const picture = await finerFrame();
    const blob = await new Promise<Blob | null>((r) => picture.toBlob(r, 'image/jpeg', 0.95));
    if (!blob) throw new Error('no picture');
    const file = new File([blob], name, { type: 'image/jpeg' });
    if (matchMedia('(pointer: coarse)').matches && navigator.canShare?.({ files: [file] })) {
      try {
        await navigator.share({ files: [file] });
        return;
      } catch (e) {
        if (e instanceof DOMException && e.name === 'AbortError') return;
      }
    }
    download(file);
    notify(`Picture saved: ${picture.width} × ${picture.height}.`);
  } catch (e) {
    console.warn('The picture was not saved.', e);
    notify('The picture couldn’t be saved. Try again, or choose a lower detail in Settings.');
  }
}

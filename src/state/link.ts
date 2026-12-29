import { create } from 'zustand';
import { lookFor } from '../accounts/go';
import { availability, cutawayAvailability, VIEWS } from '../cameras/views';
import { cameraShared } from '../cameras/shared';
import { accountById } from '../data/accounts';
import { nowOnScreen, seekTo, watchTime } from '../map/time';
import { RESCUE_END } from '../map/ships';
import { isRoom } from '../rooms/info';
import { at, formatLate } from '../simulation/clock';
import { DURATION } from '../simulation/constants';
import { getSceneState } from '../simulation/sceneState';
import { useClock, useView, type CameraId } from './store';

/**
 * Links to a moment: ?at=2:16:20&view=staircase&look=… The time and the view can
 * be typed by hand. `look` holds where the visitor stood and which way they
 * faced, and is left out where that is simply how the view opens. `read` opens
 * someone’s account beside it, and on its own it also says when and where.
 * ?at=today&view=staircase is the same room in the wreck.
 */

export type LinkView = CameraId | 'hull' | 'map';
export interface Place {
  t: number;
  view: LinkView;
  look: number[] | null;
  /** An account that is open. */
  read?: string;
  /** The room as it lies in the wreck. Then `t` says nothing. */
  today?: true;
}

const NAMES = ['at', 'view', 'look', 'read'];

/** The same address without the moment it holds. */
export function withoutMoment(address: string): string {
  const url = new URL(address);
  for (const n of NAMES) url.searchParams.delete(n);
  return url.href;
}

/** Ship time as in 2:16, 2:16:20, 23:50 or 11:50pm. Null outside 11:35 PM to 2:20 AM, or 4:15 AM on the map. */
export function readTime(text: string, last: number = DURATION): number | null {
  const m = /^\s*(\d{1,2})[:.](\d{2})(?:[:.](\d{2}))?\s*(am|pm)?\s*$/i.exec(text);
  if (!m) return null;
  const [hour, minute, second] = [Number(m[1]), Number(m[2]), Number(m[3] ?? 0)];
  const half = m[4]?.toLowerCase();
  if (hour > 23 || minute > 59 || second > 59 || (hour === 11 && half === 'am') || (hour < 11 && half === 'pm') || (hour === 12 && half === 'pm')) return null;
  const t = at(hour === 11 ? 23 : hour === 12 ? 0 : hour, minute, second);
  return t <= last ? t : null;
}

export function writeLink({ t, view, look, read, today }: Place): string {
  const time = today ? 'today' : formatLate(t, true).replace(/(:00)? [AP]M$/, '');
  return `?at=${time}&view=${view}${look ? `&look=${look.map((n) => Number(n.toFixed(2))).join(',')}` : ''}${read ? `&read=${read}` : ''}`;
}

/** What a link asks for, or null where it asks for nothing that can be understood. */
export function readLink(search: string): Place | null {
  const q = new URLSearchParams(search);
  const name = q.get('view')?.trim().toLowerCase();
  const t = readTime(q.get('at') ?? '', name === 'map' ? RESCUE_END : DURATION);
  const view: LinkView | undefined = name === 'hull' || name === 'map' ? name : VIEWS.find((v) => v.id === name)?.id;
  const account = accountById(q.get('read')?.trim().toLowerCase() ?? '');
  const spot = (q.get('look') ?? '').split(',').map((n) => (n.trim() ? Number(n) : NaN));
  if (q.get('at')?.trim().toLowerCase() === 'today') return { t: 0, view: isRoom(view) ? view : 'staircase', look: isRoom(view) && spot.every(Number.isFinite) ? spot : null, today: true };
  if (t === null && !view) return account ? { t: account.t, view: account.view, look: lookFor(account), read: account.id } : null;
  return { t: t ?? 0, view: view ?? 'cinematic', look: view && view !== 'map' && spot.every(Number.isFinite) ? spot : null, ...(account && { read: account.id }) };
}

/** Set while the visitor is still at the moment a link brought them to. */
export const useArrival = create<{ t: number | null }>()(() => ({ t: null }));

const viewNow = () => `${useView.getState().camera} ${useView.getState().cutaway} ${useView.getState().over === 'map'} ${useView.getState().today}`;

let forget = () => {};
/** Takes the moment out of the address once time or the view has moved on, so that an old one is not passed on by mistake. */
function forgetLater() {
  forget();
  const then = nowOnScreen();
  const view = viewNow();
  const check = () => {
    if (nowOnScreen() === then && viewNow() === view) return;
    forget();
    useArrival.setState({ t: null });
    history.replaceState(history.state, '', withoutMoment(location.href));
  };
  const stop = [watchTime(check), useView.subscribe(check)];
  forget = () => stop.forEach((f) => f());
}

/** Puts a link in the address bar, for browsers that will not copy it. */
export function showInAddress(query: string): void {
  history.replaceState(history.state, '', query);
  forgetLater();
}

/** Goes to the moment in the address, if there is one. Called once, before anything is drawn. */
export function arrive(): void {
  const place = readLink(location.search);
  if (!place) return;
  const { t, view, look, read, today } = place;
  const v = useView.getState();
  if (today && isRoom(view)) {
    v.visitWreck(view);
    if (look) cameraShared.arriving = { mode: view, look };
    return forgetLater();
  }
  if (read) v.openSheet({ kind: 'account', id: read });
  if (view === 'map') {
    v.setOver('map');
    seekTo(t);
    return forgetLater();
  }
  useClock.getState().seek(t);
  const s = getSceneState(t);
  const a = view === 'hull' ? cutawayAvailability(s) : availability(view, s);
  if (!a.ok) {
    v.setCamera('cinematic');
    v.notify(`${a.reason} Showing Cinematic instead.`);
  } else {
    if (view === 'hull') v.setCutaway(true);
    else v.setCamera(view);
    if (look) cameraShared.arriving = { mode: view === 'hull' ? 'cutaway' : view, look };
  }
  useArrival.setState({ t });
  forgetLater();
}

/** The moment and the view on screen now. */
export function here(): Place {
  const { camera, cutaway, over, sheet, today } = useView.getState();
  const read = sheet?.kind === 'account' ? { read: sheet.id } : {};
  if (today) return { t: Math.floor(useClock.getState().elapsed), view: camera, look: cameraShared.look(), today };
  if (over === 'map') return { t: Math.floor(nowOnScreen()), view: 'map', look: null, ...read };
  return { t: Math.floor(useClock.getState().elapsed), view: cutaway ? 'hull' : camera, look: cameraShared.look(), ...read };
}

export const nameOf = (view: LinkView): string => (view === 'map' ? 'Rescue map' : view === 'hull' ? 'Inside the hull' : VIEWS.find((v) => v.id === view)!.name);

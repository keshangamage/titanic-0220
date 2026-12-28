import { ACCOUNTS, type Account } from '../data/accounts';
import { DURATION } from '../simulation/constants';
import type { LinkView } from '../state/link';

/**
 * Which account belongs on screen. A plain function of the time, the view and
 * the speed, so that going back in time brings the same words back.
 */

/** Whether an account can be shown over this view. From outside, all of the ship can be. */
export function belongsTo(a: Account, view: LinkView): boolean {
  if (view === 'cinematic' || view === 'orbit') return a.view !== 'map';
  return a.view === view;
}

/** Unhurried reading, in real seconds. */
export function readingSeconds(a: Account): number {
  const words = `${a.asked ?? ''} ${a.line}`.trim().split(/\s+/).length;
  return Math.max(6, 3 + words * 0.32);
}

export interface Shown { a: Account; from: number; to: number }

/** At slow speeds a card still stays for this much of the night. */
const LINGER = 45;

/**
 * Several people spoke of the same minute, and time runs faster than anyone can
 * read. Those marked `lead` are placed first, beginning with what can be seen
 * from this view; the rest go where there is room.
 */
export function schedule(view: LinkView, speed: number): Shown[] {
  const need = (a: Account) => readingSeconds(a) * speed;
  const fits = (kept: Account[], a: Account) =>
    kept.every((k) => (k.t <= a.t ? k.t + need(k) <= a.t : a.t + need(a) <= k.t));
  const kept: Account[] = [];
  const list = ACCOUNTS.filter((a) => belongsTo(a, view));
  const own = view === 'cinematic' ? 'orbit' : view;
  for (const lead of [true, false])
    for (const here of [true, false])
      for (const a of list) if (!!a.lead === lead && (a.view === own) === here && fits(kept, a)) kept.push(a);
  kept.sort((a, b) => a.t - b.t);
  return kept.map((a, i) => ({ a, from: a.t, to: Math.min(kept[i + 1]?.t ?? Infinity, a.t + Math.max(LINGER, need(a) * 1.15)) }));
}

const made = new Map<string, Shown[]>();

export function accountAt(t: number, view: LinkView, speed: number): Account | null {
  // After the end, the words of the ending have the screen to themselves.
  if (view !== 'map' && t >= DURATION) return null;
  const key = `${view} ${speed}`;
  let list = made.get(key);
  if (!list) made.set(key, (list = schedule(view, speed)));
  return list.find((s) => t >= s.from && t < s.to)?.a ?? null;
}

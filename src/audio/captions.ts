import type { CueHit, CueId } from './cues';
import type { Levels } from './mix';
import type { AudioFrame, Caption } from './types';

/**
 * Turns what is audible into occasional short lines. Runs whether or not sound
 * is on, so a visitor who keeps it muted still learns what would be heard.
 */

/** Real seconds between any two captions. */
export const CAPTION_GAP = 4.5;
/** Real seconds before the same line may return. */
const REPEAT_GAP = 75;
/** Each rocket is an event of its own, so its line returns sooner. */
const ROCKET_GAP = 25;
/** The lines that matter most may follow another a little sooner. */
const URGENT_GAP = 3;
const URGENT = 5;
/** A cue fainter than this plays without a line: few would notice it. */
const CLEAR = 0.1;
/** A line that has waited longer than this is stale: beds last, endings and one-shots do not. */
const BED_PATIENCE = 10;
const STOP_PATIENCE = 4;
const CUE_PATIENCE = 2.5;
/** A sound must stay away this long to count as ended. The lights flicker before they fail. */
const LINGER = 0.7;

const CUE_LINES: Partial<Record<CueId, string>> = {
  bell: "Three strokes of the lookout's bell",
  telegraph: 'The engine telegraph rings',
  'rocket-launch': 'A distress rocket leaves the boat deck',
  spark: 'The Marconi spark sends a distress call',
  groan: 'The hull groans under strain',
  creak: 'Ropes and davits creak as a boat is lowered',
  oar: 'Oars move in still water',
};

interface Bed {
  key: keyof Levels;
  on: number;
  off: number;
  start: string;
  stop?: string;
  weight: number;
}

/** Lines for continuous sounds, on the way in and, for some, on the way out. */
const BEDS: readonly Bed[] = [
  { key: 'scrape', on: 0.12, off: 0.03, start: 'A long, low grinding along the starboard side', weight: 5 },
  { key: 'tear', on: 0.1, off: 0.03, start: 'Steel tears deep in the hull', weight: 5 },
  { key: 'engine', on: 0.05, off: 0.01, start: 'The beat of the engines', stop: 'The beat of the engines stops', weight: 2 },
  { key: 'steam', on: 0.06, off: 0.02, start: 'Steam roars from the funnel pipes', stop: 'The roar of steam stops. The ship is suddenly quiet', weight: 5 },
  { key: 'hum', on: 0.03, off: 0.008, start: '', stop: 'The electric hum dies with the lights', weight: 5.5 },
  { key: 'flood', on: 0.15, off: 0.05, start: 'Water moves through the hull', weight: 2 },
  { key: 'lap', on: 0.5, off: 0.2, start: 'Water laps against the lifeboat', weight: 1 },
];
const QUIET_LINE = 'Quiet water, and a little wind';

interface Offer {
  /** The bed it announces, so that it can be withdrawn if the sound stops first. */
  key: string;
  text: string;
  weight: number;
  /** Real time after which it is stale. */
  until: number;
  /** Real seconds before it may be said again. */
  rest: number;
}

export class CaptionWriter {
  private now = 0;
  private lastAt = -Infinity;
  private nextId = 1;
  private latched = new Set<string>();
  /** Real time at which each latched bed was last heard. */
  private heard = new Map<string, number>();
  private spoken = new Map<string, number>();
  private queue: Offer[] = [];
  private view = '';
  private wasGone = false;

  /** After a jump: describe what is heard here, and nothing that was skipped. */
  reset(): void {
    this.queue.length = 0;
    this.latched.clear();
    this.wasGone = false;
    // A line heard moments ago need not wait its full term again.
    for (const [text, until] of this.spoken) this.spoken.set(text, Math.min(until, this.now + 12));
  }

  update(f: AudioFrame, view: string, levels: Levels, hits: readonly CueHit[], ended: boolean, dt: number): Caption | null {
    this.now += dt;
    // Pausing freezes the latches, so resuming does not announce it all again.
    if (!f.playing) {
      // The closing line may still be due when the final frame arrives.
      if (ended) return this.release();
      this.queue.length = 0;
      return null;
    }
    // Leaving a view quietens a sound without ending it.
    const sameView = view === this.view;
    this.view = view;

    for (const bed of BEDS) {
      const level = levels[bed.key];
      const on = this.latched.has(bed.key);
      if (level > bed.off) this.heard.set(bed.key, this.now);
      if (!on && level >= bed.on) {
        this.latched.add(bed.key);
        if (bed.start) this.offer(bed.key, bed.start, bed.weight, BED_PATIENCE);
      } else if (on && !sameView && level <= bed.off) {
        this.latched.delete(bed.key);
        this.withdraw(bed.key);
      } else if (on && this.now - (this.heard.get(bed.key) ?? 0) > LINGER) {
        this.latched.delete(bed.key);
        this.withdraw(bed.key);
        if (bed.stop && !f.state.gone) this.offer(`${bed.key} stops`, bed.stop, bed.weight, STOP_PATIENCE);
      }
    }
    if (f.state.gone && !this.wasGone) this.offer('quiet', QUIET_LINE, 6, BED_PATIENCE);
    this.wasGone = f.state.gone;

    for (const hit of hits) {
      const line = CUE_LINES[hit.id];
      if (line && hit.gain >= CLEAR) this.offer(hit.id, line, hit.id === 'groan' ? 1 : 4, CUE_PATIENCE, hit.id === 'rocket-launch' ? ROCKET_GAP : REPEAT_GAP);
    }
    return this.release();
  }

  private offer(key: string, text: string, weight: number, patience: number, rest = REPEAT_GAP): void {
    if ((this.spoken.get(text) ?? -Infinity) > this.now) return;
    this.withdraw(key);
    this.queue.push({ key, text, weight, until: this.now + patience, rest });
  }

  private withdraw(key: string): void {
    const at = this.queue.findIndex((o) => o.key === key);
    if (at >= 0) this.queue.splice(at, 1);
  }

  /** The weightiest line still waiting, if enough time has passed since the last. */
  private release(): Caption | null {
    let best = -1;
    for (let i = this.queue.length - 1; i >= 0; i--) {
      if (this.now > this.queue[i].until) {
        this.queue.splice(i, 1);
        if (best > i) best--;
      } else if (best < 0 || this.queue[i].weight > this.queue[best].weight) best = i;
    }
    if (best < 0) return null;
    const o = this.queue[best];
    const since = this.now - this.lastAt;
    if (since < (o.weight >= URGENT ? URGENT_GAP : CAPTION_GAP)) return null;
    this.queue.splice(best, 1);
    this.lastAt = this.now;
    this.spoken.set(o.text, this.now + o.rest);
    return { id: this.nextId++, text: o.text };
  }
}

import { create } from 'zustand';
import { subscribeWithSelector } from 'zustand/middleware';
import * as clock from '../simulation/clock';
import type { Speed } from '../simulation/constants';

/* ------------------------------------------------------------------ */
/* Historical time. Kept apart from every viewing preference below.    */
/* ------------------------------------------------------------------ */

interface ClockStore extends clock.ClockState {
  /** Goes up on every jump in time, so sound can drop what it was doing. */
  seekEpoch: number;
  tick(realSeconds: number): void;
  play(): void;
  pause(): void;
  toggle(): void;
  seek(t: number): void;
  step(delta: number): void;
  setSpeed(speed: Speed): void;
  restart(): void;
  beginScrub(): void;
  scrubTo(t: number): void;
  endScrub(): void;
}

export const useClock = create<ClockStore>()(
  subscribeWithSelector((set) => {
    /** Applies a transition that moves the clock other than by playing. */
    const jump = (fn: (s: clock.ClockState) => clock.ClockState) =>
      set((s) => {
        const n = fn(s);
        return n.elapsed === s.elapsed ? n : { ...n, seekEpoch: s.seekEpoch + 1 };
      });
    return {
    ...clock.initialClock,
    seekEpoch: 0,
    tick: (dt) => set((s) => clock.tick(s, dt)),
    play: () => jump(clock.play),
    pause: () => set(clock.pause),
    toggle: () => jump(clock.togglePlay),
    seek: (t) => jump((s) => clock.seek(s, t)),
    step: (d) => jump((s) => clock.step(s, d)),
    setSpeed: (v) => set((s) => clock.setSpeed(s, v)),
    restart: () => jump(clock.restart),
    beginScrub: () => set(clock.beginScrub),
    scrubTo: (t) => jump((s) => clock.scrubTo(s, t)),
    endScrub: () => set(clock.endScrub),
    };
  }),
);

/* ------------------------------------------------------------------ */
/* How the visitor is looking.                                         */
/* ------------------------------------------------------------------ */

export type CameraId = 'cinematic' | 'orbit' | 'bridge' | 'crowsnest' | 'lifeboat' | 'underwater' | 'wireless' | 'staircase';
export type Quality = 'auto' | 'high' | 'medium' | 'low';
export type ResolvedQuality = Exclude<Quality, 'auto'>;

export type Sheet =
  | { kind: 'event'; id: string }
  | { kind: 'compartment'; id: string }
  | { kind: 'sources' }
  | { kind: 'events' }
  | { kind: 'settings' }
  | { kind: 'cameras' }
  | { kind: 'rescue' }
  | { kind: 'room' }
  | { kind: 'thing'; id: string }
  | { kind: 'ship'; id: string }
  | { kind: 'ships' }
  | { kind: 'accounts' }
  | { kind: 'account'; id: string }
  | { kind: 'visits'; year?: number }
  | null;

/** The views where one stands in a room, and that can be seen in the wreck as well. */
const isWalk = (id: CameraId) => id === 'bridge' || id === 'wireless' || id === 'staircase';

/** What lies over the ordinary view: the empty frame of photo mode, or the rescue map. */
export type Over = 'photo' | 'map' | null;

/** Panels that make sense over the map as well as over the ship. */
const ANYWHERE = ['settings', 'sources', 'accounts', 'account'];
/** Panels that only mean something while the map is open. */
const ofTheMap = (sheet: Sheet) => sheet?.kind === 'ship' || sheet?.kind === 'ships';

interface ViewStore {
  camera: CameraId;
  /** The view to return to when the cutaway closes. */
  cameraBeforeCutaway: CameraId;
  cutaway: boolean;
  /** The rooms as they lie in the wreck. The night's clock waits meanwhile. */
  today: boolean;
  /** The room of 1912 drawn in lines over the wreck. */
  outline: boolean;
  over: Over;
  sheet: Sheet;
  notice: { id: number; text: string } | null;
  hoverCompartment: string | null;
  setCamera(id: CameraId): void;
  setCutaway(open: boolean): void;
  /** Between 1912 and today. Only means something in a room. */
  setToday(today: boolean): void;
  setOutline(on: boolean): void;
  /** To a room of the wreck from anywhere, whether or not it was still dry at that hour of 1912. */
  visitWreck(room: CameraId): void;
  setOver(over: Over): void;
  openSheet(sheet: Sheet): void;
  notify(text: string): void;
  clearNotice(): void;
  setHoverCompartment(id: string | null): void;
}

let noticeId = 0;

export const useView = create<ViewStore>()(
  subscribeWithSelector((set) => ({
    camera: 'orbit',
    cameraBeforeCutaway: 'orbit',
    cutaway: false,
    today: false,
    outline: false,
    over: null,
    sheet: null,
    notice: null,
    hoverCompartment: null,
    // Choosing a view leaves the map, but a photograph can be taken from any of them.
    setCamera: (camera) =>
      set((s) => ({ camera, cutaway: false, today: s.today && isWalk(camera), hoverCompartment: null, over: s.over === 'map' ? null : s.over, sheet: ofTheMap(s.sheet) ? null : s.sheet })),
    setCutaway: (open) =>
      set((s) =>
        open === s.cutaway && !(open && s.over === 'map')
          ? s
          : open
            ? { cutaway: true, today: false, cameraBeforeCutaway: s.cutaway ? s.cameraBeforeCutaway : s.camera, over: s.over === 'map' ? null : s.over, sheet: ofTheMap(s.sheet) ? null : s.sheet }
            : {
                cutaway: false,
                camera: s.cameraBeforeCutaway,
                hoverCompartment: null,
                sheet: s.sheet?.kind === 'compartment' ? null : s.sheet,
              },
      ),
    setOver: (over) =>
      set((s) => {
        if (over === s.over) return s;
        const sheet = over === 'photo' || ofTheMap(s.sheet) || (over === 'map' && s.sheet && !ANYWHERE.includes(s.sheet.kind)) ? null : s.sheet;
        return { over, sheet, today: s.today && over !== 'map', hoverCompartment: null, notice: over === 'photo' ? null : s.notice };
      }),
    setToday: (today) => set((s) => (today === s.today || (today && (s.cutaway || !isWalk(s.camera))) ? s : { today, over: s.over === 'map' ? null : s.over })),
    setOutline: (outline) => set({ outline }),
    visitWreck: (camera) => set((s) => (isWalk(camera) ? { camera, cutaway: false, today: true, over: null, sheet: null, hoverCompartment: null, notice: null } : s)),
    // Nothing opens over a picture that is being framed.
    openSheet: (sheet) => set((s) => (s.over === 'photo' && sheet ? s : { sheet })),
    notify: (text) => set({ notice: { id: ++noticeId, text } }),
    clearNotice: () => set({ notice: null }),
    setHoverCompartment: (hoverCompartment) => set({ hoverCompartment }),
  })),
);

// Moving the clock is about that night, so it leads back to it.
useClock.subscribe((s) => s.seekEpoch, () => useView.getState().setToday(false));

/* ------------------------------------------------------------------ */
/* Preferences, remembered on this device where storage is available.  */
/* ------------------------------------------------------------------ */

interface Prefs {
  soundOn: boolean;
  volume: number;
  captions: boolean;
  /** Words of survivors, shown as the clock reaches them. */
  accounts: boolean;
  visibilityAssist: boolean;
  reducedMotion: boolean;
  quality: Quality;
  labels: boolean;
}

interface PrefStore extends Prefs {
  resolvedQuality: ResolvedQuality;
  set(patch: Partial<Prefs>): void;
  setResolvedQuality(q: ResolvedQuality): void;
}

const KEY = 'titanic-0220:prefs';

function loadPrefs(): Partial<Prefs> {
  try {
    const raw = JSON.parse(localStorage.getItem(KEY) ?? '{}') as Partial<Prefs>;
    // Sound always starts off: it needs a deliberate gesture on every visit.
    delete raw.soundOn;
    return raw;
  } catch {
    return {};
  }
}

const systemReducedMotion = () =>
  typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;

const defaults: Prefs = {
  soundOn: false,
  volume: 0.8,
  captions: true,
  accounts: true,
  visibilityAssist: false,
  reducedMotion: systemReducedMotion(),
  quality: 'auto',
  labels: true,
};

export const usePrefs = create<PrefStore>()(
  subscribeWithSelector((set, get) => ({
    ...defaults,
    ...loadPrefs(),
    resolvedQuality: 'high',
    set: (patch) => {
      set(patch);
      try {
        const { volume, captions, accounts, visibilityAssist, reducedMotion, quality, labels } = get();
        localStorage.setItem(
          KEY,
          JSON.stringify({ volume, captions, accounts, visibilityAssist, reducedMotion, quality, labels }),
        );
      } catch {
        /* Private windows may refuse storage. The setting still applies now. */
      }
    },
    setResolvedQuality: (resolvedQuality) => set({ resolvedQuality }),
  })),
);

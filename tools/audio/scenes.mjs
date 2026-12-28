const LAYERS = [
  'wash', 'lap', 'wind', 'pressure', 'bow', 'churn', 'engine', 'hum', 'steam', 'scrape', 'flood', 'rumble', 'tear',
];
const SHOTS = ['bell', 'telegraph', 'rocket-launch', 'rocket-burst', 'spark', 'groan', 'creak', 'oar'];

const near = { distance: 40 };
const bridge = { camera: 'bridge', distance: 0 };
const crowsnest = { camera: 'crowsnest', distance: 0 };
const lifeboat = { camera: 'lifeboat', distance: 220, pan: 0.3 };
const underwater = { camera: 'underwater', underwater: true, distance: 60 };
const cutaway = { cutaway: true, distance: 180 };

export const SETS = {
  /** Each sound alone at full drive, for setting LAYER_GAIN and SHOT_GAIN. */
  solo: [
    ...LAYERS.map((solo) => ({ name: `solo-${solo}`, seconds: 14, t: 0, solo })),
    ...SHOTS.map((id) => ({ name: `shot-${id}`, seconds: 5, t: 0, shot: { id, call: 'CQD' } })),
    ...[1, 2, 3, 4, 5].map((variant) => ({ name: `shot-groan-${variant}`, seconds: 5, t: 0, shot: { id: 'groan', variant } })),
  ],
  /** The master chain's own curve. */
  tone: [0.001, 0.01, 0.05, 0.1, 0.2, 0.3, 0.5, 1, 2].map((tone) => ({ name: `tone-${tone}`, seconds: 2, t: 0, tone })),
  /** Moments of the night, as a visitor meets them. */
  scenes: [
    { name: '01-under-way-near', seconds: 12, t: 30, view: near },
    { name: '02-under-way-far', seconds: 12, t: 30, view: { distance: 500 } },
    { name: '03-under-way-bridge', seconds: 12, t: 30, view: bridge },
    { name: '04-under-way-crowsnest', seconds: 12, t: 30, view: crowsnest },
    { name: '05-collision-1x-crowsnest', seconds: 62, t: 251, view: crowsnest },
    { name: '06-collision-10x-bridge', seconds: 14, t: 230, speed: 10, view: bridge },
    { name: '07-steam-near', seconds: 12, t: 1000, view: near },
    { name: '08-steam-bridge', seconds: 12, t: 1000, view: bridge },
    { name: '09-steam-lifeboat', seconds: 12, t: 4400, view: lifeboat },
    { name: '10-steam-stops-10x-near', seconds: 24, t: 4850, speed: 10, view: near },
    { name: '11-flood-cutaway', seconds: 14, t: 900, view: cutaway },
    { name: '12-rocket-near', seconds: 14, t: 5380, view: { distance: 60 } },
    { name: '13-rocket-lifeboat-10x', seconds: 14, t: 5710, speed: 10, view: lifeboat },
    { name: '14-wireless-bridge', seconds: 24, t: 5450, view: bridge },
    { name: '15-lifeboat-late', seconds: 14, t: 8800, view: lifeboat },
    { name: '16-underwater-late', seconds: 14, t: 9450, view: underwater },
    { name: '17-breakup-near', seconds: 40, t: 9708, view: { distance: 60 } },
    { name: '18-breakup-10x-far', seconds: 32, t: 9640, speed: 10, view: { distance: 300 } },
    { name: '19-breakup-cutaway', seconds: 20, t: 9722, view: cutaway },
    { name: '20-gone', seconds: 11, t: 9889, view: { distance: 200 } },
    { name: '21-pause-resume-steam', seconds: 9, t: 1000, view: near, script: [{ at: 3, playing: false }, { at: 6, playing: true }] },
    { name: '22-seek-steam-to-start', seconds: 9, t: 1000, view: near, script: [{ at: 3, seek: 0 }, { at: 6, seek: 1200 }] },
    {
      name: '23-views-in-turn', seconds: 15, t: 2000, view: near,
      script: [
        { at: 3, view: bridge },
        { at: 6, view: { camera: 'orbit', underwater: true, distance: 30 } },
        { at: 9, view: { underwater: false, cutaway: true, distance: 180 } },
        { at: 12, view: { cutaway: false, ...lifeboat } },
      ],
    },
  ],
  /** Edges: places where a click, a leak or a leftover would show. Quiet at the top, so a click stands out. */
  edges: [
    {
      name: 'pause-bridge', seconds: 10, t: 6000, view: bridge,
      script: [2, 3, 4, 5, 5.1, 5.2, 5.3, 7].map((at, i) => ({ at, playing: i % 2 === 1 })),
    },
    { name: 'pause-cutaway', seconds: 8, t: 9730, view: cutaway, script: [{ at: 3, playing: false }, { at: 5, playing: true }] },
    { name: 'pause-steam', seconds: 8, t: 1000, view: near, script: [{ at: 3, playing: false }, { at: 5, playing: true }] },
    { name: 'seek-cutaway', seconds: 10, t: 9736, view: cutaway, script: [{ at: 3, seek: 0 }, { at: 5, seek: 9736 }, { at: 7, seek: 9890 }] },
    {
      name: 'scrub-bridge', seconds: 10, t: 200, view: bridge,
      script: [{ at: 1, playing: false }, ...Array.from({ length: 60 }, (_, k) => ({ at: 1.2 + k * 0.1, seek: 200 + k * 150 })), { at: 7.4, playing: true }],
    },
    { name: 'pause-mid-rocket', seconds: 8, t: 5383, view: { distance: 60 }, script: [{ at: 1.7, playing: false }, { at: 5, playing: true }] },
    { name: 'ending-10x', seconds: 30, t: 9700, speed: 10, view: { distance: 120 } },
    { name: 'ending-1x', seconds: 30, t: 9880, view: { distance: 120 } },
  ],
  /** All of it, at the fastest speed. */
  night: [{ name: 'night-60x', seconds: 170, t: 0, speed: 60, view: near }],
};

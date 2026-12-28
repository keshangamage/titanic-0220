import type { Evidence, EventRecord } from '../data/types';
import { at } from '../simulation/clock';
import { headingAt } from '../simulation/voyage';
import { course, dm, miles, reckon, type Spot } from './geo';

/**
 * Where the other ships were, and what they did, in Titanic’s time. Positions
 * come from their own wireless messages and from the US Navy hydrographer’s
 * memorandum of May 1912. Between them the ships are carried along by dead
 * reckoning. The working is in docs/research/rescue.md.
 */

/** The map goes on after the main clock stops, until the first boat reaches Carpathia. */
export const RESCUE_END = at(4, 15);

/** New York time, which every operator wrote in his log, in Titanic’s: 2 hours 2 minutes ahead. */
export const ny = (h: number, m: number): number => ((h < 12 ? h + 24 : h) * 60 + m + 122 - (23 * 60 + 35)) * 60;

/** Where she lies: the boilers that fell as she broke. */
export const WRECK = dm(41, 43.5, 49, 56.8);
export const SENT_FIRST = dm(41, 44, 50, 24);
/** The position every ship steered for. */
export const SENT = dm(41, 46, 50, 14);
/** Titanic ran on at about 22 knots until the collision. */
const BEFORE = reckon(WRECK, 86, (22 * 300) / 3600);

/** The barrier of ice west of her, drawn from the reports of seven ships. ESTIMATED. */
export const ICE: Spot[] = [
  dm(42, 16, 49, 58), dm(42, 5, 50, 1), dm(41, 54, 50, 3), dm(41, 44, 50, 5), dm(41, 34, 50, 10), dm(41, 24, 50, 15), dm(41, 17, 50, 21),
  dm(41, 18, 50, 28), dm(41, 27, 50, 25), dm(41, 37, 50, 20), dm(41, 46, 50, 14.5), dm(41, 56, 50, 11), dm(42, 6, 50, 8), dm(42, 17, 50, 6),
];

export type Stage = 'before' | 'unaware' | 'heard' | 'coming' | 'halted' | 'there';
export type ShipId = 'titanic' | 'carpathia' | 'californian' | 'mount-temple' | 'birma' | 'frankfurt' | 'baltic' | 'virginian' | 'olympic' | 'cincinnati' | 'cape-race';

interface Record {
  id: ShipId;
  name: string;
  /** Owner, and where she was going. */
  line: string;
  /** Time and place, in order. Straight between them. */
  track: [t: number, at: Spot][];
  /** When she learned of it, turned, and stopped. */
  heard?: number;
  turned?: number;
  /** What to call each time, where the plain words would not be true. */
  says: [from: number, stage: Stage, words: string][];
  evidence: Evidence;
  body: string[];
  caveat?: string;
  sources: EventRecord['sources'];
}

const s = (id: string, supports: string) => ({ id, supports });

/** A run of legs: from one known place, forwards and backwards along steady courses. */
function run(t: number, place: Spot, before: { course: number; knots: number }, after?: { course: number; knots: number; until?: number }): [number, Spot][] {
  const start = reckon(place, before.course + 180, (before.knots * t) / 3600);
  const end = after?.until ?? RESCUE_END;
  const out: [number, Spot][] = [[0, start], [t, place]];
  if (after) out.push([end, reckon(place, after.course, (after.knots * (end - t)) / 3600)]);
  return out;
}

/* Carpathia: 58 miles from the position sent, on a course of 308°. Her reckoning cannot
   have been quite right, since that course would have taken her past the boats, and she
   saw their flare almost straight ahead. She is drawn straight to where she found them. */
const C_TURN = ny(22, 38);
const C_STOP = at(4, 5);
const C_PLACE = reckon(SENT, 128, 58);
export const BOATS = dm(41, 42.4, 49, 56.4);

const M_TURN = ny(22, 40);
const M_PLACE = dm(41, 25, 51, 14);
const M_STOP = at(3, 41);

const B_SAID = ny(0, 25);
const B_TURN = ny(22, 42);
const bPlace = reckon(SENT, 225, 70);
const bTurn = reckon(bPlace, 225, (13 * (B_SAID - B_TURN)) / 3600);

const F_PLACE = dm(39, 47, 52, 10);
const F_KNOWN = ny(22, 25);
const F_TURN = ny(23, 25);
const fTurn = reckon(F_PLACE, 70, (12.5 * (F_TURN - F_KNOWN)) / 3600);

export const SHIPS: Record[] = [
  {
    id: 'titanic', name: 'Titanic', line: 'White Star Line. Southampton to New York', evidence: 'estimated',
    track: [[0, BEFORE], [300, WRECK]],
    says: [[0, 'before', 'Steaming west'], [300, 'before', 'Stopped'], [at(0, 27), 'before', 'Calling for help'], [at(2, 9), 'before', 'The calls have stopped'], [at(2, 20), 'before', 'Sank at 2:20 AM']],
    body: [
      'Her first calls gave a position about 20 miles too far west. Ten minutes later Fourth Officer Boxhall’s correction went out, and every ship steered for that.',
      'It was wrong too. The wreck, found in 1985, lies about 13 miles east of it, on the other side of the ice.',
    ],
    caveat: 'She is shown where the wreck lies. The place she struck is a little farther north, and not known exactly.',
    sources: [s('halpern-chron', 'Both positions sent, and where the wreck lies.'), s('br-wireless', 'The messages, as each ship logged them.')],
  },
  {
    id: 'carpathia', name: 'Carpathia', line: 'Cunard Line. New York to the Mediterranean', evidence: 'estimated',
    heard: ny(22, 35), turned: C_TURN,
    track: [...run(C_TURN, C_PLACE, { course: 88, knots: 13.8 }).slice(0, 2), [C_STOP, BOATS]],
    says: [[0, 'unaware', 'Doesn’t know yet'], [ny(22, 35), 'heard', 'Hears the call'], [C_TURN, 'coming', 'Racing to help'], [C_STOP, 'there', 'Among the lifeboats']],
    body: [
      'Her only wireless operator, Harold Cottam, had called Titanic about some waiting messages. The answer was a call for help. Captain Arthur Rostron turned his ship round at once, called up another watch of stokers, and had blankets, hot drinks and the boats made ready.',
      'She ran through the dark among icebergs, firing rockets to show she was coming. A green flare from lifeboat 2 gave him hope that Titanic was still afloat. She had been gone for 25 minutes.',
    ],
    caveat: 'Rostron worked out 58 miles to the position sent, and the British inquiry gave her speed as 17½ knots. The boats were nearer than that. She is drawn straight to where she found them, about 46 miles at an average of 13 to 14 knots.',
    sources: [
      s('ai-rostron', '58 miles, the course, the flare, the rockets and the icebergs.'), s('halpern-carpathia', 'Her place when she turned, and the five minutes between her clock and Titanic’s.'),
      s('ur-knapp', 'Her position, plotted back from the course.'), s('br-rescue', 'Her speed as the inquiry gave it, and the first boat.'),
    ],
  },
  {
    id: 'californian', name: 'Californian', line: 'Leyland Line. London to Boston', evidence: 'estimated',
    track: [[0, dm(42, 5, 50, 7)]],
    says: [[0, 'halted', 'Stopped by ice'], [at(0, 57), 'halted', 'Sees rockets'], [at(1, 52), 'halted', 'Has not heard']],
    body: [
      'She had stopped for the night at the edge of the ice. Her one wireless operator had gone to bed shortly before the collision, so none of the calls reached her.',
      'Officers on her bridge saw white rockets. The captain was told, and had them try a signal lamp. No answer was made out. The operator was not woken until morning, about three hours after Titanic sank.',
    ],
    caveat: 'She is shown where her captain put her, more than 20 miles from the wreck. The British inquiry did not believe him, and judged that she was no more than eight to ten miles from Titanic. The dashed circle marks that distance. The argument has never ended.',
    sources: [s('ur-distress', 'Her captain’s position, and the American finding.'), s('br-californian', 'The British finding, and what was seen from her bridge.')],
  },
  {
    id: 'mount-temple', name: 'Mount Temple', line: 'Canadian Pacific. To Saint John, New Brunswick', evidence: 'estimated',
    heard: ny(22, 25), turned: M_TURN,
    track: run(M_TURN, M_PLACE, { course: 281, knots: 11 }, { course: 65, knots: 11.5, until: M_STOP }),
    says: [[0, 'unaware', 'Doesn’t know yet'], [ny(22, 25), 'heard', 'Hears the call'], [M_TURN, 'coming', 'On her way'], [M_STOP, 'halted', 'Stopped by ice']],
    body: [
      'She was among the first to hear, and turned back at once with about 50 miles to go. Her operator kept the fullest log of the night.',
      'Before dawn she met heavy ice and stopped, about 14 miles short by her captain’s reckoning. When daylight showed him the ice, Captain James Moore told the American inquiry, he realised that “the Titanic could not have been through that pack of ice”. He was right: the position was wrong.',
    ],
    sources: [s('ai-moore', 'Her position, course and speed, and the ice.'), s('ai-pv-mounttemple', 'Her wireless log.'), s('ur-knapp', 'Her track, as plotted in 1912.')],
  },
  {
    id: 'birma', name: 'Birma', line: 'Russian East Asiatic. New York to Libau', evidence: 'estimated',
    heard: ny(22, 35), turned: B_TURN,
    track: [...run(B_TURN, bTurn, { course: 80, knots: 13 }).slice(0, 2), [RESCUE_END, reckon(bPlace, 45, (13 * (RESCUE_END - B_SAID)) / 3600)]],
    says: [[0, 'unaware', 'Doesn’t know yet'], [ny(22, 35), 'heard', 'Hears the call'], [B_TURN, 'coming', 'On her way']],
    body: ['She turned towards the position sent and kept calling, long after Titanic had gone: “Hope you are safe. We are only 50 miles now.” In the morning the ice lay between her and the boats.'],
    caveat: 'She never gave her position. She is placed from the distances she reported, 70, 50 and 30 miles, the last “S.W.” of Titanic.',
    sources: [s('br-wireless', 'Her messages at 1:58 and 3:24 AM, New York time.'), s('ai-pv-mounttemple', '70 miles off at 12:25 AM, New York time.'), s('ur-knapp', 'Her speed.')],
  },
  {
    id: 'frankfurt', name: 'Frankfurt', line: 'North German Lloyd. Galveston to Bremerhaven', evidence: 'estimated',
    heard: ny(22, 40), turned: F_TURN,
    track: [...run(F_KNOWN, F_PLACE, { course: 70, knots: 12.5 }).slice(0, 2), [F_TURN, fTurn], [RESCUE_END, reckon(fTurn, course(fTurn, SENT), (13 * (RESCUE_END - F_TURN)) / 3600)]],
    says: [[0, 'unaware', 'Doesn’t know yet'], [ny(22, 40), 'heard', 'Hears the call'], [F_TURN, 'coming', 'On her way']],
    body: ['One of the first to answer. Her signals were strong, so Titanic’s operators thought she must be close, but she was about 150 miles away. When she asked “What is the matter with you?”, Phillips lost patience with her.'],
    caveat: 'Her course before she turned is an estimate.',
    sources: [s('ur-distress', 'Her position, and the exchange with Titanic.'), s('ai-pv-mounttemple', 'Her messages, as Mount Temple heard them.'), s('ur-knapp', 'Her speed to the scene.')],
  },
  {
    id: 'virginian', name: 'Virginian', line: 'Allan Line. Halifax to Liverpool', evidence: 'estimated',
    heard: ny(23, 12), turned: ny(23, 30),
    track: run(ny(23, 30), reckon(SENT, 0, 170), { course: 85, knots: 17 }, { course: 180, knots: 17 }),
    says: [[0, 'unaware', 'Doesn’t know yet'], [ny(23, 12), 'heard', 'Hears from Cape Race'], [ny(23, 30), 'coming', 'On her way']],
    body: ['The station at Cape Race passed her the news. She was the last ship to report hearing anything from Titanic: signals “blurred” that “ended abruptly”.'],
    caveat: 'Her own message puts her 170 miles north. The Navy’s chart placed her farther west. Later research doubts that the last signals she heard were Titanic’s.',
    sources: [s('br-wireless', '“Our position 170 miles N. of ‘Titanic.’”'), s('ur-distress', 'The last signals she reported.'), s('halpern-chron', 'The doubt about them.')],
  },
  {
    id: 'baltic', name: 'Baltic', line: 'White Star Line. New York to Liverpool', evidence: 'estimated',
    heard: ny(22, 35), turned: ny(23, 5),
    track: run(ny(23, 5), dm(42, 2, 45, 2), { course: 71, knots: 15.5 }, { course: 266, knots: 16.4 }),
    says: [[0, 'unaware', 'Doesn’t know yet'], [ny(22, 35), 'heard', 'Hears the call'], [ny(23, 5), 'coming', 'On her way']],
    body: ['She had warned Titanic of ice that afternoon. The news reached her through Caronia, and she steamed 134 miles back to the west before Carpathia told her there was nothing left to do.'],
    sources: [s('ur-knapp', 'Where and when she turned.'), s('br-wireless', 'The 134 miles.'), s('br-messages', 'Her ice warning.')],
  },
  {
    id: 'olympic', name: 'Olympic', line: 'White Star Line. New York to Southampton', evidence: 'estimated',
    heard: ny(23, 10), turned: ny(23, 24),
    track: run(ny(23, 24), dm(40, 52, 61, 18), { course: 85, knots: 21 }, { course: 84, knots: 22 }),
    says: [[0, 'unaware', 'Doesn’t know yet'], [ny(23, 10), 'heard', 'Hears the call'], [ny(23, 24), 'coming', 'On her way']],
    body: ['Titanic’s sister ship was about 500 miles away. Her captain asked whether Titanic was steering south to meet them. Titanic answered that the women were being put off in the boats. At 1:52 AM came “Am lighting up all possible boilers as fast as can”.'],
    sources: [s('br-wireless', 'The messages between the two ships, and her position.'), s('ur-distress', 'Her distance.')],
  },
  {
    id: 'cincinnati', name: 'Cincinnati', line: 'Hamburg American Line', evidence: 'estimated',
    heard: ny(23, 5),
    track: [[0, dm(37, 36, 54, 44)]],
    says: [[0, 'unaware', 'Doesn’t know yet'], [ny(23, 5), 'heard', 'Answers the call']],
    body: ['She answered, more than 300 miles to the south-west, but did not turn. Olympic had answered too, and her help was not thought necessary.'],
    caveat: 'Only this one position is known, so she is drawn as if she stood still.',
    sources: [s('halpern-chron', 'Her position, from Ypiranga’s log.'), s('br-wireless', 'Why she did not come. She appears there as D.D.C.')],
  },
  {
    id: 'cape-race', name: 'Cape Race', line: 'Marconi station, Newfoundland', evidence: 'documented',
    heard: ny(22, 25),
    track: [[0, dm(46, 39, 53, 4)]],
    says: [[0, 'unaware', 'Passing on messages'], [ny(22, 25), 'heard', 'Hears the call'], [ny(23, 35), 'heard', 'Loses her signal']],
    body: ['Before the collision Titanic had been sending her passengers’ private telegrams through this station. It heard the first call for help, relayed the news to ships and to the shore, and lost her signals at about 1:37 AM.'],
    sources: [s('br-wireless', 'What the station heard and passed on.'), s('halpern-chron', 'When it lost her.')],
  },
];

export const shipById = (id: string): Record | undefined => SHIPS.find((x) => x.id === id);

/** Heard, or passed the news on, from places that are not known well enough to draw. */
export const OTHERS: { name: string; note: string }[] = [
  { name: 'La Provence', note: 'Heard the first call at 12:27 AM.' },
  { name: 'Ypiranga', note: 'Heard the call repeated ten times and more.' },
  { name: 'Caronia', note: 'About 800 miles to the east. She passed the news to Baltic.' },
  { name: 'Celtic', note: 'Heard Titanic calling Olympic.' },
  { name: 'Asian', note: 'Answered while towing a disabled tanker towards Halifax.' },
];

export function spotAt(ship: Record, t: number): Spot {
  const k = ship.track;
  if (t <= k[0][0]) return k[0][1];
  for (let i = 1; i < k.length; i++) {
    if (t > k[i][0]) continue;
    const [t0, a] = k[i - 1];
    const [t1, b] = k[i];
    const u = (t - t0) / (t1 - t0);
    return { lat: a.lat + (b.lat - a.lat) * u, lon: a.lon + (b.lon - a.lon) * u };
  }
  return k[k.length - 1][1];
}

/** Which way her bow points, degrees true. Stopped, she keeps the way she had. */
export function headingOf(ship: Record, t: number): number {
  if (ship.id === 'titanic' && t >= 300) return headingAt(Math.min(t, 8400));
  // E.N.E. by her compass, which is about north-east true.
  if (ship.id === 'californian') return 45;
  const k = ship.track;
  let last = 90;
  for (let i = 1; i < k.length; i++) {
    if (miles(k[i - 1][1], k[i][1]) > 0.05) last = course(k[i - 1][1], k[i][1]);
    if (t < k[i][0]) break;
  }
  return last;
}

export function saysAt(ship: Record, t: number): { stage: Stage; words: string } {
  let now = ship.says[0];
  for (const x of ship.says) if (x[0] <= t) now = x;
  return { stage: now[1], words: now[2] };
}

/** To where Titanic really was, not to the position sent. */
export const milesOff = (ship: Record, t: number): number => miles(spotAt(ship, t), spotAt(SHIPS[0], t));

/** Exchanges heard between Titanic and each ship, for the lines on the map. From the logs. */
export const CONTACTS: [t: number, id: ShipId][] = [
  [ny(22, 25), 'cape-race'], [ny(22, 25), 'mount-temple'], [ny(22, 35), 'carpathia'], [ny(22, 35), 'birma'], [ny(22, 40), 'frankfurt'], [ny(22, 46), 'frankfurt'],
  [ny(22, 47), 'carpathia'], [ny(22, 51), 'carpathia'], [ny(23, 5), 'cincinnati'], [ny(23, 10), 'olympic'], [ny(23, 15), 'frankfurt'], [ny(23, 20), 'olympic'],
  [ny(23, 24), 'baltic'], [ny(23, 34), 'olympic'], [ny(23, 40), 'olympic'], [ny(23, 45), 'baltic'], [ny(23, 47), 'mount-temple'], [ny(23, 53), 'birma'], [ny(23, 55), 'carpathia'],
];

/** Carpathia’s own rockets: from 2:45 by her clock, every quarter of an hour. */
export const HER_ROCKETS: number[] = [0, 1, 2, 3, 4, 5].map((i) => at(2, 50) + i * 900).filter((t) => t < C_STOP);

export type ShipRecord = Record;

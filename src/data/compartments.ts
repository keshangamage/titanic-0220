import type { Key } from '../simulation/keyframes';
import type { EventRecord } from './types';

/**
 * Sixteen watertight compartments and the fifteen bulkheads between them.
 * Positions derive from the lengths printed in the 1912 British report. Heights
 * of the bulkhead tops are read from a published profile (within about 0.4 m).
 * The working is in docs/research/flooding.md.
 */
export interface Bulkhead {
  id: string;
  x: number;
  /** Top of the watertight plating, metres above the keel. */
  top: number;
  deck: 'D' | 'E';
}

export const BULKHEADS: Bulkhead[] = [
  { id: 'A', x: 115.5, top: 19.2, deck: 'D' },
  { id: 'B', x: 101.8, top: 18.4, deck: 'D' },
  { id: 'C', x: 86.3, top: 14.9, deck: 'E' },
  { id: 'D', x: 70.7, top: 14.5, deck: 'E' },
  { id: 'E', x: 54.3, top: 14.2, deck: 'E' },
  { id: 'F', x: 36.9, top: 14.0, deck: 'E' },
  { id: 'G', x: 19.5, top: 13.9, deck: 'E' },
  { id: 'H', x: 2.1, top: 13.9, deck: 'E' },
  { id: 'J', x: -16.2, top: 13.9, deck: 'E' },
  { id: 'K', x: -27.1, top: 16.6, deck: 'D' },
  { id: 'L', x: -48.2, top: 16.8, deck: 'D' },
  { id: 'M', x: -65.5, top: 16.9, deck: 'D' },
  { id: 'N', x: -84.7, top: 17.1, deck: 'D' },
  { id: 'O', x: -101.2, top: 17.4, deck: 'D' },
  { id: 'P', x: -118.6, top: 17.8, deck: 'D' },
];

export interface Compartment {
  id: string;
  name: string;
  /** For the narrow label under the hull. */
  short: string;
  /** Aft and forward limits, metres forward of midships. */
  x0: number;
  x1: number;
  /** Lowest floor water can stand on, metres above the keel. */
  floor: number;
  purpose: string;
  water: string;
  struck: boolean;
  /**
   * Share of the outside sea level reached inside. ILLUSTRATIVE: fixed where a
   * witness gave a depth, interpolated elsewhere. Never shown as a figure.
   */
  head: Key[];
  sources: EventRecord['sources'];
}

const flooding = { id: 'br-gradual', supports: 'Order in which spaces flooded, as the 1912 report understood it.' };
const early = { id: 'br-flooding', supports: 'Water in the first ten minutes.' };
const wc = { id: 'br-compartments', supports: 'What the space held and where its bulkheads stood.' };
const DRY: Key[] = [[0, 0], [9900, 0]];

export const COMPARTMENTS: Compartment[] = [
  {
    id: 'forepeak', name: 'Forepeak', short: 'Fore-peak', x0: 115.5, x1: 129.5, floor: 0.6, struck: true,
    purpose: 'The narrowest space in the ship, right behind the stem: a trimming tank at the bottom, with small storerooms stacked above it.',
    water: 'The sea entered the tank at once. A lamp trimmer heard air hissing out of it, yet found the storeroom just above still dry. The rest filled later, as the bow went under.',
    head: [[300, 0], [420, 0.2], [900, 0.42], [3900, 0.5], [5100, 0.62], [6000, 0.88], [6600, 0.97], [9900, 1]],
    sources: [{ id: 'bi-hemming', supports: 'Hissing from the tank, and a dry storeroom above it.' }, wc],
  },
  {
    id: 'hold1', name: 'Hold No. 1', short: 'Hold 1', x0: 101.8, x1: 115.5, floor: 1.6, struck: true,
    purpose: 'General cargo lay at the bottom. Firemen, who fed the furnaces, slept on the decks above.',
    water: 'Opened by the collision. The carpenter reported about seven feet of water within minutes, and by midnight it was coming up around the hatch and driving firemen from their bunks.',
    head: [[300, 0], [900, 0.22], [1500, 0.7], [2100, 0.88], [3000, 0.96], [9900, 1]],
    sources: [{ id: 'bi-poingdestre', supports: 'The carpenter’s report of seven feet of water.' }, { id: 'bi-lee', supports: 'Water in the hold at about midnight.' }, early],
  },
  {
    id: 'hold2', name: 'Hold No. 2', short: 'Hold 2', x0: 86.3, x1: 101.8, floor: 1.6, struck: true,
    purpose: 'Cargo below, with crew and third-class cabins above. A spiral stair and a narrow passage led the firemen through here to the boiler rooms.',
    water: 'Opened by the collision. Soon afterwards a man looking down the spiral stair saw water rushing in from the starboard side.',
    head: [[300, 0], [900, 0.27], [1500, 0.52], [2400, 0.74], [3000, 0.94], [3900, 0.98], [9900, 1]],
    sources: [{ id: 'bi-hendrickson', supports: 'Water seen from the firemen’s stair.' }, early],
  },
  {
    id: 'hold3', name: 'Hold No. 3 and mail room', short: 'Hold 3, mail', x0: 70.7, x1: 86.3, floor: 1.6, struck: true,
    purpose: 'Cargo, first-class baggage and the ship’s post office, where clerks sorted mail on the way across. The squash court stood above.',
    water: 'Opened by the collision. About twenty minutes later an officer found the mail room awash to within two feet of the deck above, and rising fast.',
    head: [[300, 0], [900, 0.28], [1500, 0.7], [2400, 0.86], [3300, 0.95], [9900, 1]],
    sources: [{ id: 'bi-boxhall-a', supports: 'Depth of water in the mail room.' }, { id: 'bi-robinson', supports: 'Water on the stair above the mail room.' }, flooding],
  },
  {
    id: 'br6', name: 'Boiler room 6', short: 'Boiler room 6', x0: 54.3, x1: 70.7, floor: 1.6, struck: true,
    purpose: 'The forward boiler room, with four double-ended boilers.',
    water: 'Water burst through the starboard side about two feet above the floor plates as the alarm rang. Ten minutes later it stood about eight feet deep.',
    head: [[300, 0], [900, 0.29], [1500, 0.48], [2400, 0.68], [3300, 0.8], [3900, 0.9], [4800, 0.97], [9900, 1]],
    sources: [{ id: 'bi-barrett', supports: 'Where the water came in, and its depth ten minutes later.' }, early],
  },
  {
    id: 'br5', name: 'Boiler room 5', short: 'Boiler room 5', x0: 36.9, x1: 54.3, floor: 1.6, struck: true,
    purpose: 'Five double-ended boilers. The swimming bath was above.',
    water: 'The damage ended just inside this room, at an empty coal bunker. Pumps kept the floor workable for about an hour. Then, at a time put anywhere from 12:40 to 1:15 AM, a rush of water came through between the boilers. Exactly what gave way is not known.',
    head: [[300, 0], [420, 0.02], [5580, 0.04], [5880, 0.3], [6900, 0.6], [7800, 0.84], [8700, 0.95], [9900, 1]],
    sources: [{ id: 'bi-barrett-b', supports: 'The rush of water, and that its cause was not seen.' }, flooding],
  },
  {
    id: 'br4', name: 'Boiler room 4', short: 'Boiler room 4', x0: 19.5, x1: 36.9, floor: 1.6, struck: false,
    purpose: 'Five double-ended boilers, below the Turkish baths.',
    water: 'This room looked safe at first. More than an hour after the collision, water began rising slowly through the floor. Nobody saw where it came in, and the reason is still debated.',
    head: [[4800, 0], [5100, 0.012], [6000, 0.05], [6300, 0.09], [6900, 0.25], [7800, 0.55], [8700, 0.82], [9300, 0.93], [9700, 0.97]],
    sources: [{ id: 'bi-dillon', supports: 'Water through the floor at about 1:20 AM.' }, { id: 'halpern-br4', supports: 'A small opening, not overflow, as one later explanation.' }],
  },
  {
    id: 'br3', name: 'Boiler room 3', short: 'Boiler room 3', x0: 2.1, x1: 19.5, floor: 1.6, struck: false,
    purpose: 'Five double-ended boilers, with a third-class dining saloon above.',
    water: 'The iceberg didn’t touch it, and it was still dry at about 1:20 AM. No survivor saw it flood. By then the bow was low enough for water to pass over the bulkheads and down stairs and hatches.',
    head: [[7200, 0], [7800, 0.08], [8700, 0.42], [9300, 0.79], [9600, 0.92], [9720, 0.95]],
    sources: [{ id: 'bi-dillon', supports: 'No water aft of boiler room 4 at about 1:20 AM.' }, { id: 'br-observations', supports: 'Water passing over one bulkhead after another.' }],
  },
  {
    id: 'br2', name: 'Boiler room 2', short: 'Boiler room 2', x0: -16.2, x1: 2.1, floor: 1.6, struck: false,
    purpose: 'Five double-ended boilers. Its steam probably helped to keep the pumps and lights running.',
    water: 'Still dry at about 1:20 AM. What happened later is worked out from the ship’s angle and the height of the bulkheads, not from anyone’s account.',
    head: [[8100, 0], [8700, 0.1], [9300, 0.48], [9600, 0.79], [9720, 0.88]],
    sources: [{ id: 'bi-dillon', supports: 'No water aft of boiler room 4 at about 1:20 AM.' }, { id: 'br-observations', supports: 'Water passing over one bulkhead after another.' }],
  },
  {
    id: 'br1', name: 'Boiler room 1', short: 'Boiler room 1', x0: -27.1, x1: -16.2, floor: 1.6, struck: false,
    purpose: 'The shortest boiler room, with five single-ended boilers, next to the engines.',
    water: 'Dry when men passed through at about 1:20 AM. It probably took water only in the last ten or fifteen minutes. The hull parted in this area.',
    head: [[9000, 0], [9300, 0.1], [9600, 0.42], [9720, 0.6]],
    sources: [{ id: 'mfp-2009', supports: 'The hull failing beneath this room.' }, { id: 'bi-dillon', supports: 'Dry at about 1:20 AM.' }],
  },
  {
    id: 'engines', name: 'Reciprocating engine room', short: 'Main engines', x0: -48.2, x1: -27.1, floor: 2.0, struck: false,
    purpose: 'Two four-cylinder steam engines, each as tall as a house, turned the outer propellers.',
    water: 'No water was reported here. After the ship stopped, engineers opened doors from this room to reach pumps farther forward.',
    head: [[9480, 0], [9600, 0.05], [9720, 0.14]],
    sources: [wc, { id: 'bi-dillon', supports: 'Dry at about 1:20 AM.' }],
  },
  {
    id: 'turbine', name: 'Turbine engine room', short: 'Turbine', x0: -65.5, x1: -48.2, floor: 1.6, struck: false,
    purpose: 'Steam that had already passed through the main engines did one last job here, turning the centre propeller.',
    water: 'Dry until the ship broke in two.', head: DRY, sources: [wc],
  },
  {
    id: 'dynamo', name: 'Electric engine room', short: 'Electric plant', x0: -84.7, x1: -65.5, floor: 1.6, struck: false,
    purpose: 'The ship’s power station. Four generating sets lit the ship until about two or three minutes before the end.',
    water: 'Dry until the ship broke in two, which is why the lights lasted so long.', head: DRY,
    sources: [{ id: 'br-electrical', supports: 'The generating sets.' }, { id: 'br-final', supports: 'Lights burning almost to the last.' }],
  },
  {
    id: 'tunnel-fwd', name: 'Shaft tunnels and cold stores', short: 'Cold stores', x0: -101.2, x1: -84.7, floor: 1.6, struck: false,
    purpose: 'The propeller shafts ran through long tunnels here, beneath refrigerated cargo.',
    water: 'Dry until the ship broke in two.', head: DRY, sources: [wc],
  },
  {
    id: 'tunnel-aft', name: 'After shaft tunnels and cargo', short: 'Cargo, shafts', x0: -118.6, x1: -101.2, floor: 1.6, struck: false,
    purpose: 'Cargo space over the last stretch of the propeller shafts, with third-class cabins above.',
    water: 'Dry until the ship broke in two. This part rose out of the sea as the bow went down.', head: DRY, sources: [wc],
  },
  {
    id: 'afterpeak', name: 'After peak', short: 'After-peak', x0: -129.5, x1: -118.6, floor: 1.6, struck: false,
    purpose: 'A small tank and storerooms at the very stern.',
    water: 'Dry until the ship broke in two. The stern above it was the last part of the ship to go.', head: DRY, sources: [wc],
  },
];

/**
 * Six short, separate openings, about three metres above the keel. The number
 * and thinness follow reports of the 1990s sonar work. Exact place and shape are
 * ILLUSTRATIVE. None is aft of boiler room 5's forward bunker.
 */
export const DAMAGE: { x0: number; x1: number; y: number }[] = [
  { x0: 116.8, x1: 119.6, y: 4.2 },
  { x0: 108.2, x1: 110.9, y: 3.7 },
  { x0: 98.6, x1: 102.8, y: 3.4 },
  { x0: 86.9, x1: 94.0, y: 3.2 },
  { x0: 71.8, x1: 81.4, y: 3.0 },
  { x0: 53.7, x1: 67.6, y: 2.9 },
];

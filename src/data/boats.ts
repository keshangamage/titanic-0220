import { at } from '../simulation/clock';
import layout from './ship-layout.json';

export type BoatKind = 'boat_30' | 'boat_cutter' | 'boat_collapsible';

export interface BoatRecord {
  id: string;
  /** When it left the ship, elapsed seconds. ESTIMATED for every boat. */
  launch: number;
  /** The time printed in the 1912 British report, for comparison. */
  inquiry: string;
  kind: BoatKind;
  side: 'port' | 'starboard';
  /** Keel centre as stowed, ship frame. */
  x: number;
  y: number;
  z: number;
  how: 'lowered' | 'floated-off' | 'capsized';
}

/**
 * Launch order and times: Fitch, Layton and Wormstedt, "The Lifeboat Launching
 * Sequence: A New Study" (2026). Studies differ by up to about 20 minutes for
 * some boats.
 */
const SEQUENCE: [id: string, launch: number, inquiry: string, how: BoatRecord['how']][] = [
  ['7', at(0, 40), '12:45', 'lowered'],
  ['5', at(0, 43), '12:55', 'lowered'],
  ['3', at(0, 55), '1:00', 'lowered'],
  ['8', at(1, 0), '1:10', 'lowered'],
  ['1', at(1, 5), '1:10', 'lowered'],
  ['6', at(1, 10), '12:55', 'lowered'],
  ['16', at(1, 20), '1:35', 'lowered'],
  ['14', at(1, 25), '1:30', 'lowered'],
  ['12', at(1, 30), '1:25', 'lowered'],
  ['9', at(1, 32), '1:20', 'lowered'],
  ['11', at(1, 35), '1:25', 'lowered'],
  ['13', at(1, 37), '1:35', 'lowered'],
  ['15', at(1, 38), '1:35', 'lowered'],
  ['2', at(1, 42), '1:45', 'lowered'],
  ['10', at(1, 50), '1:20', 'lowered'],
  ['4', at(1, 50, 40), '1:55', 'lowered'],
  ['C', at(2, 0), '1:40', 'lowered'],
  ['D', at(2, 5), '2:05', 'lowered'],
  ['A', at(2, 15), 'floated off', 'floated-off'],
  ['B', at(2, 15, 20), 'floated off', 'capsized'],
];

/** Stand-in positions, used only if the modelled layout lacks a boat. */
const FALLBACK_X: Record<string, number> = {
  '1': 52, '3': 40, '5': 30, '7': 20, '9': -38, '11': -48, '13': -58, '15': -68,
  '2': 52, '4': 40, '6': 30, '8': 20, '10': -38, '12': -48, '14': -58, '16': -68,
  A: 47, B: 47, C: 52, D: 52,
};

interface LayoutBoat { id: string; kind: string; side: string; x: number; y: number; z: number }
const placed = new Map((layout.boats as LayoutBoat[]).map((b) => [b.id, b]));

export const BOATS: BoatRecord[] = SEQUENCE.map(([id, launch, inquiry, how]) => {
  const m = placed.get(id);
  const n = Number(id);
  const starboard = m ? m.side === 'starboard' : Number.isNaN(n) ? id === 'A' || id === 'C' : n % 2 === 1;
  const kind: BoatKind = Number.isNaN(n) ? 'boat_collapsible' : n <= 2 ? 'boat_cutter' : 'boat_30';
  return {
    id,
    launch,
    inquiry,
    how,
    kind,
    side: starboard ? 'starboard' : 'port',
    x: m?.x ?? FALLBACK_X[id],
    y: m?.y ?? 29.4,
    z: m?.z ?? (starboard ? 11.8 : -11.8),
  };
});

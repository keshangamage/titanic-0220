/** A small amount of navigation. Degrees north and east; nautical miles; degrees true. */
export interface Spot {
  lat: number;
  lon: number;
}

const RAD = Math.PI / 180;

/** From degrees and minutes north and west, as the wireless messages gave them. */
export const dm = (latD: number, latM: number, lonD: number, lonM: number): Spot => ({ lat: latD + latM / 60, lon: -(lonD + lonM / 60) });

/** Great-circle distance. */
export function miles(a: Spot, b: Spot): number {
  const dLat = (b.lat - a.lat) * RAD;
  const dLon = (b.lon - a.lon) * RAD;
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * RAD) * Math.cos(b.lat * RAD) * Math.sin(dLon / 2) ** 2;
  return 2 * 3440.07 * Math.asin(Math.sqrt(h));
}

/** Course that keeps one bearing all the way, as a ship is steered. */
export function course(a: Spot, b: Spot): number {
  const mid = ((a.lat + b.lat) / 2) * RAD;
  return (Math.atan2((b.lon - a.lon) * Math.cos(mid), b.lat - a.lat) / RAD + 360) % 360;
}

/** Where a ship is after steering one course for some miles. Dead reckoning. */
export function reckon(from: Spot, bearing: number, distance: number): Spot {
  const lat = from.lat + (distance * Math.cos(bearing * RAD)) / 60;
  const mid = ((from.lat + lat) / 2) * RAD;
  return { lat, lon: from.lon + (distance * Math.sin(bearing * RAD)) / 60 / Math.cos(mid) };
}

/** The chart is a Mercator one, as the ships’ own were, measured in miles at Titanic’s latitude. */
const ORIGIN: Spot = { lat: 41.725, lon: -49.947 };
const K = Math.cos(ORIGIN.lat * RAD);
const merc = (lat: number) => Math.log(Math.tan(Math.PI / 4 + (lat * RAD) / 2)) / RAD;
const M0 = merc(ORIGIN.lat);
export const toChart = (p: Spot): [x: number, y: number] => [(p.lon - ORIGIN.lon) * 60 * K, -(merc(p.lat) - M0) * 60 * K];
export const fromChart = (x: number, y: number): Spot => ({
  lat: (2 * Math.atan(Math.exp((M0 - y / (60 * K)) * RAD)) - Math.PI / 2) / RAD,
  lon: ORIGIN.lon + x / (60 * K),
});

const part = (v: number, pos: string, neg: string) => {
  const m = Math.round(Math.abs(v) * 60);
  return `${Math.floor(m / 60)}° ${String(m % 60).padStart(2, '0')}′ ${v < 0 ? neg : pos}`;
};
export const spell = (p: Spot): string => `${part(p.lat, 'N', 'S')}, ${part(p.lon, 'E', 'W')}`;

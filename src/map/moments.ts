import { at } from '../simulation/clock';
import { miles } from './geo';
import { milesOff, ny, RESCUE_END, SENT_FIRST, shipById, WRECK, type ShipId } from './ships';

/** The night as the other ships lived it: a title for the clock and a line for the map. */
export interface Moment {
  t: number;
  title: string;
  text: string;
  /** Whose story it is. */
  ship: ShipId;
  /** Named on the timeline where there is room. */
  major?: boolean;
}

const gone = Math.round(milesOff(shipById('carpathia')!, at(2, 20)));

export const MOMENTS: Moment[] = [
  { t: 0, title: 'Ships near the route', ship: 'titanic', text: 'Titanic steams west. These are the ships whose positions that night are known, as near as their own messages give them.' },
  { t: 300, title: 'Titanic strikes the iceberg', major: true, ship: 'titanic', text: 'It is 11:40 PM. The nearest ship known is Californian, stopped by ice to the north.' },
  { t: at(0, 27), title: 'The first call for help', major: true, ship: 'titanic', text: `CQD, the call for help, goes out with a position about ${Math.round(miles(SENT_FIRST, WRECK))} miles too far west. Mount Temple and Cape Race hear it.` },
  { t: ny(22, 35), title: 'Carpathia hears the call', ship: 'carpathia', text: '“Come at once. We have struck a berg.” The position is corrected, but it is still about 13 miles out.' },
  { t: ny(22, 38), title: 'Carpathia turns round', ship: 'carpathia', text: 'Captain Rostron turns for the position sent, 58 miles away by his reckoning.' },
  { t: ny(22, 40), title: 'Mount Temple turns back', ship: 'mount-temple', text: 'She is about 50 miles to the west, with a barrier of ice ahead of her.' },
  { t: ny(22, 46), title: 'Frankfurt answers', ship: 'frankfurt', text: '“What is the matter with you?” Titanic replies that she has struck an iceberg and is sinking.' },
  { t: at(0, 57), title: 'Rockets seen from Californian', ship: 'californian', text: 'An officer on Californian sees white rockets. Her wireless operator is asleep, and nobody wakes him.' },
  { t: ny(23, 10), title: 'Olympic learns the news', ship: 'olympic', text: 'Titanic’s sister ship is about 500 miles away. She will need the whole of the next day to get there.' },
  { t: ny(23, 24), title: 'Baltic and Olympic are coming', major: true, ship: 'baltic', text: 'Both have turned towards her. Neither can be there before she sinks.' },
  { t: ny(23, 30), title: 'Virginian is coming', ship: 'virginian', text: 'She is 170 miles to the north, and has the news from Cape Race.' },
  { t: ny(23, 45), title: '“Engine room getting flooded”', ship: 'baltic', text: 'Baltic logs the message. Two minutes later she sends back, “We are rushing to you.”' },
  { t: ny(23, 55), title: 'The last words Carpathia hears', ship: 'carpathia', text: '“Engine-room full up to boilers.” After this, Carpathia hears nothing more.' },
  { t: at(2, 9), title: 'The calls stop', ship: 'titanic', text: 'Titanic’s power is failing. Ships go on calling her for hours.' },
  { t: at(2, 20), title: 'Titanic has gone', major: true, ship: 'carpathia', text: `Carpathia is still about ${gone} miles away. The main clock stops here, but the map goes on to 4:15 AM.` },
  { t: at(2, 45), title: 'A green flare ahead', major: true, ship: 'carpathia', text: 'Rostron takes it for Titanic, still afloat. It comes from Fourth Officer Boxhall, in lifeboat 2.' },
  { t: at(2, 50), title: 'The first iceberg', ship: 'carpathia', text: 'Carpathia steers round one iceberg after another in the dark, and fires a rocket every quarter of an hour.' },
  { t: ny(1, 25), title: '“We are firing rockets”', ship: 'carpathia', text: '“If you are there we are firing rockets,” Carpathia sends. There is no answer.' },
  { t: at(3, 41), title: 'Mount Temple stops', ship: 'mount-temple', text: 'The ice is too thick to go on. She is on the wrong side of it, and there is nobody here to find.' },
  { t: at(4, 5), title: 'Carpathia stops her engines', ship: 'carpathia', text: 'It is nearly dawn. There are icebergs all around, and a small green light low on the water.' },
  { t: RESCUE_END, title: 'The first boat comes alongside', major: true, ship: 'carpathia', text: 'Lifeboat 2 reaches Carpathia. It will be after 8:00 AM before the last boat is in. Just over 700 people are alive.' },
];

export function momentAt(t: number): Moment {
  let i = 0;
  while (i + 1 < MOMENTS.length && MOMENTS[i + 1].t <= t + 0.01) i++;
  return MOMENTS[i];
}

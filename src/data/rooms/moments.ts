import { at } from '../../simulation/clock';
import { LIGHTS_OUT_T } from '../motion';
import type { RoomId } from '../../rooms/types';
import type { Evidence } from '../types';

export interface Moment {
  /** From this second of the night until the next one. */
  t: number;
  text: string;
  evidence: Evidence;
}

/** What was going on in each room, hour by hour. Sources: docs/research/room-*.md. */
export const MOMENTS: Record<RoomId, Moment[]> = {
  bridge: [
    { t: 0, text: 'First Officer Murdoch has the watch. Behind the blinds, Hichens steers N 71 W.', evidence: 'documented' },
    { t: 255, text: 'Three bells from the crow’s nest. Sixth Officer Moody answers the telephone.', evidence: 'documented' },
    { t: 262, text: 'Murdoch orders “Hard-a-starboard” and rushes to the telegraph.', evidence: 'documented' },
    { t: 300, text: 'Murdoch closes the watertight doors. Captain Smith comes out of his room.', evidence: 'documented' },
    { t: 360, text: 'Smith and Murdoch look for the iceberg from the starboard side of the bridge.', evidence: 'documented' },
    { t: 660, text: 'The telegraphs stand at STOP.', evidence: 'estimated' },
    { t: at(0, 23), text: 'Quartermaster Perkis takes the wheel from Hichens.', evidence: 'documented' },
    { t: at(0, 35), text: 'Quartermaster Rowe brings detonators from the after bridge.', evidence: 'estimated' },
    { t: at(0, 47), text: 'Boxhall fires the first rocket beside the starboard wing.', evidence: 'estimated' },
    { t: at(0, 55), text: 'Boxhall and Rowe call a distant ship with the Morse lamp. She does not answer.', evidence: 'estimated' },
    { t: at(1, 52), text: 'The last rocket has gone up. The captain sends Rowe to a boat.', evidence: 'estimated' },
    { t: at(2, 5), text: 'The forward deck is going under. The sea climbs towards these windows.', evidence: 'estimated' },
    { t: at(2, 13), text: 'The sea reaches the front of the bridge.', evidence: 'estimated' },
  ],
  wireless: [
    { t: 0, text: 'Phillips has the watch, with a pile of passengers’ telegrams for Cape Race.', evidence: 'documented' },
    { t: 300, text: 'Phillips feels the ship tremble and stop. Bride sleeps on.', evidence: 'documented' },
    { t: at(23, 58), text: 'Bride wakes and comes to relieve Phillips.', evidence: 'documented' },
    { t: at(0, 12), text: 'Captain Smith looks in: be ready to call for help.', evidence: 'estimated' },
    { t: at(0, 27), text: 'CQD. The first call for help in any ship’s log.', evidence: 'documented' },
    { t: at(0, 37), text: 'Carpathia answers. Her operator was listening largely by chance.', evidence: 'documented' },
    { t: at(0, 45), text: 'Steam roars from the funnels overhead. It is hard to hear the replies.', evidence: 'estimated' },
    { t: at(0, 57), text: 'SOS, the newer signal, enters a log for the first time, beside CQD.', evidence: 'documented' },
    { t: at(1, 2), text: 'In touch with Olympic, about 500 miles away.', evidence: 'documented' },
    { t: at(1, 25), text: 'Phillips goes out to look. The forward well deck is awash, he says.', evidence: 'estimated' },
    { t: at(1, 39), text: 'To Olympic: “We are putting the women off in the boats.”', evidence: 'documented' },
    { t: at(1, 43), text: 'Mount Temple hears: “C.Q.D. engine room flooded.”', evidence: 'documented' },
    { t: at(1, 49), text: 'The signals grow weak. Mount Temple hears no more of her.', evidence: 'documented' },
    { t: at(2, 5), text: 'The captain releases the two men. Phillips goes on sending.', evidence: 'estimated' },
    { t: at(2, 10), text: 'They have gone. The motor still runs, and water washes over the deck outside.', evidence: 'estimated' },
  ],
  staircase: [
    { t: 0, text: 'The halls are quiet. Most passengers have gone to their cabins.', evidence: 'estimated' },
    { t: at(23, 42), text: 'Passengers come up to ask what the jolt was. One tells another they have struck an iceberg.', evidence: 'documented' },
    { t: at(23, 59), text: 'Thomas Andrews tells the Thayers he gives the ship not much over an hour.', evidence: 'documented' },
    { t: at(0, 15), text: 'Stewards are helping people into lifebelts.', evidence: 'documented' },
    { t: at(0, 45), text: 'Jack Thayer says goodbye to his mother at the head of the stairs on A deck.', evidence: 'documented' },
    { t: at(1, 5), text: 'Stewards send men from the forward quarters up these stairs to the boats.', evidence: 'estimated' },
    { t: at(1, 30), text: 'The band is playing at the top of the stairs, or just outside the doors.', evidence: 'estimated' },
    { t: at(2, 0), text: 'A crowd climbs from the decks below towards the boat deck.', evidence: 'estimated' },
    { t: at(2, 7), text: 'The sea comes into the C deck hall, on the port side first.', evidence: 'estimated' },
    { t: at(2, 13), text: 'The sea has reached the B deck hall.', evidence: 'estimated' },
    { t: at(2, 15) + 40, text: 'The sea is in the A deck hall, below the clock.', evidence: 'estimated' },
    { t: at(2, 16) + 30, text: 'The clock landing is under water. The boat deck is next.', evidence: 'estimated' },
    { t: LIGHTS_OUT_T, text: 'The lights have failed. The faint light left is added so that you can see.', evidence: 'illustrative' },
  ],
};

export const momentAt = (room: RoomId, t: number): Moment | null => MOMENTS[room].findLast((m) => m.t <= t) ?? null;

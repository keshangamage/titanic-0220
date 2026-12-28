import { ny } from '../map/ships';
import { at } from '../simulation/clock';
import type { Vec3 } from '../simulation/types';
import type { LinkView } from '../state/link';
import type { Evidence } from './types';

/**
 * What people said to the two official inquiries of 1912: spoken under oath,
 * except three who sent in a written statement. Every word between quotation
 * marks is checked against the transcript by tools/check-quotes.mjs. “…” marks
 * words left out, and each separate paragraph is a separate answer. Nothing
 * here is taken from memoirs or newspapers.
 */

export interface Person {
  name: string;
  /** Post on the ship, or class travelled in. */
  role: string;
}

export const PEOPLE = {
  abelseth: { name: 'Olaus Abelseth', role: 'Third-class passenger' },
  barrett: { name: 'Frederick Barrett', role: 'Leading fireman' },
  beauchamp: { name: 'George Beauchamp', role: 'Fireman' },
  bishop: { name: 'Helen Bishop', role: 'First-class passenger' },
  boxhall: { name: 'Joseph Boxhall', role: 'Fourth officer' },
  bride: { name: 'Harold Bride', role: 'Second wireless operator' },
  brown: { name: 'Edward Brown', role: 'First-class steward' },
  buckley: { name: 'Daniel Buckley', role: 'Third-class passenger' },
  chambers: { name: 'Norman Chambers', role: 'First-class passenger' },
  cottam: { name: 'Harold Cottam', role: 'Wireless operator, Carpathia' },
  crawford: { name: 'Alfred Crawford', role: 'Bedroom steward' },
  dillon: { name: 'Thomas Dillon', role: 'Trimmer' },
  douglas: { name: 'Mahala Douglas', role: 'First-class passenger' },
  etches: { name: 'Henry Etches', role: 'Bedroom steward' },
  fleet: { name: 'Frederick Fleet', role: 'Lookout' },
  gibson: { name: 'James Gibson', role: 'Apprentice, Californian' },
  gracie: { name: 'Archibald Gracie', role: 'First-class passenger' },
  harder: { name: 'George Harder', role: 'First-class passenger' },
  hart: { name: 'John Hart', role: 'Third-class steward' },
  hemming: { name: 'Samuel Hemming', role: 'Lamp trimmer' },
  hichens: { name: 'Robert Hichens', role: 'Quartermaster' },
  johnson: { name: 'James Johnson', role: 'Night watchman' },
  jones: { name: 'Thomas Jones', role: 'Able seaman' },
  joughin: { name: 'Charles Joughin', role: 'Chief baker' },
  lee: { name: 'Reginald Lee', role: 'Lookout' },
  lightoller: { name: 'Charles Lightoller', role: 'Second officer' },
  lowe: { name: 'Harold Lowe', role: 'Fifth officer' },
  olliver: { name: 'Alfred Olliver', role: 'Quartermaster' },
  pickard: { name: 'Berk Pickard', role: 'Third-class passenger' },
  pitman: { name: 'Herbert Pitman', role: 'Third officer' },
  poingdestre: { name: 'John Poingdestre', role: 'Able seaman' },
  ray: { name: 'Frederick Ray', role: 'Dining saloon steward' },
  robinson: { name: 'Annie Robinson', role: 'Stewardess' },
  rostron: { name: 'Arthur Rostron', role: 'Captain, Carpathia' },
  rowe: { name: 'George Rowe', role: 'Quartermaster' },
  ryerson: { name: 'Emily Ryerson', role: 'First-class passenger' },
  scarrott: { name: 'Joseph Scarrott', role: 'Able seaman' },
  smith: { name: 'Eloise Smith', role: 'First-class passenger' },
  symons: { name: 'George Symons', role: 'Lookout' },
  white: { name: 'Mrs J. Stuart White', role: 'First-class passenger' },
  woolner: { name: 'Hugh Woolner', role: 'First-class passenger' },
} satisfies Record<string, Person>;
export type PersonId = keyof typeof PEOPLE;

export interface Account {
  id: string;
  who: PersonId;
  /** Elapsed seconds since 11:35 PM. After 2:20 AM, a moment on the rescue map. */
  t: number;
  /** How the time is shown. */
  when: string;
  /** How well the time is known. The words themselves are always documented. */
  evidence: Evidence;
  /** The few words shown over the scene. Always part of `words`. */
  line: string;
  words: string[];
  /** The question, where the answer needs it. Also word for word. */
  asked?: string;
  place: string;
  /** Where on the ship, in the ship’s frame; or in which boat; or nowhere that can be marked. */
  spot: Vec3 | { boat: string } | null;
  /** The view that shows it best. `look` is only needed in rooms: where to stand and which way to face. */
  view: LinkView;
  look?: number[];
  /** The other ship this belongs to, for the rescue map. */
  ship?: 'carpathia' | 'californian';
  context: string;
  /** Who disagreed, or what is not certain. */
  caveat?: string;
  /** Page of the transcript, and the number of the question where they were numbered. */
  page: string;
  q?: number;
  /** Shown first where several people spoke of the same minute. */
  lead?: boolean;
}

const COMPLETE: Account[] = [
  /* ------------------------------------------------------- the collision */
  {
    id: 'fleet-bells', who: 'fleet', t: at(23, 39, 18), when: 'About 11:39 PM', evidence: 'estimated', lead: true,
    line: 'I reported an iceberg right ahead, a black mass.',
    words: ['Well, I reported an iceberg right ahead, a black mass.', 'I struck three bells first. Then I went straight to the telephone and rang them up on the bridge.', 'He just asked me what did I see. I told him an iceberg right ahead.', 'He said: “Thank you.”'],
    place: 'In the crow’s nest', spot: [92.8, 38, 0], view: 'crowsnest',
    context: 'Fleet was on watch with Reginald Lee, high on the foremast. Three strokes on the bell meant something ahead. Sixth Officer Moody answered the telephone on the bridge.',
    page: 'AmInq04Fleet01',
  },
  {
    id: 'lee-dark-mass', who: 'lee', t: at(23, 39, 45), when: 'About 11:39 PM', evidence: 'estimated',
    line: 'It was a dark mass that came through that haze and there was no white appearing until it was just close alongside the ship',
    words: ['It was a dark mass that came through that haze and there was no white appearing until it was just close alongside the ship, and that was just a fringe at the top.'],
    place: 'In the crow’s nest', spot: [92.8, 38, 0], view: 'crowsnest',
    context: 'Lee stood beside Fleet and watched the iceberg come on until it passed along the starboard side.',
    caveat: 'Whether there was any haze was disputed. Fourth Officer Boxhall saw none, and the British report found the night clear.',
    page: 'BOTInq04Lee01', q: 2441,
  },
  {
    id: 'beauchamp-thunder', who: 'beauchamp', t: at(23, 40, 1), when: '11:40 PM', evidence: 'documented',
    asked: 'Was it a severe shock?',
    line: 'Just like thunder, the roar of thunder.',
    words: ['Just like thunder, the roar of thunder.'],
    place: 'In a stokehold, near the bow', spot: [57.5, 3.6, 6], view: 'hull',
    context: 'Beauchamp was at the furnaces in the second stokehold from the front, on the eight-to-twelve watch. The order came at once to shut the dampers, and then the watertight doors dropped.',
    page: 'BOTInq03Beauchamp01', q: 662,
  },
  {
    id: 'barrett-side', who: 'barrett', t: at(23, 40, 2), when: '11:40 PM', evidence: 'documented', lead: true,
    line: 'Water came pouring in two feet above the stokehold plate',
    words: ['Water came pouring in two feet above the stokehold plate; the ship’s side was torn from the third stokehold to the foreward end.'],
    place: 'In boiler room 6', spot: [66, 3.4, 11], view: 'hull',
    context: 'Barrett was talking to an engineer beside the starboard side of the ship when it opened. The two men got through the watertight door into the next boiler room before it closed.',
    page: 'BOTInq03Barrett01', q: 1868,
  },
  {
    id: 'white-marbles', who: 'white', t: at(23, 40, 4), when: '11:40 PM', evidence: 'documented', lead: true,
    line: 'It was just as though we went over about a thousand marbles.',
    words: ['I was just sitting on the bed, just ready to turn the lights out. It did not seem to me that there was any very great impact at all. It was just as though we went over about a thousand marbles. There was nothing terrifying about it at all.'],
    place: 'In a cabin on C deck', spot: [48, 21, -11.5], view: 'orbit',
    context: 'Mrs White had stayed in her cabin all the way from Cherbourg after a small accident on boarding. She left it for the first time that night.',
    page: 'AmInq12White01',
  },
  {
    id: 'hichens-wheel', who: 'hichens', t: at(23, 40, 6), when: '11:40 PM', evidence: 'documented',
    line: 'she was crushing the ice, or we could hear the grinding noise along the ship’s bottom.',
    words: ['The sixth officer repeated the order, “The helm is hard astarboard, sir.” But, during the time, she was crushing the ice, or we could hear the grinding noise along the ship’s bottom. I heard the telegraph ring, sir. The skipper came rushing out of his room - Capt. Smith - and asked, “What is that?” Mr. Murdoch said, “An iceberg.”'],
    place: 'At the ship’s wheel', spot: [65.7, 30.4, 0], view: 'bridge', look: [63.4, 0.6, 29.23, 12, -14, 1],
    context: 'Hichens was steering, shut inside the wheelhouse. He told the British inquiry that he could see nothing there but his compass.',
    page: 'AmInq05Hichens01',
  },
  {
    id: 'harder-thump', who: 'harder', t: at(23, 40, 7), when: '11:40 PM', evidence: 'documented',
    line: 'It was not a loud thump; just a dull thump.',
    words: ['I heard this thump. It was not a loud thump; just a dull thump. Then I could feel the boat quiver and could feel a sort of rumbling, scraping noise along the side of the boat.', 'When I went to the porthole I saw this iceberg go by.'],
    place: 'In cabin E-50, on E deck', spot: [24, 15.4, 13.6], view: 'orbit', look: [135, 9, 110, 36, 9],
    context: 'Mr and Mrs Harder had gone to bed but were not yet asleep. Their porthole looked out to starboard, a few metres above the sea.',
    page: 'AmInq13Harder01',
  },
  {
    id: 'woolner-twist', who: 'woolner', t: at(23, 40, 8), when: '11:40 PM', evidence: 'documented',
    line: 'we sort of felt a rip that gave a sort of a slight twist to the whole room.',
    words: ['We felt a sort of stopping, a sort of, not exactly shock, but a sort of slowing down; and then we sort of felt a rip that gave a sort of a slight twist to the whole room.', 'People were guessing what it might be, and one man called out, “An iceberg has passed astern,” but who it was I do not know.'],
    place: 'In the first-class smoking room', spot: [-42, 26.9, 0], view: 'orbit',
    context: 'The smoking room was far aft, under the last funnel. Woolner says that everybody stood up, and several men ran out to the rail.',
    page: 'AmInq10Woolner01',
  },
  {
    id: 'johnson-belfast', who: 'johnson', t: at(23, 40, 20), when: '11:40 PM', evidence: 'documented',
    line: 'we thought she had lost her wheel or something, and somebody passed the remark, “Another Belfast trip.”',
    words: ['I did not feel much because we thought she had lost her wheel or something, and somebody passed the remark, “Another Belfast trip.”', 'To go back to Belfast it meant.'],
    place: 'In the first-class dining saloon', spot: [2, 17.8, 0], view: 'orbit',
    context: 'Johnson had charge of the night watch in the saloon. The men were sitting and talking. Titanic had been built in Belfast, and a lost propeller would have meant going back there for repair.',
    page: 'BOTInq04Johnson01', q: 3360,
  },
  {
    id: 'olliver-blue', who: 'olliver', t: at(23, 40, 14), when: '11:40 PM', evidence: 'documented',
    asked: 'What color was it?',
    line: 'It was not white, as I expected to see an iceberg. It was a kind of a dark-blue.',
    words: ['It was not white, as I expected to see an iceberg. It was a kind of a dark-blue. It was not white.'],
    place: 'Coming onto the bridge', spot: [69.6, 31.2, 9.5], view: 'bridge', look: [69.4, 6.5, 29.3, -96, 3, 1],
    context: 'Olliver was just stepping onto the bridge as she struck. He saw only the tip of the iceberg as it went by.',
    page: 'AmInq07Olliver01',
  },
  {
    id: 'boxhall-berg', who: 'boxhall', t: at(23, 40, 45), when: 'About 11:41 PM', evidence: 'documented', lead: true,
    line: 'The first Officer said, “An iceberg, Sir. I hard-a-starboarded and reversed the engines, and I was going to hard-a-port round it but she was too close. I could not do any more.”',
    words: ['The first Officer said, “An iceberg, Sir. I hard-a-starboarded and reversed the engines, and I was going to hard-a-port round it but she was too close. I could not do any more. I have closed the watertight doors.”'],
    place: 'On the bridge', spot: [71.3, 30.9, -1.5], view: 'bridge', look: [68.4, 0.6, 29.33, 38, -7, 1],
    context: 'Boxhall reached the bridge just behind Captain Smith and heard First Officer Murdoch report to him. Murdoch did not survive, so his words are known only from the men who heard them.',
    caveat: 'Not everyone agreed that the engines were reversed before she struck. Barrett, in boiler room 6, saw only the signal to stop.',
    page: 'BOTInq13Boxhall01', q: 15355,
  },
  {
    id: 'rowe-stern', who: 'rowe', t: at(23, 40, 30), when: '11:40 PM', evidence: 'documented',
    line: 'I felt a slight jar and looked at my watch. It was a fine night, and it was then 20 minutes to 12.',
    words: ['I felt a slight jar and looked at my watch. It was a fine night, and it was then 20 minutes to 12. I looked toward the starboard side of the ship and saw a mass of ice.'],
    place: 'On the after bridge, at the stern', spot: [-116, 29.6, 5], view: 'orbit',
    context: 'Rowe stood his watch at the other end of the ship, nearly 200 metres from the bridge. He put the iceberg at roughly 100 feet high. No orders came, and he stayed there for three quarters of an hour.',
    page: 'AmInq07Rowe01',
  },
  {
    id: 'scarrott-gibraltar', who: 'scarrott', t: at(23, 41, 40), when: 'About 11:42 PM', evidence: 'estimated', lead: true,
    line: 'it resembled the Rock of Gibraltar looking at it from Europa Point.',
    words: ['we saw a large quantity of ice on the starboard side on the fore-well deck, and I went and looked over the rail there and I saw an iceberg that I took it we had struck.', 'Well, it struck me at the time that it resembled the Rock of Gibraltar looking at it from Europa Point. It looked very much the same shape as that, only much smaller.'],
    place: 'On the forward well deck', spot: [82, 21.9, 10], view: 'orbit', look: [26, 17, 85, 61.5, 5.4],
    context: 'The shock had turned everybody out of the forecastle. Scarrott judged the iceberg to be just behind the starboard beam, less than a ship’s length away.',
    page: 'BOTInq02Scarrott01', q: 361,
  },

  /* ------------------------------------------------------------- below */
  {
    id: 'hemming-forepeak', who: 'hemming', t: at(23, 46), when: 'About 11:46 PM', evidence: 'estimated',
    line: 'The air is escaping from the forepeak tank. She is making water in the forepeak tank, but the storeroom is quite dry.',
    words: ['I said: “The air is escaping from the forepeak tank. She is making water in the forepeak tank, but the storeroom is quite dry.” He said, “All right,” and went away.'],
    place: 'In the bow, above the forepeak tank', spot: [121, 14, 0], view: 'hull',
    context: 'The blow had woken Hemming, and then came a hissing noise. It was air, pushed out of the tank as the sea came in. Chief Officer Wilde put his head in to ask what it was. Then Hemming went back to bed.',
    page: 'AmInq07Hemming01',
  },
  {
    id: 'buckley-bed', who: 'buckley', t: at(23, 50), when: 'About 11:50 PM', evidence: 'estimated', lead: true,
    line: 'They only laughed at me. One of them says: “Get back into bed. You are not in Ireland now.”',
    words: ['I heard some terrible noise and I jumped out on the floor, and the first thing I knew my feet were getting wet; the water was just coming in slightly. I told the other fellows to get up, that there was something wrong and, that the water was coming in. They only laughed at me. One of them says: “Get back into bed. You are not in Ireland now.”'],
    place: 'In a third-class cabin', spot: [94, 9.6, 8], view: 'hull',
    context: 'Buckley was 21 and shared the cabin with three others from the same place in Ireland. Soon the water stood on the stairs, and there was no way back to fetch a lifebelt.',
    caveat: 'Buckley did not say where the cabin was. The mark is a guess: water could only have come so soon low down near the bow.',
    page: 'AmInq13Buckley01',
  },
  {
    id: 'hemming-half-hour', who: 'hemming', t: at(23, 55), when: 'About 11:55 PM', evidence: 'estimated',
    line: '“Turn out, you fellows,” he says; “you haven’t half an hour to live.”',
    words: ['the boatswain came, and he says, “Turn out, you fellows,” he says; “you haven’t half an hour to live.” He said: “That is from Mr. Andrews.” He said: “Keep it to yourselves, and let no one know.”'],
    place: 'In the crew’s quarters, in the bow', spot: [112, 20.6, 0], view: 'hull',
    context: 'Hemming had gone back to bed. He put this about a quarter of an hour after the collision.',
    caveat: 'Thomas Andrews, the designer, is known to have given the captain a longer time, an hour to an hour and a half. This is what the boatswain made of it, as Hemming remembered it.',
    page: 'AmInq07Hemming01',
  },
  {
    id: 'boxhall-mail', who: 'boxhall', t: at(23, 57), when: 'About 11:57 PM', evidence: 'estimated', lead: true,
    line: 'It was rising rapidly up the ladder and I could hear it rushing in.',
    words: ['I went down in the mail room and found the water was within a couple of feet of G deck, the deck I was standing on.', 'It was rising rapidly up the ladder and I could hear it rushing in.', 'I saw mail-bags floating around on deck. I saw it was no use trying to get them out so I went back again to the bridge.'],
    place: 'In the mail room, on G deck', spot: [78, 9.7, 5], view: 'hull',
    context: 'The captain had sent Boxhall to find the carpenter and learn how much water she was making. Boxhall went straight back to report.',
    page: 'BOTInq13Boxhall01', q: 15376,
  },
  {
    id: 'chambers-baggage', who: 'chambers', t: at(0, 1), when: 'About midnight', evidence: 'estimated',
    line: 'We were standing there joking about our baggage being completely soaked',
    words: ['at the top of these stairs I found a couple of mail clerks wet to their knees, who had just come up from below, bringing their registered mail bags.', 'We were standing there joking about our baggage being completely soaked and about the correspondence which was seen floating about on the top of the water. I personally felt no sense of danger, as this water was forward of the bulkhead.'],
    place: 'At the top of the mail room stairs, on E deck', spot: [71.5, 14.8, 9], view: 'hull',
    context: 'Mr and Mrs Chambers had cabin E-8, one of the furthest forward in first class. A steward told them they could go back to bed.',
    caveat: 'Chambers gave no time for this. It is placed by the depth of the water.',
    page: 'AmInq13Chambers01',
  },
  {
    id: 'etches-purser', who: 'etches', t: at(0, 20), when: 'About 12:20 AM', evidence: 'documented', lead: true,
    line: 'The purser was asking them to do as he asked them, and to go back in their rooms and not to frighten themselves',
    words: ['We walked along C deck together. The purser was standing outside of his office, in a large group of ladies. The purser was asking them to do as he asked them, and to go back in their rooms and not to frighten themselves, but, as a preliminary caution, to put the lifebelts on, and the stewards would give them every attention. Mr. Andrews said: “That is exactly what I have been trying to get them to do,” and, with that, he walked down the staircase to go on lower D deck. That is the last I saw of Mr. Andrews.'],
    place: 'Beside the grand staircase, on C deck', spot: [31, 21, 4.6], view: 'staircase', look: [26, 1, 19.8, -24, 3, 1],
    context: 'Etches looked after a few cabins in first class. Thomas Andrews, who had led the design of the ship, was going from deck to deck to see that people put lifebelts on. Andrews did not survive.',
    page: 'AmInq09Etches01',
  },
  {
    id: 'robinson-belt', who: 'robinson', t: at(0, 25), when: 'About 12:25 AM', evidence: 'documented',
    line: 'I said to him, “It looks rather mean,” and he said, “No, put it on”',
    words: ['Mr. Andrews said to me, “put your lifebelt on and walk about and let the passengers see you.” I said to him, “It looks rather mean,” and he said, “No, put it on,” and then after that he said to me, “Well, if you value your life put your belt on.”'],
    place: 'Among the first-class cabins on A deck', spot: [44, 26.4, 5], view: 'orbit',
    context: 'Half an hour after the collision Robinson had seen water within six steps of E deck. This was a quarter of an hour later. All of the passengers in Robinson’s care were saved.',
    page: 'BOTInq11Robinson01', q: 13291,
  },
  {
    id: 'bride-assistance', who: 'bride', t: at(0, 26), when: 'About 12:26 AM', evidence: 'estimated', lead: true,
    line: 'He said, “You had better get assistance.”',
    words: ['He said, “You had better get assistance.” When Mr. Phillips heard him he came out and asked him if he wanted him to use a distress call. He said, “Yes; at once.”'],
    place: 'In the wireless cabin', spot: [42.2, 30.1, 0.3], view: 'wireless', look: [43.75, -0.4, 28.514, -165, -6, 1],
    context: 'The first “he” is Captain Smith. Bride had just taken over the watch, and Jack Phillips was about to go to bed in the next room. The first call was heard a minute or so later.',
    caveat: 'The hour comes from the logs of the ships that heard the call, not from Bride.',
    page: 'AmInq02Bride02',
  },
  {
    id: 'poingdestre-boots', who: 'poingdestre', t: at(0, 28), when: 'About 12:28 AM', evidence: 'estimated',
    line: 'I had to come through it up to my waist in water to get out.',
    words: ['Coming in through a bulkhead that had broken outside our forecastle, a wooden bulkhead from the third class.', 'I was in it; I had to come through it up to my waist in water to get out.'],
    place: 'In the seamen’s quarters, near the bow', spot: [100, 14.9, -7], view: 'hull',
    context: 'Poingdestre had helped to get the boats ready, then went back below for a pair of boots. The wall gave way at that moment.',
    page: 'BOTInq04Poingdestre01', q: 2853,
  },

  /* ----------------------------------------------------------- the boats */
  {
    id: 'bishop-boat-7', who: 'bishop', t: at(0, 38, 30), when: 'About 12:39 AM', evidence: 'estimated', lead: true,
    line: 'the officer took my arm and told me to be very quiet and get in immediately.',
    words: ['We had no idea that it was time to get off, but the officer took my arm and told me to be very quiet and get in immediately.'],
    place: 'Beside boat 7, on the boat deck', spot: { boat: '7' }, view: 'orbit',
    context: 'Boat 7 was the first to go. Mrs Bishop put 28 people in it. It had room for 65.',
    page: 'AmInq11BishopH01',
  },
  {
    id: 'lowe-ismay', who: 'lowe', t: at(0, 40, 10), when: 'About 12:40 AM', evidence: 'estimated',
    line: 'He said, “Lower away! Lower away! Lower away! Lower away!”',
    words: ['The occasion for using the language I did was because Mr. Ismay was overanxious and he was getting a trifle excited. He said, “Lower away! Lower away! Lower away! Lower away!”'],
    place: 'Beside boat 5, on the boat deck', spot: { boat: '5' }, view: 'orbit',
    context: 'Bruce Ismay was the chairman of the company that owned the ship. Lowe did not know him, and told him sharply to stay out of the way. Ismay sat in the room as Lowe said this, and had no objection to its being repeated.',
    page: 'AmInq05Lowe03',
  },
  {
    id: 'barrett-ladder', who: 'barrett', t: at(0, 45), when: 'About 12:45 AM', evidence: 'estimated', lead: true,
    line: 'I never stopped to look. I went up the ladder. Mr. Harvey told me to go up.',
    words: ['Mr. Shepherd was walking across in a hurry to do something and then fell down the hole and broke his leg.', 'A rush of water came through the pass - the forward end.', 'I never stopped to look. I went up the ladder. Mr. Harvey told me to go up.'],
    place: 'In boiler room 5', spot: [46, 4, 0], view: 'hull',
    context: 'Barrett had gone back to help with the pumps. Jonathan Shepherd and Herbert Harvey were engineers. Neither of them survived.',
    page: 'BOTInq03Barrett02', q: 2038,
  },
  {
    id: 'boxhall-rockets', who: 'boxhall', t: at(0, 48), when: 'About 12:48 AM', evidence: 'estimated', lead: true,
    line: 'You see a luminous tail behind them and then they explode in the air and burst into stars.',
    words: ['I was sending rockets off and watching this steamer.', 'You see a luminous tail behind them and then they explode in the air and burst into stars.'],
    place: 'Beside the bridge, to starboard', spot: [66.2, 31, 13.2], view: 'bridge', look: [69.9, 8.6, 29.3, -128, 6, 1],
    context: 'Boxhall had seen the lights of another ship, and signalled to her with rockets and with a lamp. She never answered. Which ship it was is still argued over.',
    page: 'BOTInq13Boxhall01', q: 15397,
  },
  {
    id: 'hart-cold', who: 'hart', t: at(0, 52), when: 'About 12:50 AM', evidence: 'estimated', lead: true,
    line: 'I heard two or three say they preferred to remain on the ship than be tossed about on the water like a cockle shell.',
    words: ['Some were not willing to go to the boat deck, and stayed behind. Some of them went to the boat deck, and found it rather cold, and saw the boats being lowered away, and thought themselves more secure on the ship, and consequently returned to their cabin.', 'Yes, I heard two or three say they preferred to remain on the ship than be tossed about on the water like a cockle shell.'],
    place: 'On the way up the grand staircase', spot: [31, 28, 0], view: 'staircase', look: [26.4, 3.6, 28.35, 32, -10, 1],
    context: 'Hart led women and children up from third class, through the ship to the first-class stairs and out to the boats. The first group went to boat 8 and the second to boat 15.',
    caveat: 'Daniel Buckley and Olaus Abelseth, both in third class, told the American inquiry of a gate that was shut. The British report found that nobody had been held back.',
    page: 'BOTInq09Hart01', q: 9924,
  },
  {
    id: 'crawford-straus', who: 'crawford', t: at(0, 57), when: 'About 12:57 AM', evidence: 'estimated', lead: true,
    line: 'she stepped back and clung to her husband and said “We have been together all these years. Where you go I go.”',
    words: ['Mrs. Isidor Straus and her husband were there, and she made an attempt to get into the boat first. She had placed her maid in the boat previous to that. She handed her maid a rug, and she stepped back and clung to her husband and said “We have been together all these years. Where you go I go.”'],
    place: 'Beside boat 8, on the boat deck', spot: { boat: '8' }, view: 'orbit',
    context: 'Ida and Isidor Straus stayed on the ship together. Neither of them survived.',
    page: 'AmInq09Crawford01',
  },
  {
    id: 'jones-countess', who: 'jones', t: at(1, 6), when: 'After 1:00 AM', evidence: 'estimated',
    line: 'She had a lot to say, and I put her to steering my boat.',
    words: ['One lady. She had a lot to say, and I put her to steering my boat.', 'Lady Rothe. She was a countess or something.'],
    place: 'In boat 8, on the water', spot: { boat: '8' }, view: 'lifeboat',
    context: 'The passenger was the Countess of Rothes. Alfred Crawford, in the same boat, also remembered a lady at the tiller all night.',
    page: 'AmInq07Jones01',
  },
  {
    id: 'smith-obey', who: 'smith', t: at(1, 8), when: 'About 1:08 AM', evidence: 'estimated', lead: true,
    line: 'I asked him if that was absolutely honest, and he said, “Yes.”',
    words: ['He then said, “I never expected to ask you to obey, but this is one time you must; it is only a matter of form to have women and children first. The boat is thoroughly equipped, and everyone on her will be saved.” I asked him if that was absolutely honest, and he said, “Yes.”', 'As the boat was being lowered he yelled from the deck, “Keep your hands in your pockets it is very cold weather.” That was the last I saw of him'],
    place: 'Beside boat 6, on the boat deck', spot: { boat: '6' }, view: 'orbit',
    context: 'The “he” is Lucian Smith, her husband. She had asked the captain to let them go together. He did not survive.',
    page: 'AmInq18Smith01',
  },
  {
    id: 'ray-e-deck', who: 'ray', t: at(1, 20), when: 'About 1:20 AM', evidence: 'estimated', lead: true,
    line: 'I could just manage to get through the doorway into the main stairway.',
    words: ['I went along E deck and forward, and the forward part of E deck was under water. I could just manage to get through the doorway into the main stairway.', 'I walked leisurely up to the main stairway, passed two or three people on the way, saw the two pursers in the purser’s office and the clerks busy at the safe taking things out and putting them in bags'],
    place: 'Coming up the grand staircase from E deck', spot: [31.5, 21.6, 0], view: 'staircase', look: [29, 4.6, 19.8, 60, 2, 1],
    context: 'Ray had gone back to his room for an overcoat. He came out on A deck to find boat 9 being filled, and left in boat 13.',
    caveat: 'Ray gave no exact time. It is worked out from the boats he saw next.',
    page: 'AmInq09Ray01',
  },
  {
    id: 'robinson-band', who: 'robinson', t: at(1, 34, 20), when: 'About 1:35 AM', evidence: 'estimated',
    asked: 'When your boat left the ship was the band still playing?',
    line: 'It was.',
    words: ['It was.'],
    place: 'In boat 11, going down', spot: { boat: '11' }, view: 'orbit',
    context: 'The eight musicians played as the boats were lowered. None of them survived. Nobody knows for certain what they played last.',
    page: 'BOTInq11Robinson01', q: 13301,
  },
  {
    id: 'pickard-last', who: 'pickard', t: at(1, 33), when: 'About 1:33 AM', evidence: 'estimated', lead: true,
    line: 'I said to the seaman, “I would rather be on the ship.” He was laughing at me, and he said, “Do you not see we are sinking?”',
    words: ['I said to myself that if the ship had to sink, I should be one of the last. That was my first idea, which was the best.', 'When I was going away from the ship, of course I was rather frightened; I was sorry at not being on the ship, and I said to the seaman, “I would rather be on the ship.” He was laughing at me, and he said, “Do you not see we are sinking?”'],
    place: 'In a lifeboat, on the water', spot: { boat: '9' }, view: 'lifeboat',
    context: 'Pickard found an open door from third class into second, climbed a ladder into first, and came out beside a boat with room in it.',
    caveat: 'Pickard did not notice the number of the boat. A study of 2026 places him in boat 9.',
    page: 'AmInq14Pickard01',
  },
  {
    id: 'buckley-shawl', who: 'buckley', t: at(1, 36, 30), when: 'About 1:36 AM', evidence: 'estimated',
    line: 'I was crying. There was a woman in the boat, and she had thrown her shawl over me, and she told me to stay in there.',
    words: ['I was crying. There was a woman in the boat, and she had thrown her shawl over me, and she told me to stay in there.'],
    place: 'In boat 13', spot: { boat: '13' }, view: 'orbit',
    context: 'Officers had ordered the men out of the boat, and most of them went.',
    caveat: 'Buckley believed that the woman was Mrs Astor, but she left from the other side of the ship, in boat 4. Who it was is not known.',
    page: 'AmInq13Buckley01',
  },
  {
    id: 'douglas-gentleman', who: 'douglas', t: at(1, 41), when: 'About 1:41 AM', evidence: 'estimated', lead: true,
    line: 'I asked Mr. Douglas to come with me, but he replied, “No; I must be a gentleman,” turning away.',
    words: ['I asked Mr. Douglas to come with me, but he replied, “No; I must be a gentleman,” turning away.'],
    place: 'Beside boat 2, on the boat deck', spot: { boat: '2' }, view: 'orbit',
    context: 'Walter Douglas did not survive. Mrs Douglas held up the lantern in boat 2 for part of the night, and tried to steer.',
    page: 'AmInq15Douglas01',
  },
  {
    id: 'joughin-boat-10', who: 'joughin', t: at(1, 44, 30), when: 'About 1:45 AM', evidence: 'estimated',
    line: 'We threw them in. The boat was standing off about a yard and a half from the ship’s side, with a slight list.',
    words: ['We threw them in. The boat was standing off about a yard and a half from the ship’s side, with a slight list. We could not put them in; we could either hand them in or just drop them in.'],
    place: 'Beside boat 10, on the boat deck', spot: { boat: '10' }, view: 'orbit',
    context: 'The ship now leaned to port, so the boats on that side hung away from her. Joughin and three or four others brought women and children up from A deck, some of them by force.',
    page: 'BOTInq06Joughin01', q: 5987,
  },
  {
    id: 'ryerson-boy', who: 'ryerson', t: at(1, 47), when: 'About 1:47 AM', evidence: 'estimated', lead: true,
    line: 'My husband stepped forward and said, “Of course, that boy goes with his mother; he is only 13.”',
    words: ['An officer at the window said, “That boy can’t go.” My husband stepped forward and said, “Of course, that boy goes with his mother; he is only 13.” So they let him pass. They also said, “No more boys.”', 'The decks were lighted, and as you went through the window it was as if you stepped out into the dark.'],
    place: 'At a window on A deck, beside boat 4', spot: [49.1, 26.6, -12.4], view: 'orbit',
    context: 'Boat 4 was filled through the windows of A deck. The boy was Jack Ryerson, and he was saved with his mother and sisters. Arthur Ryerson did not survive.',
    page: 'AmInq16Ryerson01',
  },
  {
    id: 'gracie-astor', who: 'gracie', t: at(1, 49), when: 'About 1:49 AM', evidence: 'estimated',
    line: 'Mr. Astor then said, “Well, tell me what is the number of this boat so I may find her afterwards,” or words to that effect.',
    words: ['I heard Mr. Astor ask the second officer whether he would not be allowed to go aboard this boat to protect his wife. He said, “No, sir; no man is allowed on this boat or any of the boats until the ladies are off.” Mr. Astor then said, “Well, tell me what is the number of this boat so I may find her afterwards,” or words to that effect.'],
    place: 'At a window on A deck, beside boat 4', spot: [51, 26.6, -12.4], view: 'orbit',
    context: 'The second officer was Charles Lightoller. Colonel Astor was one of the richest men in the world. He did not survive.',
    page: 'AmInq11Gracie01',
  },
  {
    id: 'rowe-lowering', who: 'rowe', t: at(1, 57), when: 'About 1:57 AM', evidence: 'estimated', lead: true,
    line: 'the rubbing strake kept on catching on the rivets down the ship’s side, and it was as much as we could do to keep her off.',
    words: ['All the time my boat was being lowered the rubbing strake kept on catching on the rivets down the ship’s side, and it was as much as we could do to keep her off.'],
    place: 'In collapsible C, going down', spot: { boat: 'C' }, view: 'orbit',
    context: 'The ship leaned to port, so boats on the starboard side scraped down the plates. Rowe had been firing rockets until the captain sent him to this boat.',
    page: 'AmInq07Rowe01',
  },

  /* ------------------------------------------------------ the last minutes */
  {
    id: 'hemming-captain', who: 'hemming', t: at(2, 2, 30), when: 'About 2:02 AM', evidence: 'estimated',
    line: 'The captain was there, and he sung out: “Everyone over to the starboard side, to keep the ship up as long as possible.”',
    words: ['The captain was there, and he sung out: “Everyone over to the starboard side, to keep the ship up as long as possible.”', 'he was by himself when I saw him last.'],
    place: 'By the officers’ quarters, on the boat deck', spot: [57, 29.6, 8.6], view: 'orbit',
    context: 'Hemming had been on the roof of the officers’ quarters, helping to free the last boats. He guessed it was a quarter of an hour before he went into the water, and he swam to boat 4.',
    page: 'AmInq07Hemming02',
  },
  {
    id: 'woolner-lights', who: 'woolner', t: at(2, 3, 45), when: 'About 2:04 AM', evidence: 'estimated', lead: true,
    line: 'the electric lights along the ceiling of A deck were beginning to turn red, just a glow, a red sort of glow.',
    words: ['It was absolutely deserted, and the electric lights along the ceiling of A deck were beginning to turn red, just a glow, a red sort of glow.', 'And as we went out through the door the sea came in onto the deck at our feet.'],
    place: 'On A deck, to port', spot: [56, 26.5, -12], view: 'orbit',
    context: 'Woolner and a friend had helped to load the last boat on the deck above. They jumped into it from here as it went past.',
    page: 'AmInq10Woolner02',
  },
  {
    id: 'bride-power', who: 'bride', t: at(2, 7), when: 'About 2:07 AM', evidence: 'estimated', lead: true,
    line: 'Mr. Phillips called once or twice more, but the power was failing us',
    words: ['He told us to clear out.', 'Yes; Mr. Phillips took the ’phones when the Captain had gone away and he started in to work again.', 'Mr. Phillips called once or twice more, but the power was failing us and I do not think we were getting a spark, as there were no replies.'],
    place: 'In the wireless cabin', spot: [41.9, 29.5, -0.2], view: 'wireless', look: [43.75, -0.4, 28.514, 176, -8, 1],
    context: 'Captain Smith had just told the two operators to look out for themselves. Phillips went on working. He did not survive. Bride did, on the overturned collapsible B.',
    page: 'BOTInq14Bride03', q: 16566,
  },
  {
    id: 'abelseth-couple', who: 'abelseth', t: at(2, 9, 30), when: 'About 2:10 AM', evidence: 'estimated', lead: true,
    line: 'She replied: “No; let me stay with you.”',
    words: ['Just a little ways from us I saw there was an old couple standing there on the deck, and I heard this man say to the lady, “Go into the lifeboat and get saved.” He put his hand on her shoulder and I think he said: “Please get into the lifeboat and get saved.” She replied: “No; let me stay with you.”'],
    place: 'On the boat deck, to starboard', spot: [-20, 29.4, 11.5], view: 'orbit',
    context: 'Abelseth had come up from third class at the stern with a cousin and a brother-in-law. He did not know who the couple were.',
    caveat: 'Abelseth gave no time or exact place, only that the boats on the port side had gone.',
    page: 'AmInq13Abelseth01',
  },
  {
    id: 'gracie-crowd', who: 'gracie', t: at(2, 13), when: 'About 2:13 AM', evidence: 'estimated',
    line: 'up came from the decks below a mass of humanity, men and women - and we had thought that all the women were already loaded into the boats.',
    words: ['as we were going toward the stern, to our surprise and consternation, up came from the decks below a mass of humanity, men and women - and we had thought that all the women were already loaded into the boats. The water was then right by us, and we tried to jump, Mr. Smith and myself did.'],
    place: 'On the boat deck, by the first funnel', spot: [44, 29.4, 11.5], view: 'orbit',
    context: 'Gracie and a friend, Clinch Smith, had been trying to free the last collapsible on that side. Clinch Smith did not survive.',
    page: 'AmInq11Gracie01',
  },
  {
    id: 'brown-falls', who: 'brown', t: at(2, 14, 30), when: 'About 2:14 AM', evidence: 'estimated',
    line: 'I found the water come right up to my legs here, and I jumped into the collapsible boat then.',
    words: ['I found the water come right up to my legs here, and I jumped into the collapsible boat then. I cut the after fall, and I called out to the man on the forward end of the boat to cut her loose; she would float if we got the falls loose.', 'I cut the ropes and then I was washed right out of her.'],
    place: 'At collapsible A, on the boat deck', spot: { boat: 'A' }, view: 'orbit',
    context: 'The boat had been slid down from the roof on two planks, but the deck leaned too much to push it to the davits. It floated away with people clinging to it.',
    page: 'BOTInq09Brown01', q: 10540,
  },
  {
    id: 'lightoller-dive', who: 'lightoller', t: at(2, 15, 10), when: 'About 2:15 AM', evidence: 'estimated', lead: true,
    line: 'The ship then took a dive, and I turned face forward and also took a dive.',
    words: ['As I say, I was on top of the officers’ quarters, and there was nothing more to be done. The ship then took a dive, and I turned face forward and also took a dive.'],
    place: 'On the roof of the officers’ quarters', spot: [58, 32.6, 0], view: 'orbit',
    context: 'Water pouring into the ship held Lightoller against a ventilator until a rush of air from below blew him clear. He came up beside collapsible B, which floated upside down, and about thirty men lived through the night on it.',
    page: 'AmInq01Lightoller08',
  },
  {
    id: 'ryerson-break', who: 'ryerson', t: at(2, 17, 14), when: 'About 2:17 AM', evidence: 'estimated', lead: true,
    line: 'she seemed to break in half as if cut with a knife, and as the bow went under the lights went out',
    words: ['the two forward funnels seemed to lean and then she seemed to break in half as if cut with a knife, and as the bow went under the lights went out; the stern stood up for several minutes, black against the stars, and then that, too, plunged down'],
    place: 'In boat 4, on the water', spot: { boat: '4' }, view: 'lifeboat',
    context: 'Several people in the boats said the same. Both inquiries still concluded that she had gone down whole. The wreck, found in 1985, lies in two parts.',
    caveat: 'Second Officer Lightoller, in the water close by, was just as certain that she did not break.',
    page: 'AmInq16Ryerson01',
  },
  {
    id: 'symons-poop', who: 'symons', t: at(2, 17, 55), when: 'About 2:18 AM', evidence: 'estimated',
    line: 'her poop righted itself and I thought to myself, “The poop is going to float.”',
    words: ['As she went down like that so her poop righted itself and I thought to myself, “The poop is going to float.” It could not have been more than two or three minutes after that that her poop went up as straight as anything; there was a sound like steady thunder as you hear on an ordinary night at a distance, and soon she disappeared from view.'],
    place: 'In boat 1, on the water', spot: { boat: '1' }, view: 'lifeboat',
    context: 'The poop is the raised deck at the stern. Symons had been in the crow’s nest until ten o’clock, and now had charge of boat 1.',
    page: 'BOTInq10Symons02', q: 11512,
  },
  {
    id: 'lightoller-whole', who: 'lightoller', t: at(2, 18, 20), when: 'About 2:18 AM', evidence: 'estimated',
    line: 'It is utterly untrue. The ship did not and could not have broken in two.',
    words: ['It is utterly untrue. The ship did not and could not have broken in two.'],
    place: 'In the water, near collapsible B', spot: { boat: 'B' }, view: 'orbit',
    context: 'Lightoller was the most senior officer to survive. Both inquiries also concluded that she went down whole. The wreck shows that she did break.',
    page: 'BOTInq12Lightoller02', q: 14075,
  },
  {
    id: 'abelseth-jump', who: 'abelseth', t: at(2, 18, 27), when: 'About 2:18 AM', evidence: 'estimated',
    line: 'I said, “No. We won’t jump yet. We ain’t got much show anyhow, so we might as well stay as long as we can.”',
    words: ['My brother-in-law said to me, “We had better jump off or the suction will take us down.” I said, “No. We won’t jump yet. We ain’t got much show anyhow, so we might as well stay as long as we can.”', 'So, then, it was only about 5 feet down to the water when we jumped off.'],
    place: 'At the rail, far aft on the boat deck', spot: [-62, 29.4, 11.8], view: 'orbit', look: [72, 7, 150, -74, 12],
    context: 'They held on to a rope at one of the empty davits while the deck grew too steep to stand on. The cousin and the brother-in-law were both lost.',
    page: 'AmInq13Abelseth01',
  },
  {
    id: 'dillon-pushed', who: 'dillon', t: at(2, 19, 6), when: 'About 2:19 AM', evidence: 'estimated',
    line: 'I went down with the ship, and shoved myself away from her into the water.',
    words: ['I went down with the ship, and shoved myself away from her into the water.', 'I seemed to get lifted up to the surface.'],
    place: 'At the stern', spot: [-104, 24.5, 6], view: 'orbit', look: [75, 7, 130, -84, 14],
    context: 'Dillon had worked in the engine room that night. He was in the water for about twenty minutes, by his own guess, before boat 4 picked him up.',
    page: 'BOTInq05Dillon02', q: 3871,
  },
  {
    id: 'joughin-stern', who: 'joughin', t: at(2, 19, 30), when: 'About 2:20 AM', evidence: 'estimated', lead: true,
    line: 'I do not believe my head went under the water at all. It may have been wetted, but no more.',
    words: ['I was just wondering what next to do. I had tightened my belt and I had transferred some things out of this pocket into my stern pocket. I was just wondering what next to do when she went.', 'I do not believe my head went under the water at all. It may have been wetted, but no more.'],
    place: 'Outside the rail, at the very stern', spot: [-126, 28, 9.5], view: 'orbit',
    context: 'Joughin had climbed over the rail as the stern rose, and rode it down. He reached the overturned collapsible B.',
    caveat: 'Joughin thought it was more than two hours before he reached the boat. Water that cold usually kills much sooner, so the length of time is doubted.',
    page: 'BOTInq06Joughin02', q: 6076,
  },

  /* -------------------------------------------- among the ships, on the map */
  {
    id: 'cottam-quick', who: 'cottam', t: ny(22, 35) + 45, when: 'About 12:38 AM', evidence: 'estimated', lead: true,
    line: 'I asked him if he intended me to go straight away to the bridge and get the ship turned round immediately, and he said, “Yes, quick.”',
    words: ['I asked him if he intended me to go straight away to the bridge and get the ship turned round immediately, and he said, “Yes, quick.”'],
    place: 'In Carpathia’s wireless room', spot: null, view: 'map', ship: 'carpathia',
    context: 'Cottam was the only operator on Carpathia, and was about to go to bed. The man who answered was Jack Phillips, in Morse code.',
    page: 'BOTInq15Cottam01', q: 17105,
  },
  {
    id: 'rostron-sure', who: 'rostron', t: ny(22, 38) + 30, when: 'About 12:40 AM', evidence: 'estimated',
    line: 'I asked the operator if he was absolutely sure it was a distress signal from the Titanic. I asked him twice.',
    words: ['Immediately on getting the message, I gave the order to turn the ship around, and immediately I had given that order I asked the operator if he was absolutely sure it was a distress signal from the Titanic. I asked him twice.'],
    place: 'On Carpathia', spot: null, view: 'map', ship: 'carpathia',
    context: 'Captain Rostron turned the ship first and asked afterwards. Titanic was 58 miles away by his reckoning.',
    page: 'AmInq01Rostron01',
  },
  {
    id: 'gibson-rockets', who: 'gibson', t: at(1, 30), when: 'After 1:00 AM', evidence: 'estimated', lead: true,
    line: 'He remarked to me that a ship was not going to fire rockets at sea for nothing.',
    words: ['He remarked to me that a ship was not going to fire rockets at sea for nothing.'],
    place: 'On the bridge of Californian', spot: null, view: 'map', ship: 'californian',
    context: 'Gibson was talking with the second officer, Herbert Stone, as they watched rockets in the distance. Her captain was told of them, but her wireless operator was not woken until morning.',
    caveat: 'Stone agreed that he had quite possibly said it. He told the inquiry that he had not taken them for signals of distress. The two men’s clocks were not Titanic’s, so the minute is a guess.',
    page: 'BOTInq07Gibson01', q: 7529,
  },
  {
    id: 'pitman-back', who: 'pitman', t: at(2, 22), when: 'After 2:20 AM', evidence: 'estimated',
    line: 'I said, “Now, men, we will pull toward the wreck.” Everyone in my boat said it was a mad idea',
    words: ['As soon as she disappeared I said, “Now, men, we will pull toward the wreck.” Everyone in my boat said it was a mad idea, because we had far better save what few we had in my boat than go back to the scene of the wreck and be swamped by the crowds that were there.'],
    place: 'In boat 5', spot: null, view: 'map',
    context: 'Pitman gave way to the others. They took in their oars and lay still.',
    page: 'AmInq04Pitman03',
  },
  {
    id: 'pitman-cries', who: 'pitman', t: at(2, 30), when: 'After 2:20 AM', evidence: 'estimated', lead: true,
    line: 'I would rather you did not speak about that.',
    words: ['I would rather you did not speak about that.', 'Well, I can not very well describe it. I would rather you would not speak of it.', 'There was a continual moan for about an hour.'],
    place: 'In boat 5', spot: null, view: 'map',
    context: 'Senator Smith had asked about the cries of the people in the water, and asked three times. These are the three answers.',
    page: 'AmInq04Pitman04',
  },
  {
    id: 'rostron-flare', who: 'rostron', t: at(2, 45, 20), when: 'About 2:45 AM', evidence: 'estimated', lead: true,
    line: 'It was showing just for a few seconds and I passed the remark that she must still be afloat.',
    words: ['At 20 minutes to 3 I saw the green flare, which is the White Star Company’s night signal, and naturally, knowing I must be at least 20 miles away, I thought it was the ship herself still. It was showing just for a few seconds and I passed the remark that she must still be afloat.'],
    place: 'On Carpathia', spot: null, view: 'map', ship: 'carpathia',
    context: 'The light was a flare in boat 2. Titanic had been gone for nearly half an hour.',
    caveat: 'Rostron went by Carpathia’s clock. The map shows it in Titanic’s time, a few minutes later.',
    page: 'BOTInq28Rostron01', q: 25394,
  },
  {
    id: 'boxhall-green', who: 'boxhall', t: at(2, 47), when: 'After 2:20 AM', evidence: 'estimated',
    line: 'I was showing green lights in the boat then, to try and get the other boats together',
    words: ['I was showing green lights in the boat then, to try and get the other boats together, trying to keep us all together.'],
    place: 'In boat 2', spot: null, view: 'map',
    context: 'Boxhall had put a box of green flares in the boat before it left. They were what Carpathia steered for.',
    page: 'BOTInq13Boxhall01',
  },
  {
    id: 'lowe-four', who: 'lowe', t: at(3, 0), when: 'About 3:00 AM', evidence: 'estimated', lead: true,
    line: 'I rowed off to the wreckage and around the wreckage and I picked up four people.',
    words: ['Then I went off and I rowed off to the wreckage and around the wreckage and I picked up four people.', 'Four alive.'],
    place: 'In boat 14', spot: null, view: 'map',
    context: 'Lowe had moved his passengers into other boats so that he could go back. He waited until the cries had thinned out, for fear of being swamped. One of the four died.',
    page: 'AmInq05Lowe06',
  },
  {
    id: 'abelseth-dawn', who: 'abelseth', t: at(4, 2), when: 'About dawn', evidence: 'estimated',
    line: 'I said to him, “We can see a ship now. Brace up.”',
    words: ['I said to him, “We can see a ship now. Brace up.” And I took one of his hands and raised it up like that (illustrating), and I took him by the shoulder and shook him, and he said, “Who are you?”'],
    place: 'On collapsible A', spot: null, view: 'map',
    context: 'The boat was half under water, and those on it had stood in it all night. Abelseth held the man up for as long as he could. The man died about half an hour later.',
    page: 'AmInq13Abelseth01',
  },
  {
    id: 'rostron-boat', who: 'rostron', t: at(4, 12), when: '4:10 AM, by Carpathia’s clock', evidence: 'documented', lead: true,
    line: 'At 4:10 I got the first boat alongside.',
    words: ['At 4:10 I got the first boat alongside.'],
    place: 'On Carpathia', spot: null, view: 'map', ship: 'carpathia',
    context: 'It was boat 2, with Joseph Boxhall in charge. It took until after eight o’clock to bring in all of the others.',
    page: 'AmInq01Rostron01',
  },
];

/** Every account, in the order of the night. */
export const ACCOUNTS: Account[] = COMPLETE.sort((a, b) => a.t - b.t);

export const accountById = (id: string): Account | undefined => ACCOUNTS.find((a) => a.id === id);
export const personOf = (a: Account): Person => PEOPLE[a.who];

/* ------------------------------------------------------------ where it was said */

const US_DAYS: Record<number, string> = {
  1: '19 April', 2: '20 April', 4: '23 April', 5: '24 April', 7: '25 April', 9: '27 April', 10: '29 April', 11: '30 April',
  12: '2 May', 13: '3 May', 14: '4 May', 15: '9 May', 16: '16 May', 18: '25 May',
};
const UK_DAYS: Record<number, string> = {
  2: '3 May', 3: '7 May', 4: '8 May', 5: '9 May', 6: '10 May', 7: '14 May', 9: '16 May', 10: '17 May', 11: '20 May', 12: '21 May',
  13: '22 May', 14: '23 May', 15: '24 May', 28: '21 June',
};
/** Sworn or signed statements handed in, rather than spoken. */
const WRITTEN: Partial<Record<PersonId, string>> = { douglas: 'Affidavit', ryerson: 'Affidavit', smith: 'Statement' };

export interface Said { url: string; title: string; where: string }

/** Which inquiry, on which day, and the page of the transcript. */
export function saidAt(a: Account): Said {
  const american = a.page.startsWith('AmInq');
  const day = Number(/\d\d/.exec(a.page)![0]);
  const date = (american ? US_DAYS : UK_DAYS)[day];
  return {
    url: `https://www.titanicinquiry.org/${american ? 'USInq' : 'BOTInq'}/${a.page}.php`,
    title: `${WRITTEN[a.who] ?? 'Testimony'} of ${personOf(a).name}`,
    where: `${american ? 'United States Senate Inquiry' : 'British Wreck Commissioner’s Inquiry'}, ${date} 1912${a.q ? `, question ${a.q}` : ''}`,
  };
}

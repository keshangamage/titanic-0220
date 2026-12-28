import type { EventRecord } from './types';

const s = (id: string, supports: string) => ({ id, supports });

/**
 * The night in order. Times follow the working in docs/research/timeline.md.
 * "Documented" means a named source supports what happened; the minute may still
 * be approximate, and the wording says so.
 */
export const events: EventRecord[] = [
  {
    id: 'calm', t: 0, title: 'A calm, moonless night', when: '11:35 PM', evidence: 'documented',
    body: 'Titanic steams west at about 22 knots. The sea is flat, the sky is clear and the air is near freezing. Several ships have reported ice ahead during the day.',
    sources: [s('br-weather', 'Clear sky, no moon, and the falling temperature.'), s('br-messages', 'The ice warnings and the course.'), s('br-findings', 'Her speed, “about 22 knots”.')],
  },
  {
    id: 'bells', t: 255, title: 'Three bells from the crow’s nest', when: 'About 11:39 PM', evidence: 'estimated',
    body: 'Lookout Frederick Fleet strikes the bell three times and telephones the bridge. First Officer Murdoch orders the helm over, and the bow begins to swing to port.',
    caveat: 'How many seconds passed between the warning and the impact is not known. Estimates run from about 37 to 60.',
    sources: [s('bi-lee', 'The bells and the telephone call, from the other lookout.'), s('bi-hichens', 'The helm order, from the man at the wheel.'), s('br-collision', 'The turn of about two points before impact.')],
  },
  {
    id: 'collision', t: 300, title: 'Iceberg collision', when: 'About 11:40 PM', evidence: 'documented', major: true,
    body: 'The starboard bow strikes the iceberg below the waterline. Contact lasts only seconds. Many aboard feel no more than a slight jar, and ice falls on the forward well deck.',
    caveat: 'Witnesses put the iceberg’s height anywhere from the forecastle to about 100 feet. Its shape and colour here are estimates.',
    sources: [s('br-extent', 'The time, and damage about ten feet above the keel.'), s('ai-rowe', '“A slight jar”, felt at the stern.'), s('bi-scarrott', 'Ice on the well deck.'), s('titanic-belfast', 'The sighting and collision.')],
  },
  {
    id: 'engines-stop', t: 660, title: 'The engines stop for the last time', when: 'About 11:46 PM', evidence: 'estimated',
    body: 'The watertight doors have been closed from the bridge. After moving slowly for a short time, the ship comes to rest.',
    caveat: 'Accounts of the engine orders conflict, and none settles whether the engines had reversed before the impact.',
    sources: [s('br-collision', 'The watertight doors closed at once.'), s('ai-olliver', 'The engines ordered ahead after the collision.'), s('bi-dillon', 'The engines, seen from the engine room.')],
  },
  {
    id: 'steam', t: 720, title: 'Steam roars from the funnels', when: 'About 11:47 PM to 12:58 AM', evidence: 'estimated',
    body: 'With the engines stopped, excess steam is released high on the funnels. The noise makes it hard to talk on deck and hard to hear wireless signals. It lasts for about an hour.',
    sources: [s('beesley', 'The noise, likened to twenty locomotives.'), s('halpern-chron', 'When it began.'), s('fitch-2026', 'When it ended.')],
  },
  {
    id: 'list', t: 900, title: 'A lean to starboard', when: 'About 11:50 PM', evidence: 'documented',
    body: 'Water stands about 14 feet above the keel in the forward compartments. An instrument in the wheelhouse shows the ship leaning about five degrees to starboard.',
    sources: [s('ai-hichens', 'The reading of the instrument.'), s('br-gradual', 'The depth of water after ten minutes.')],
  },
  {
    id: 'midnight', t: 1500, title: 'Midnight', when: '12:00 AM', evidence: 'estimated', major: true,
    body: 'The date becomes 15 April. From outside the ship still looks almost level, down by about one degree. Below, six compartments have been opened to the sea and the forward holds are filling.',
    caveat: 'The trim is a later estimate. Open the hull to compare the two.',
    sources: [s('halpern-trim', 'About one degree of trim at midnight.'), s('br-flooding', 'Which spaces were taking water.')],
  },
  {
    id: 'uncover', t: 1800, title: 'Lifeboats uncovered', when: 'About 12:05 AM', evidence: 'documented',
    body: 'Captain Smith orders the lifeboats made ready. Below, water is entering the mail room, where clerks have been moving sacks to a higher deck.',
    sources: [s('br-boats', 'The order, at “about 12.5”.'), s('bi-boxhall-a', 'Water in the mail room.')],
  },
  {
    id: 'andrews', t: 2820, title: 'An hour, perhaps an hour and a half', when: 'About 12:22 AM', evidence: 'estimated',
    body: 'After inspecting the damage, designer Thomas Andrews tells Captain Smith how long the ship may have. Fourth Officer Boxhall later recalls the estimate as an hour to an hour and a half.',
    sources: [s('bi-boxhall-b', 'The estimate, as Smith repeated it to Boxhall.'), s('halpern-chron', 'When the conversation probably took place.')],
  },
  {
    id: 'cqd', t: 3120, title: 'First distress call', when: 'About 12:27 AM', evidence: 'estimated',
    body: 'Wireless operators Jack Phillips and Harold Bride begin calling for help with CQD. The station at Cape Race and several ships hear it.',
    caveat: 'The British inquiry gave 12:15. Other ships’ logs, converted to Titanic’s clock, point to about 12:27.',
    sources: [s('ur-distress', 'The call logged at 10:25 PM, New York time.'), s('ai-pv-mounttemple', 'The same call in Mount Temple’s log.'), s('br-assist', 'The inquiry’s earlier time.'), s('halpern-chron', 'The conversion between clocks.')],
  },
  {
    id: 'carpathia', t: 3720, title: 'Carpathia turns towards the call', when: 'About 12:37 AM', evidence: 'estimated',
    body: 'RMS Carpathia, about 58 miles away by her captain’s reckoning, hears the call and turns towards the position given. That position proves to be about 13 miles from the wreck.',
    sources: [s('bi-rostron', 'The call as it reached Carpathia, and the distance.'), s('halpern-chron', 'The time, and the error in the position.')],
  },
  {
    id: 'boat-7', t: 3900, title: 'First lifeboat lowered', when: 'About 12:40 AM', evidence: 'estimated', major: true,
    body: 'Boat 7 leaves the starboard side with many places empty. Eighteen boats will be lowered in the next hour and a half, with too few places for everyone aboard.',
    caveat: 'Every launch time is an estimate. Studies differ by up to about 20 minutes for some boats.',
    sources: [s('fitch-2026', 'The order and times used here.'), s('br-boats', 'The inquiry’s times, about five minutes later for this boat.'), s('halpern-boats', 'An alternative sequence.')],
  },
  {
    id: 'early-boats', t: 4200, title: 'The early boats', when: '12:45 AM', evidence: 'estimated',
    body: 'Boats 7 and 5 are away on the starboard side. The bow is down by about three degrees, and the ship still leans slightly to starboard. Many aboard are not yet convinced that she will sink.',
    sources: [s('fitch-2026', 'Which boats had left.'), s('halpern-trim', 'The ship’s angle.'), s('beesley', 'The mood on deck, by a survivor.')],
  },
  {
    id: 'rocket-first', t: 4320, title: 'First distress rocket', when: 'About 12:47 AM', evidence: 'estimated',
    body: 'White rockets are fired from the starboard side, and will go up at intervals for about an hour. A ship’s lights are seen in the distance, but she does not respond.',
    caveat: 'Both 1912 inquiries concluded that the ship was the Californian. How far away she was is still debated.',
    sources: [s('bi-boxhall-a', 'Firing the rockets, and the ship on the horizon.'), s('br-assist', 'About eight rockets, from about 12:45.'), s('halpern-colour', 'That they burst into white stars.')],
  },
  {
    id: 'sos', t: 4920, title: 'The call becomes SOS', when: 'About 12:57 AM', evidence: 'estimated',
    body: 'Mount Temple logs Titanic using the newer signal SOS alongside CQD. Within a minute or so, the roar of steam from the funnels seems to have stopped.',
    sources: [s('ai-pv-mounttemple', 'The signal, logged at 10:55 PM New York time.'), s('fitch-2026', 'The end of the steam.')],
  },
  {
    id: 'boat-8', t: 5100, title: 'Boats leave from the port side', when: 'About 1:00 AM', evidence: 'estimated',
    body: 'Boat 8 is the first lowered on the port side in the order used here.',
    caveat: 'Studies disagree about whether boat 6 went before it.',
    sources: [s('fitch-2026', 'Boat 8 before boat 6.'), s('halpern-boats', 'Boat 6 before boat 8.')],
  },
  {
    id: 'br4', t: 6300, title: 'Boiler room 4 begins to flood', when: 'About 1:20 AM', evidence: 'estimated',
    body: 'Water is rising through the floor of boiler room 4, and many of the men below are sent up on deck. The lean to starboard has gone, and for a short time the ship is upright.',
    sources: [s('bi-dillon', 'Water through the floor, and dry spaces farther aft.'), s('br-gradual', 'The men sent up.'), s('halpern-boats', 'The ship briefly upright.')],
  },
  {
    id: 'deepening', t: 6900, title: 'The bow settles deeper', when: '1:30 AM', evidence: 'estimated', major: true,
    body: 'The bow is down by more than four degrees, and the ship has begun to lean to port. Boiler rooms that the iceberg never touched are starting to flood.',
    sources: [s('halpern-trim', 'The ship’s angle.'), s('br-observations', 'Water passing over one bulkhead after another.')],
  },
  {
    id: 'boats-13-15', t: 7320, title: 'Boats 13 and 15', when: 'About 1:37 AM', evidence: 'estimated',
    body: 'Boat 13 drifts aft as it reaches the water, and boat 15 comes down almost on top of it. The people in 13 cut the ropes in time.',
    sources: [s('beesley', 'What happened, by a passenger in boat 13.'), s('fitch-2026', 'When it happened.')],
  },
  {
    id: 'well-deck', t: 8100, title: 'The forward well deck floods', when: 'About 1:50 AM', evidence: 'estimated',
    body: 'The sea covers the forward well deck, and the lean to port has become heavy. At boat 10 there is a gap of more than two feet between the deck and the boat.',
    sources: [s('bi-bride-b', 'The well deck awash, as Phillips described it.'), s('ai-evans', 'The gap at boat 10.')],
  },
  {
    id: 'rocket-last', t: 8220, title: 'Last distress rocket', when: 'About 1:52 AM', evidence: 'estimated',
    body: 'The last rocket goes up. The British inquiry accepted that about eight were fired, and a later study argues for about twelve.',
    caveat: 'Twelve are shown here, evenly spaced.',
    sources: [s('br-assist', 'About eight rockets.'), s('halpern-dozen', 'The case for about twelve.'), s('fitch-2026', 'The time of the last.')],
  },
  {
    id: 'boat-c', t: 8700, title: 'Collapsible C', when: 'About 2:00 AM', evidence: 'estimated',
    body: 'The last boat lowered on the starboard side scrapes down the hull because the ship is leaning so far to port.',
    sources: [s('ai-rowe', 'The descent, by the man in charge of the boat.'), s('fitch-2026', 'The time.')],
  },
  {
    id: 'boat-d', t: 9000, title: 'The last boat is lowered', when: 'About 2:05 AM', evidence: 'estimated', major: true,
    body: 'Collapsible D leaves the port side as the forecastle slips under. Two collapsible boats remain on the roof of the officers’ quarters. The electric lights are beginning to redden.',
    sources: [s('ai-bright', 'The forecastle going under.'), s('ai-woolner', 'The reddening lights.'), s('fitch-2026', 'The time.')],
  },
  {
    id: 'wireless-end', t: 9240, title: 'The last wireless calls', when: 'About 2:05 to 2:10 AM', evidence: 'estimated',
    body: 'The captain has released the wireless operators, but Phillips goes back to the key as the power fails. The time of the final signal is known only to within several minutes.',
    sources: [s('bi-bride-b', 'Phillips still sending, by his colleague.'), s('halpern-chron', 'The time.')],
  },
  {
    id: 'awash', t: 9300, title: 'Water nears the boat deck', when: '2:10 AM', evidence: 'estimated',
    body: 'The bow is down by about eight degrees, and the sea has reached the forward end of the superstructure. Crew struggle to free the last two collapsible boats. Hundreds of people are still aboard.',
    sources: [s('bi-brown', 'Work on collapsible A.'), s('bi-lightoller-b', 'Work on collapsible B.'), s('halpern-trim', 'The ship’s angle.')],
  },
  {
    id: 'bridge', t: 9600, title: 'The bridge goes under', when: 'About 2:15 AM', evidence: 'estimated',
    body: 'The ship dips forward and the sea covers the bridge. Collapsibles A and B are washed off the deck, one flooded and the other upside down.',
    sources: [s('ai-lightoller', 'The bridge and the crow’s nest.'), s('bi-brown', 'Collapsible A washing clear.'), s('bi-lightoller-b', 'Collapsible B, upside down.')],
  },
  {
    id: 'funnel', t: 9660, title: 'The forward funnel falls', when: 'About 2:16 AM', evidence: 'estimated',
    body: 'The first funnel collapses into the water close to the overturned boat. The stern continues to rise.',
    sources: [s('bi-lightoller-b', 'The fall of the funnel, seen from the water.')],
  },
  {
    id: 'break', t: 9720, title: 'The lights fail and the hull breaks', when: 'About 2:17 AM', evidence: 'estimated', major: true,
    body: 'The lights go out, and the hull parts between the third and fourth funnels. Both 1912 inquiries concluded that she sank in one piece. The wreck, found in 1985, showed that the witnesses who saw her break were right.',
    caveat: 'This is one plausible reading. The angle, and whether the hull failed first at the top or the bottom, are still debated.',
    sources: [s('bi-symons', 'The lights and the breakup, from boat 1.'), s('ai-evans', '“She parted between the third and fourth funnels.”'), s('br-final', 'The 1912 finding that she did not break.'), s('mfp-2009', 'Where the hull failed.'), s('sciam-2012', 'The competing explanations.')],
  },
  {
    id: 'stern', t: 9780, title: 'The stern settles back', when: 'About 2:18 AM', evidence: 'estimated',
    body: 'Freed of the bow, the stern comes back almost level. Then its open end fills, and it begins to rise.',
    caveat: 'How steeply it rose is not known. Survivors described everything from a gentle slide to a vertical stand.',
    sources: [s('bi-symons', 'The stern righting itself.'), s('bi-ranger', 'The after part coming back “on a level keel”.'), s('mfp-2009', 'That the greatest angle can’t be fixed.')],
  },
  {
    id: 'gone', t: 9900, title: 'Titanic sinks', when: 'About 2:20 AM', evidence: 'documented', major: true,
    body: 'The last of the stern disappears, two hours and forty minutes after the collision. Third Officer Pitman notes the time by his watch. About 1,500 people lose their lives.',
    sources: [s('ai-pitman-a', '“2.20 exactly, ship’s time”.'), s('br-final', 'The time she foundered.'), s('noaa-icebergs', 'The interval from collision to sinking.')],
  },
];

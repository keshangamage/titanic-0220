import type { Evidence, EventRecord } from './types';

interface Note { title: string; evidence: Evidence; body: string }

/** What was decided by us rather than by the record. */
export const RECONSTRUCTION_NOTES: Note[] = [
  { title: 'The clock', evidence: 'estimated',
    body: 'Times are Titanic’s own, before any adjustment. Her clocks were due to go back 47 minutes that night, and researchers think this hadn’t been done when she struck. Times taken from other ships’ logs depend on that conclusion.' },
  { title: 'The ship', evidence: 'estimated',
    body: 'An original model, built from published dimensions and measured from plans and photographs. The hull displaces what the ship displaced, within about one percent. Small fittings are simplified.' },
  { title: 'Trim, list and sinking', evidence: 'estimated',
    body: 'The angle of the ship follows a published series based on eyewitness accounts, and is interpolated between its points. It may run up to ten minutes fast at the forward decks.' },
  { title: 'Water inside the hull', evidence: 'illustrative',
    body: 'Fixed where a witness described a depth, and filled in between. After about 1:20 AM nobody who survived saw the boiler rooms, so later stages follow from the ship’s angle and the height of the bulkheads. This is not an engineering simulation.' },
  { title: 'The damage', evidence: 'estimated',
    body: 'Not one long gash. Edward Wilding, a naval architect at the builders, calculated openings of about twelve square feet in all, and sonar work in the 1990s reported six thin, separate ones. Their exact places here are illustrative.' },
  { title: 'The last minutes', evidence: 'estimated',
    body: 'Survivors’ accounts conflict. This shows one plausible sequence: the hull parts at a shallow angle, the stern settles back, fills and goes under. Funnels two to four falling is illustrative.' },
  { title: 'The sky', evidence: 'documented',
    body: 'The stars are where they stood that night, from the Yale Bright Star Catalogue. The bright object rising in the south-east is Jupiter. The moon was below the horizon. Which stars stood behind the ship after she stopped depends on her heading, which is an estimate.' },
  { title: 'Light', evidence: 'illustrative',
    body: 'The real night was much darker than this. Which cabin windows were lit is not known. Underwater, almost nothing would have been visible.' },
  { title: 'The rooms you can walk in', evidence: 'estimated',
    body: 'Layouts are measured from plans of Titanic. No photograph of her staircase or the inside of her wheelhouse is known, and only one of her wireless room, so surfaces and fittings follow her sister ship Olympic, museum pieces and the wreck. Each thing you walk up to says what is known about it and what is not.' },
  { title: 'The wreck today', evidence: 'illustrative',
    body: 'Our drawing, made from what divers and robots reported between 1985 and 2021. Nobody publishes a survey of these rooms every year, so how they look right now isn’t known. Each thing says what became of it and when it was last reported, or that we found no report. The shape of each hole, the rust, the silt, the lamps and the place of each fallen piece are ours. A visitor there would see far less.' },
  { title: 'The rescue map', evidence: 'estimated',
    body: 'The ships’ positions come from their own messages and logs, and between those places each one is moved along at the course and speed she reported. No ship knew her place to better than a few miles. The coast is modern, and the ice is an outline drawn through several ships’ reports.' },
  { title: 'What people said', evidence: 'documented',
    body: 'Words in quotation marks are evidence given to the two inquiries of 1912, nearly all of it spoken under oath, and each was checked against the transcript. Dots show where words were left out, and each new paragraph is a separate answer. Few witnesses gave an exact minute, so most times are estimates. A mark shows the deck and the part of the ship, not the exact spot. In the lifeboat view you are in boat 7, whoever is speaking. People remembered that night differently, and some were wrong.' },
  { title: 'People', evidence: 'illustrative',
    body: 'More than 2,200 people were aboard. They are not drawn, out of respect and because we can’t know where each of them was.' },
  { title: 'Sound', evidence: 'illustrative',
    body: 'Everything you hear is synthesised. There are no voices and no music. The wireless signals are not a transcript.' },
];

interface Section { title: string; body: string; sources: EventRecord['sources'] }

export const RESCUE: Section[] = [
  { title: 'Carpathia arrives',
    body: 'RMS Carpathia steered between icebergs through the last hours of darkness, firing rockets to show she was coming. She stopped at about 4:00 AM, and at 4:10, as day was breaking, took in the people from boat 2. The last survivors were aboard by between 8:00 and 8:30.',
    sources: [{ id: 'br-rescue', supports: 'Carpathia’s approach and the time of the first boat.' }, { id: 'ur-rescue', supports: 'The time of the last boat.' }] },
  { title: 'The people',
    body: 'About 1,500 people died, and just over 700 survived. The inquiries did not agree on exact totals: the British report counted 711 saved out of 2,201, and the American report 706 out of 2,223. Later research suggests 712 of 2,207.',
    sources: [{ id: 'br-saved', supports: 'The British figures.' }, { id: 'ur-totals', supports: 'The American figures.' }, { id: 'halpern-saved', supports: 'Later totals.' }] },
  { title: 'Those who stayed at their work',
    body: 'The engineers kept the lights burning almost to the end, and none of them survived. The ship’s musicians played as the boats were lowered, and all of them died. What they played last is not known. Jack Phillips went on sending after he had been released. His colleague Harold Bride survived. Phillips did not.',
    sources: [{ id: 'br-final', supports: 'Lights burning almost to the last.' }, { id: 'bi-robinson', supports: 'The band still playing as boat 11 left.' }, { id: 'bi-bride-b', supports: 'Phillips returning to the key.' }] },
  { title: 'What changed',
    body: 'The first international convention for safety of life at sea was signed in London on 20 January 1914. It called for a place in the boats for everyone aboard, a continuous radio watch on larger ships, and a patrol to warn of ice in the North Atlantic. The Ice Patrol still operates today.',
    sources: [{ id: 'imo', supports: 'The signing of the convention.' }, { id: 'tna-solas', supports: 'What it required.' }, { id: 'whoi', supports: 'The Ice Patrol.' }] },
  { title: 'The wreck',
    body: 'A French and American expedition found the wreck on 1 September 1985, more than 12,400 feet down. It lies in two main parts. It is a memorial as well as an archaeological site, and is protected by law and international agreement.',
    sources: [{ id: 'whoi-1985', supports: 'The discovery.' }, { id: 'noaa-titanic', supports: 'The protection of the wreck.' }, { id: 'wreck-1986', supports: 'The first dives to it.' }] },
];

# What people said: how the accounts were chosen and placed

Notes behind `src/data/accounts.ts`. Checked on 28 December 2026.

## Where the words come from

Only evidence given to the two official inquiries of 1912: the United States Senate inquiry (38 accounts here) and the British Wreck Commissioner’s inquiry (24). Nearly all of it was spoken under oath. Three passengers sent it in writing, and the app says so: Mahala Douglas and Emily Ryerson an affidavit, and Eloise Smith a statement. The transcripts are those of the [Titanic Inquiry Project](https://www.titanicinquiry.org/).

Left out on purpose:

- Memoirs, newspaper interviews and radio talks. Lightoller’s “thousand knives”, for example, comes from his book of 1935.
- Anything known only from someone else’s book.

## Rules for quoting

- Word for word, with the spelling of the transcript. Only quotation marks and dashes are set as in a book.
- “…” marks words left out, also at the start or the end.
- Each paragraph is a separate answer. Two answers are never joined into one.
- Where an answer makes no sense without its question, the question is shown.
- `node tools/check-quotes.mjs` fetches every page and compares every quotation with it, including the question numbers of the British inquiry. On 28 December 2026: 158 quotations, 50 pages, all match.

The sentences around a quotation are ours. They say who the person was, what was going on, and where others disagreed.

## How certain the time is

Few witnesses gave a minute. A time is marked **documented** where the speaker or the record states it, and **estimated** otherwise. Estimates come from what the speaker describes, in this order:

1. An event with a known time, such as the collision.
2. A lifeboat. Its time is the one used in the rest of the app, from the study of 2026, and that is itself an estimate.
3. The depth of the water where the speaker stood.

In the last minutes the moment is chosen so that the ship in the app matches the words. Abelseth said it was “only about 5 feet down to the water”, so his account stands where that part of the deck is about that high.

## How certain the place is

The mark shows the deck and the part of the ship. It isn’t a measured spot. A few cases:

| Account | Placed | Why |
| --- | --- | --- |
| Buckley, wet floor | Low down, near the bow | He didn’t say where his cabin was. Water could only have come so soon there |
| Pickard | Boat 9 | He didn’t notice the number. The study of 2026 places him there |
| Abelseth, the old couple | Boat deck, starboard | He said only that the port boats had gone |
| Anyone in a lifeboat | Seen from boat 7 | The app has one lifeboat view |

## Where they disagree

The app shows both sides, and doesn’t correct a speaker silently.

- **Did she break?** Ryerson saw it, and Symons saw the stern right itself. Lightoller was certain that she didn’t, and both inquiries agreed with him. The wreck shows that she did.
- **Were the engines reversed?** Boxhall heard Murdoch say so. Barrett saw only the signal to stop.
- **Was there haze?** Lee said so. Boxhall saw none, and the British report found the night clear.
- **Was third class held back?** Buckley and Abelseth told of a shut gate. The British report found that nobody had been held back.
- **How long was Joughin in the water?** He thought more than two hours. That is doubted.

## What decides which one is on screen

`src/accounts/schedule.ts`. Each account needs time to be read, and at 10× several fall into the same few seconds. The main ones are placed first, beginning with those that can be seen from the view that is open. The rest appear where there is room, and all are in the list. The choice depends only on the time, the view and the speed, so going back brings the same words back.

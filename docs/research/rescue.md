# The rescue map: where the other ships were

Notes behind `src/map/ships.ts` and `src/map/moments.ts`. Checked on 28 December 2026.

## How certain it is

The messages and most of the times are **documented**: several operators logged them that night. The places are **estimated**. No ship knew her position to better than a few miles, and between two known places the map only moves her along a steady course. Everything on the map is therefore marked Estimated.

Distances in the app are nautical miles to where Titanic really lay. The distances in the records are to the position she *sent*, so the two differ by up to 13 miles.

## Time

- Wireless logs were kept in New York time. Titanic’s own time was 2 hours 2 minutes ahead of it (see `timeline.md`). In code: `ny(h, m)`.
- Carpathia’s clock ran about 5 minutes behind Titanic’s (Halpern 2010). Rostron’s “12:35” becomes 12:40, and his “4:00” becomes 4:05.
- The map ends at 4:15, when the first boat was alongside: 4:10 in the British report, by Carpathia’s time.

## Titanic

| What | Where | Source |
| --- | --- | --- |
| First position sent, from 12:27 | 41° 44′ N, 50° 24′ W | British list of messages |
| Corrected position, from about 12:37 | 41° 46′ N, 50° 14′ W | the same |
| Wreck, boilers | 41° 43.5′ N, 49° 56.8′ W | see `timeline.md` |

From the corrected position to the wreck is 13.1 miles, and from the first one 20.3.

## Each ship

Reckoned from these figures. “To the sent position” is what the app works out, for comparison with the record.

| Ship | Known place | Course and speed used | The record says | The app gives |
| --- | --- | --- | --- | --- |
| Carpathia | 58 miles from the sent position on the reverse of N 52° W, New York 10:38 PM | Straight to the boats, 13 to 14 knots | 58 miles (Rostron) | 58 |
| Mount Temple | 41° 25′ N, 51° 14′ W, New York 10:40 PM | N 65° E, 11½ knots, stopped 3:41 | 49 miles (US report) | 50 |
| Birma | From her own distances | N 45° E, 13 knots | 70 miles at 12:25 AM, 50 at 1:58, New York time | 70, 50 |
| Frankfurt | 39° 47′ N, 52° 10′ W, New York 10:25 PM | To the sent position, 13 knots, from 11:25 PM New York | 153 miles | within 8 |
| Baltic | 42° 02′ N, 45° 02′ W, New York 11:05 PM | N 86° W, 16.4 knots | about 243 miles at about 11 PM | 233 |
| Virginian | 170 miles north of the sent position | South, 17 knots | “170 miles N. of ‘Titanic’” | 170 |
| Olympic | 40° 52′ N, 61° 18′ W, 4:24 AM Greenwich time | N 84° E, 22 knots | 505 to 512 miles | 502 |
| Cincinnati | 37° 36′ N, 54° 44′ W, New York 11:05 PM | None known, so she stands still | | |
| Californian | 42° 05′ N, 50° 07′ W (her captain) | Stopped, head E.N.E. by compass | 19½ miles from the sent position (her captain); 8 to 10 from Titanic (British inquiry) | 19½; 23 from the wreck |

## Where the records disagree

- **Carpathia’s speed.** The British report gives 17½ knots. That fits 58 miles in about 3½ hours. The boats were nearer: about 46 miles from where she turned, which makes the average 13 to 14 knots.
- **Carpathia’s course.** N 52° W from where she turned would have taken her south-west of the boats. Rostron saw the flare half a point on the *port* bow, so his starting position cannot have been quite right. She is drawn straight to where she found them, without a turn that nobody described.
- **Californian.** Her captain’s position is more than 20 miles from the wreck. The British inquiry judged it not accurate, and put her no more than 8 to 10 miles away. The map uses the captain’s position, because it is the only one given, and shows the other finding as two dashed circles when she is chosen.
- **Virginian.** The US Navy’s chart placed her on the Halifax track, farther west. Her own message is used. Later research doubts that the last faint signals she reported were Titanic’s.
- **Olympic.** One list gives her latitude differently from the logs. 40° 52′ N is used.

## The ice

The outline joins the reports of Californian, Trautenfels, Paula, Mesaba, Mount Temple and Carpathia, and one passed on by Olympic. They describe a field running roughly north and south, about five miles wide, between about 42° 16′ and 41° 17′ N. The separate pieces drawn inside it are illustrative.

## The coast

Natural Earth, 1:50 million land, public domain, cut and simplified by `tools/coast.mjs`. It is the modern coast.

## Not drawn

La Provence, Ypiranga, Caronia, Celtic and Asian heard or passed on the calls, but their places are not known well enough. They are named in the list.

## Sources

- British inquiry, [wireless messages](https://www.titanicinquiry.org/BOTInq/BOTReport/botRepWireless.php), [the rescue](https://www.titanicinquiry.org/BOTInq/BOTReport/botRepRescue.php), [Californian](https://www.titanicinquiry.org/BOTInq/BOTReport/botRepCalifornian.php)
- US inquiry, [distress calls and ships near by](https://www.titanicinquiry.org/USInq/USReport/AmInqRep06.php), [Captain Knapp’s memorandum](https://www.titanicinquiry.org/USInq/AmInq17KnappMemo03.php), [Mount Temple’s wireless log](https://www.titanicinquiry.org/USInq/AmInq10PVMT01.php), [Arthur Rostron](https://www.titanicinquiry.org/USInq/AmInq01Rostron01.php), [James Moore](https://www.titanicinquiry.org/USInq/AmInq09Moore02.php)
- Samuel Halpern, [12:35 A.M. Apparent Time Carpathia](https://www.glts.org/articles/halpern/1235_ats_carpathia.html), and the [chronology](https://titanicology.com/Titanica/Chronology08-12-2026.pdf)
- [Birma](https://www.titanicinquiry.org/ships/birma.php), Titanic Inquiry Project
- [Natural Earth, 1:50m land](https://www.naturalearthdata.com/downloads/50m-physical-vectors/50m-land/)

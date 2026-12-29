import { describe, expect, it } from 'vitest';
import { at, formatClock } from '../../src/simulation/clock';
import { DURATION } from '../../src/simulation/constants';
import { readLink, readTime, withoutMoment, writeLink, type LinkView } from '../../src/state/link';

describe('times in a link', () => {
  it.each([
    ['2:16', at(2, 16)], ['2:16:20', at(2, 16, 20)], ['02:16', at(2, 16)], ['2.16', at(2, 16)], ['2:16am', at(2, 16)], [' 2:16 AM ', at(2, 16)],
    ['11:40', at(23, 40)], ['23:40', at(23, 40)], ['11:40pm', at(23, 40)], ['12:05', at(0, 5)], ['0:05', at(0, 5)], ['00:05', at(0, 5)], ['12:05am', at(0, 5)],
    ['11:35', 0], ['2:20', DURATION],
  ])('reads %s', (text, t) => expect(readTime(text)).toBe(t));

  it.each(['', '11:34', '2:20:01', '2:21', '14:16', '2:16pm', '11:40am', '12:05pm', '2:60', '2:16:60', '25:00', '216', 'now', '2:16; drop', '-2:16'])(
    'turns away %j', (text) => expect(readTime(text)).toBeNull());

  it('reads back every second of the night as it was written', () => {
    for (let t = 0; t <= DURATION; t++) expect(readLink(writeLink({ t, view: 'orbit', look: null }))!.t, formatClock(t, true)).toBe(t);
  });
});

describe('links', () => {
  it('are short enough to type', () => {
    expect(writeLink({ t: at(2, 16), view: 'staircase', look: null })).toBe('?at=2:16&view=staircase');
    expect(writeLink({ t: at(2, 16, 20), view: 'hull', look: [12.3456, -7, 1.5] })).toBe('?at=2:16:20&view=hull&look=12.35,-7,1.5');
  });

  it('keep every view and where the visitor looked', () => {
    const views: LinkView[] = ['cinematic', 'orbit', 'bridge', 'crowsnest', 'lifeboat', 'underwater', 'wireless', 'staircase', 'hull'];
    for (const view of views) {
      const place = { t: at(1, 5), view, look: [-12.5, 0, 3.25] };
      expect(readLink(writeLink(place))).toEqual(place);
    }
  });

  it('may hold only a time or only a view', () => {
    expect(readLink('?at=2:16')).toEqual({ t: at(2, 16), view: 'cinematic', look: null });
    expect(readLink('?view=Bridge')).toEqual({ t: 0, view: 'bridge', look: null });
  });

  it('survive having their punctuation encoded, and extra parts added by other sites', () => {
    expect(readLink('?at=2%3A16%3A20&view=staircase&look=1%2C2%2C3&utm_source=x')).toEqual({ t: at(2, 16, 20), view: 'staircase', look: [1, 2, 3] });
  });

  it('leave out what cannot be understood', () => {
    expect(readLink('')).toBeNull();
    expect(readLink('?utm_source=x')).toBeNull();
    expect(readLink('?at=noon&view=galley')).toBeNull();
    expect(readLink('?at=2:16&view=galley&look=1,2,3')).toEqual({ t: at(2, 16), view: 'cinematic', look: null });
    for (const bad of ['1,,3', '1,x', 'NaN', 'Infinity', '1;2'])
      expect(readLink(`?at=2:16&view=orbit&look=${bad}`)!.look, bad).toBeNull();
  });

  it('takes the moment out of an address and leaves the rest', () => {
    expect(withoutMoment('https://a.example/x/?at=2:16&view=staircase&look=1,2&read=boxhall-berg&ref=friend')).toBe('https://a.example/x/?ref=friend');
    expect(withoutMoment('https://a.example/?at=today&view=bridge')).toBe('https://a.example/');
    expect(withoutMoment('https://a.example/')).toBe('https://a.example/');
  });
});

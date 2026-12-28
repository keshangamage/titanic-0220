import { describe, expect, it } from 'vitest';
import { COMPARTMENTS } from '../../src/data/compartments';
import { events } from '../../src/data/events';
import { RECONSTRUCTION_NOTES, RESCUE } from '../../src/data/panels';
import { sources, sourceById } from '../../src/data/sources';
import { DURATION } from '../../src/simulation/constants';

const text = JSON.stringify([events, COMPARTMENTS, RECONSTRUCTION_NOTES, RESCUE]).toLowerCase();

describe('history', () => {
  it('lists events in order, inside the night, with unique ids', () => {
    for (let i = 1; i < events.length; i++) expect(events[i].t).toBeGreaterThan(events[i - 1].t);
    expect(events[0].t).toBe(0);
    expect(events.at(-1)!.t).toBe(DURATION);
    expect(new Set(events.map((e) => e.id)).size).toBe(events.length);
  });
  it('marks how sure we are of every event, and names sources for documented ones', () => {
    for (const e of events) {
      expect(['documented', 'estimated', 'illustrative']).toContain(e.evidence);
      if (e.evidence === 'documented') expect(e.sources.length, e.id).toBeGreaterThan(0);
    }
  });
  it('resolves every reference to a real entry with a web address', () => {
    const used = [...events, ...COMPARTMENTS, ...RESCUE].flatMap((x) => x.sources);
    for (const u of used) expect(sourceById(u.id).title.length).toBeGreaterThan(3);
    // One archive serves this paper over plain http only.
    for (const s of sources) expect(s.url).toMatch(/^(https:\/\/|http:\/\/(www\.titanicology|marconigraph)\.com\/)/);
    expect(new Set(sources.map((s) => s.id)).size).toBe(sources.length);
  });
  it('covers every checkpoint', () => {
    for (const t of [0, 300, 1500, 9900]) expect(events.some((e) => e.t === t), String(t)).toBe(true);
  });
  it('repeats none of the myths the brief rules out', () => {
    for (const myth of ['300-foot gash', '300-ft', 'unsinkable', 'exploded', 'explosion tore']) expect(text).not.toContain(myth);
  });
});

import { useEffect, useState } from 'react';
import type { RoomId } from '../rooms/types';
import type { Fate, WreckNote, WreckNotes } from './types';

export const FATE_LABEL: Record<Fate, string> = {
  there: 'Still there',
  fallen: 'Fallen',
  raised: 'Brought up',
  gone: 'Gone',
  unknown: 'Not known',
};

/** What these words mean, once, for whoever wants it exactly. */
export const FATE_MEANING: Record<Fate, string> = {
  there: 'It was in its place the last time anyone reported on it.',
  fallen: 'It has been seen, but not where it was.',
  raised: 'It has been brought to the surface.',
  gone: 'It was looked for, or its place was seen, and it was no longer there.',
  unknown: 'We found no report of it, or the reports disagree.',
};

/** Depth of the wreck: about 12,500 feet (docs/research/wreck.md, section 1). */
export const DEPTH = 3800;

const files = import.meta.glob<{ default: unknown }>('../data/rooms/*-wreck-notes.json');
const read = new Map<RoomId, WreckNotes>();

export async function wreckNotes(room: RoomId): Promise<WreckNotes> {
  const old = read.get(room);
  if (old) return old;
  const notes = (await files[`../data/rooms/${room}-wreck-notes.json`]()).default as WreckNotes;
  read.set(room, notes);
  return notes;
}

/** The words about a room in the wreck, without waiting for its model. */
export function useWreckNotes(room: RoomId | null): WreckNotes | undefined {
  const [, again] = useState(0);
  useEffect(() => {
    if (room && !read.has(room)) wreckNotes(room).then(() => again((n) => n + 1), () => {});
  }, [room]);
  return room ? read.get(room) : undefined;
}

/** What was written on what became of a thing of 1912. Its parts may have gone different ways. */
export const fatesOf = (notes: WreckNotes | undefined, id: string): WreckNote[] => notes?.things.filter((n) => n.of?.includes(id)) ?? [];

/** The year of the newest report that says anything of this room. */
export const lastSeen = (notes: WreckNotes): number => Math.max(...notes.visits.map((v) => v.year));

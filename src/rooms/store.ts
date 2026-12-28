import { create } from 'zustand';
import { subscribeWithSelector } from 'zustand/middleware';
import type { RoomId } from './types';

export type RoomStatus = 'idle' | 'loading' | 'ready' | 'failed';

interface RoomStore {
  status: Record<RoomId, RoomStatus>;
  /** The same for each room as it lies in the wreck. */
  wreck: Record<RoomId, RoomStatus>;
  /** The room on screen, once the picture has changed over to it. */
  shown: RoomId | null;
  /** The picture shows the wreck, not 1912. It follows `useView.today` once the change has been seen through. */
  today: boolean;
  /** The thing the visitor is walking to or standing at. */
  thing: string | null;
  /** Whether the visitor has already moved about, so the hint can go. */
  walked: boolean;
}

export const useRooms = create<RoomStore>()(
  subscribeWithSelector((): RoomStore => ({
    status: { bridge: 'idle', wireless: 'idle', staircase: 'idle' },
    wreck: { bridge: 'idle', wireless: 'idle', staircase: 'idle' },
    shown: null,
    today: false,
    thing: null,
    walked: false,
  })),
);

export const setRoomStatus = (id: RoomId, s: RoomStatus) =>
  useRooms.setState((r) => ({ status: { ...r.status, [id]: s } }));

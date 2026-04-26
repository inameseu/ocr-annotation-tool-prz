import { create } from 'zustand';

export interface PresenceUser {
  user_uuid: string;
  name: string | null;
  email: string;
}

interface PresenceState {
  byImage: Record<string, PresenceUser[]>;
  setAll: (map: Record<string, PresenceUser[]>) => void;
  apply: (imageId: string, users: PresenceUser[]) => void;
}

export const usePresenceStore = create<PresenceState>((set) => ({
  byImage: {},
  setAll: (map) => set({ byImage: map }),
  apply: (imageId, users) =>
    set((state) => {
      const next = { ...state.byImage };
      if (users.length === 0) delete next[imageId];
      else next[imageId] = users;
      return { byImage: next };
    }),
}));

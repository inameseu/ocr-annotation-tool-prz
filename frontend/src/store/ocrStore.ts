import { create } from 'zustand';

interface OcrState {
  running: Set<string>;
  start: (imageId: string) => void;
  finish: (imageId: string) => void;
  isRunning: (imageId: string) => boolean;
}

export const useOcrStore = create<OcrState>((set, get) => ({
  running: new Set(),
  start: (imageId) =>
    set((s) => {
      const next = new Set(s.running);
      next.add(imageId);
      return { running: next };
    }),
  finish: (imageId) =>
    set((s) => {
      if (!s.running.has(imageId)) return s;
      const next = new Set(s.running);
      next.delete(imageId);
      return { running: next };
    }),
  isRunning: (imageId) => get().running.has(imageId),
}));

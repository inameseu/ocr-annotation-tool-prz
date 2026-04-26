import { create } from 'zustand';
import type { Draft, Mode, Point } from '../types';

interface CanvasState {
  zoom: number;
  pan: Point;
  mode: Mode;
  selectedId: string | null;
  draft: Draft | null;
  cursorPos: Point;
  focusRequestId: string | null;
  focusNonce: number;
  editingPoints: Point[] | null;

  setZoom: (z: number) => void;
  setPan: (p: Point) => void;
  setMode: (m: Mode) => void;
  selectAnnotation: (id: string | null) => void;
  setDraft: (d: Draft | null) => void;
  setCursorPos: (p: Point) => void;
  resetView: () => void;
  focusAnnotation: (id: string) => void;
  clearFocusRequest: () => void;
  setEditingPoints: (p: Point[] | null) => void;
}

export const useCanvasStore = create<CanvasState>((set) => ({
  zoom: 1,
  pan: { x: 0, y: 0 },
  mode: 'select',
  selectedId: null,
  draft: null,
  cursorPos: { x: 0, y: 0 },
  focusRequestId: null,
  focusNonce: 0,
  editingPoints: null,

  setZoom: (zoom) => set({ zoom }),
  setPan: (pan) => set({ pan }),
  setMode: (mode) => set({ mode, draft: null, editingPoints: null }),
  selectAnnotation: (selectedId) => set({ selectedId, editingPoints: null }),
  setDraft: (draft) => set({ draft }),
  setCursorPos: (cursorPos) => set({ cursorPos }),
  resetView: () => set({ zoom: 1, pan: { x: 0, y: 0 } }),
  focusAnnotation: (id) =>
    set((s) => ({ selectedId: id, focusRequestId: id, focusNonce: s.focusNonce + 1, editingPoints: null })),
  clearFocusRequest: () => set({ focusRequestId: null }),
  setEditingPoints: (editingPoints) => set({ editingPoints }),
}));

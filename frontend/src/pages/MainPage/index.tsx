import { useEffect, useRef, useState } from 'react';
import { AppHeader } from '../../components/AppHeader';
import { Toasts } from '../../components/Toasts';
import { useEvents } from '../../hooks/useEvents';
import { usePresenceHeartbeat } from '../../hooks/usePresenceHeartbeat';
import { ImagePanel } from './ImagePanel';
import { AnnotationPanel } from './AnnotationPanel';
import { AnnotationCanvas } from './canvas/AnnotationCanvas';

const MIN_WIDTH = 180;
const MAX_WIDTH = 600;
const LEFT_KEY = 'mainpage:leftWidth';
const RIGHT_KEY = 'mainpage:rightWidth';

function loadWidth(key: string, fallback: number): number {
  const raw = localStorage.getItem(key);
  if (!raw) return fallback;
  const n = Number(raw);
  if (!Number.isFinite(n)) return fallback;
  return Math.min(Math.max(n, MIN_WIDTH), MAX_WIDTH);
}

export function MainPage() {
  const [selectedImageId, setSelectedImageId] = useState<string | null>(null);
  const [leftWidth, setLeftWidth] = useState(() => loadWidth(LEFT_KEY, 260));
  const [rightWidth, setRightWidth] = useState(() => loadWidth(RIGHT_KEY, 280));
  const containerRef = useRef<HTMLDivElement>(null);
  useEvents();
  usePresenceHeartbeat(selectedImageId);

  const startDrag = (side: 'left' | 'right') => (e: React.PointerEvent<HTMLDivElement>) => {
    e.preventDefault();
    const container = containerRef.current;
    if (!container) return;
    const rect = container.getBoundingClientRect();
    const target = e.currentTarget;
    target.setPointerCapture(e.pointerId);
    document.body.style.cursor = 'col-resize';
    document.body.style.userSelect = 'none';

    const onMove = (ev: PointerEvent) => {
      const raw =
        side === 'left' ? ev.clientX - rect.left : rect.right - ev.clientX;
      const clamped = Math.min(Math.max(raw, MIN_WIDTH), MAX_WIDTH);
      if (side === 'left') setLeftWidth(clamped);
      else setRightWidth(clamped);
    };
    const onUp = () => {
      target.releasePointerCapture(e.pointerId);
      document.body.style.cursor = '';
      document.body.style.userSelect = '';
      target.removeEventListener('pointermove', onMove);
      target.removeEventListener('pointerup', onUp);
      target.removeEventListener('pointercancel', onUp);
    };
    target.addEventListener('pointermove', onMove);
    target.addEventListener('pointerup', onUp);
    target.addEventListener('pointercancel', onUp);
  };

  useEffect(() => {
    localStorage.setItem(LEFT_KEY, String(leftWidth));
  }, [leftWidth]);
  useEffect(() => {
    localStorage.setItem(RIGHT_KEY, String(rightWidth));
  }, [rightWidth]);

  return (
    <div className="flex h-full flex-col">
      <AppHeader selectedImageId={selectedImageId} />
      <Toasts />
      <div ref={containerRef} className="flex min-h-0 flex-1">
        <aside
          style={{ width: leftWidth }}
          className="shrink-0 overflow-y-auto border-r border-gray-200 bg-white"
        >
          <ImagePanel selectedId={selectedImageId} onSelect={setSelectedImageId} />
        </aside>
        <div
          onPointerDown={startDrag('left')}
          onDoubleClick={() => setLeftWidth(260)}
          title="Drag to resize · double-click to reset"
          className="w-1 shrink-0 cursor-col-resize bg-gray-200 hover:bg-blue-400"
        />
        <main className="min-w-0 flex-1 bg-gray-100">
          <AnnotationCanvas imageId={selectedImageId} />
        </main>
        <div
          onPointerDown={startDrag('right')}
          onDoubleClick={() => setRightWidth(280)}
          title="Drag to resize · double-click to reset"
          className="w-1 shrink-0 cursor-col-resize bg-gray-200 hover:bg-blue-400"
        />
        <aside
          style={{ width: rightWidth }}
          className="shrink-0 overflow-y-auto border-l border-gray-200 bg-white"
        >
          <AnnotationPanel imageId={selectedImageId} />
        </aside>
      </div>
    </div>
  );
}

import { useEffect, useRef, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { MousePointer2, Square, Hexagon, Hand } from 'lucide-react';
import {
  annotationsQueryOptions,
  imagesQueryOptions,
  useCreateAnnotation,
  useDeleteAnnotation,
} from '../../../api/hooks';
import { useCanvasStore } from '../../../store/canvasStore';
import type { Mode, Point } from '../../../types';
import { AnnotationShape } from './AnnotationShape';
import { DraftShape } from './DraftShape';
import { EditHandles } from './EditHandles';
import { OcrLabel } from './OcrLabel';
import { CLOSE_THRESHOLD, MAX_ZOOM, MIN_ZOOM } from './utils/constants';
import { clamp, distance, toImageCoords } from './utils/coords';
import { rectToPoints } from './utils/geometry';

interface Props {
  imageId: string | null;
}

const MODE_BUTTONS: { mode: Mode; icon: typeof MousePointer2; label: string; key: string }[] = [
  { mode: 'select', icon: MousePointer2, label: 'Select', key: 'V' },
  { mode: 'rect', icon: Square, label: 'Rect', key: 'R' },
  { mode: 'polygon', icon: Hexagon, label: 'Polygon', key: 'P' },
  { mode: 'pan', icon: Hand, label: 'Pan', key: 'Space' },
];

export function AnnotationCanvas({ imageId }: Props) {
  const svgRef = useRef<SVGSVGElement>(null);
  const panStateRef = useRef<{ startX: number; startY: number; panX: number; panY: number } | null>(null);
  const [spaceHeld, setSpaceHeld] = useState(false);
  const [isPanning, setIsPanning] = useState(false);

  const zoom = useCanvasStore((s) => s.zoom);
  const pan = useCanvasStore((s) => s.pan);
  const mode = useCanvasStore((s) => s.mode);
  const draft = useCanvasStore((s) => s.draft);
  const selectedId = useCanvasStore((s) => s.selectedId);
  const setZoom = useCanvasStore((s) => s.setZoom);
  const setPan = useCanvasStore((s) => s.setPan);
  const setMode = useCanvasStore((s) => s.setMode);
  const setDraft = useCanvasStore((s) => s.setDraft);
  const setCursorPos = useCanvasStore((s) => s.setCursorPos);
  const selectAnnotation = useCanvasStore((s) => s.selectAnnotation);
  const resetView = useCanvasStore((s) => s.resetView);
  const focusRequestId = useCanvasStore((s) => s.focusRequestId);
  const focusNonce = useCanvasStore((s) => s.focusNonce);
  const clearFocusRequest = useCanvasStore((s) => s.clearFocusRequest);

  const imagesQuery = useQuery(imagesQueryOptions());
  const image = imagesQuery.data?.items.find((i) => i.uuid === imageId) ?? null;

  const annotationsQuery = useQuery({
    ...annotationsQueryOptions(imageId ?? ''),
    enabled: !!imageId,
  });
  const annotations = annotationsQuery.data ?? [];
  const selected = annotations.find((a) => a.uuid === selectedId) ?? null;

  const createAnnotation = useCreateAnnotation(imageId ?? '');
  const deleteAnnotation = useDeleteAnnotation(imageId ?? '');

  const effectiveMode: Mode = spaceHeld ? 'pan' : mode;

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      if (target && (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA')) return;

      if (e.key === ' ') {
        e.preventDefault();
        setSpaceHeld(true);
        return;
      }
      if (e.key === 'v' || e.key === 'V') setMode('select');
      else if (e.key === 'r' || e.key === 'R') setMode('rect');
      else if (e.key === 'p' || e.key === 'P') setMode('polygon');
      else if (e.key === 'Escape') {
        if (draft) setDraft(null);
        else setMode('select');
      } else if (e.key === '0') resetView();
      else if (e.key === '+' || e.key === '=') setZoom(clamp(zoom * 1.2, MIN_ZOOM, MAX_ZOOM));
      else if (e.key === '-') setZoom(clamp(zoom / 1.2, MIN_ZOOM, MAX_ZOOM));
      else if ((e.key === 'Delete' || e.key === 'Backspace') && selectedId && imageId) {
        deleteAnnotation.mutate({ path: { annotation_id: selectedId } });
        selectAnnotation(null);
      } else if (e.ctrlKey && (e.key === 'z' || e.key === 'Z')) {
        if (draft && draft.type === 'polygon' && draft.points.length > 0) {
          setDraft({ ...draft, points: draft.points.slice(0, -1) });
        }
      }
    };
    const onKeyUp = (e: KeyboardEvent) => {
      if (e.key === ' ') setSpaceHeld(false);
    };
    window.addEventListener('keydown', onKeyDown);
    window.addEventListener('keyup', onKeyUp);
    return () => {
      window.removeEventListener('keydown', onKeyDown);
      window.removeEventListener('keyup', onKeyUp);
    };
  }, [draft, selectedId, imageId, zoom, setMode, setDraft, resetView, setZoom, deleteAnnotation, selectAnnotation]);

  const toImg = (clientX: number, clientY: number): Point | null => {
    if (!svgRef.current) return null;
    return toImageCoords(clientX, clientY, svgRef.current, zoom, pan);
  };

  useEffect(() => {
    if (!focusRequestId) return;
    const svg = svgRef.current;
    if (!svg) return;
    const annotation = annotations.find((a) => a.uuid === focusRequestId);
    if (!annotation || annotation.points.length === 0) {
      clearFocusRequest();
      return;
    }
    const xs = annotation.points.map((p) => p.x);
    const ys = annotation.points.map((p) => p.y);
    const minX = Math.min(...xs);
    const maxX = Math.max(...xs);
    const minY = Math.min(...ys);
    const maxY = Math.max(...ys);
    const bboxW = Math.max(maxX - minX, 1);
    const bboxH = Math.max(maxY - minY, 1);
    const cx = (minX + maxX) / 2;
    const cy = (minY + maxY) / 2;

    const rect = svg.getBoundingClientRect();
    const padding = 1.6;
    const targetZoom = clamp(
      Math.min(rect.width / (bboxW * padding), rect.height / (bboxH * padding)),
      MIN_ZOOM,
      MAX_ZOOM,
    );
    setZoom(targetZoom);
    setPan({
      x: rect.width / 2 - cx * targetZoom,
      y: rect.height / 2 - cy * targetZoom,
    });
    clearFocusRequest();
  }, [focusRequestId, focusNonce, annotations, setZoom, setPan, clearFocusRequest]);

  useEffect(() => {
    const svg = svgRef.current;
    if (!svg) return;
    const onWheel = (e: WheelEvent) => {
      e.preventDefault();
      const factor = e.deltaY < 0 ? 1.1 : 0.9;
      const rect = svg.getBoundingClientRect();
      const cx = e.clientX - rect.left;
      const cy = e.clientY - rect.top;
      const { zoom: curZoom, pan: curPan } = useCanvasStore.getState();
      const newZoom = clamp(curZoom * factor, MIN_ZOOM, MAX_ZOOM);
      const actualFactor = newZoom / curZoom;
      setPan({
        x: cx - (cx - curPan.x) * actualFactor,
        y: cy - (cy - curPan.y) * actualFactor,
      });
      setZoom(newZoom);
    };
    svg.addEventListener('wheel', onWheel, { passive: false });
    return () => svg.removeEventListener('wheel', onWheel);
  }, [imageId, setPan, setZoom]);

  const handleMouseDown = (e: React.MouseEvent) => {
    const img = toImg(e.clientX, e.clientY);
    if (!img) return;

    if (e.button === 1 || e.button === 2 || effectiveMode === 'pan') {
      panStateRef.current = { startX: e.clientX, startY: e.clientY, panX: pan.x, panY: pan.y };
      setIsPanning(true);
      return;
    }

    if (effectiveMode === 'select') {
      selectAnnotation(null);
      return;
    }

    if (!imageId) return;

    if (effectiveMode === 'rect') {
      setDraft({ type: 'rect', start: img, end: img });
    } else if (effectiveMode === 'polygon') {
      if (draft && draft.type === 'polygon') {
        if (draft.points.length >= 3 && distance(img, draft.points[0]) < CLOSE_THRESHOLD / zoom) {
          finalizePolygon(draft.points);
          return;
        }
        setDraft({ ...draft, points: [...draft.points, img] });
      } else {
        setDraft({ type: 'polygon', points: [img] });
      }
    }
  };

  const handleMouseMove = (e: React.MouseEvent) => {
    const img = toImg(e.clientX, e.clientY);
    if (img) setCursorPos(img);

    if (panStateRef.current) {
      const { startX, startY, panX, panY } = panStateRef.current;
      setPan({ x: panX + (e.clientX - startX), y: panY + (e.clientY - startY) });
      return;
    }

    if (draft?.type === 'rect' && img) {
      setDraft({ ...draft, end: img });
    }
  };

  const handleMouseUp = () => {
    if (panStateRef.current) {
      panStateRef.current = null;
      setIsPanning(false);
      return;
    }
    if (draft?.type === 'rect') {
      const pts = rectToPoints(draft.start, draft.end);
      const w = Math.abs(draft.end.x - draft.start.x);
      const h = Math.abs(draft.end.y - draft.start.y);
      if (w > 2 && h > 2 && imageId) {
        createAnnotation.mutate({
          path: { image_id: imageId },
          body: { type: 'rect', points: pts, source: 'manual' },
        });
      }
      setDraft(null);
    }
  };

  const finalizePolygon = (points: Point[]) => {
    if (points.length < 3 || !imageId) {
      setDraft(null);
      return;
    }
    createAnnotation.mutate({
      path: { image_id: imageId },
      body: { type: 'polygon', points, source: 'manual' },
    });
    setDraft(null);
  };

  const imgW = image?.width ?? 0;
  const imgH = image?.height ?? 0;
  const cursor =
    effectiveMode === 'pan'
      ? isPanning
        ? 'grabbing'
        : 'grab'
      : effectiveMode === 'select'
        ? 'default'
        : 'crosshair';

  return (
    <div className="relative flex h-full flex-col">
      <div className="flex items-center gap-1 border-b border-gray-200 bg-white p-2">
        {MODE_BUTTONS.map(({ mode: m, icon: Icon, label, key }) => (
          <button
            key={m}
            type="button"
            onClick={() => setMode(m)}
            title={`${label} (${key})`}
            className={`flex items-center gap-1 rounded px-2 py-1 text-xs ${
              mode === m ? 'bg-blue-600 text-white' : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
            }`}
          >
            <Icon size={14} />
            {label}
          </button>
        ))}
      </div>
      <div className="relative min-h-0 flex-1 overflow-hidden bg-gray-200">
        {!imageId && (
          <div className="flex h-full items-center justify-center text-sm text-gray-500">
            Select an image.
          </div>
        )}
        {imageId && (
          <svg
            ref={svgRef}
            className="h-full w-full"
            style={{ cursor, userSelect: 'none' }}
            onMouseDown={handleMouseDown}
            onMouseMove={handleMouseMove}
            onMouseUp={handleMouseUp}
            onMouseLeave={() => {
              panStateRef.current = null;
              setIsPanning(false);
            }}
            onContextMenu={(e) => e.preventDefault()}
          >
            <g transform={`translate(${pan.x}, ${pan.y}) scale(${zoom})`}>
              {image && (
                <image
                  href={`/api/images/${imageId}/file`}
                  width={imgW || undefined}
                  height={imgH || undefined}
                />
              )}
              {annotations.map((a) => (
                <AnnotationShape
                  key={a.uuid}
                  annotation={a}
                  svgRef={svgRef}
                  imageId={imageId ?? ''}
                />
              ))}
              {annotations.map((a) => (
                <OcrLabel key={`ocr-${a.uuid}`} annotation={a} />
              ))}
              {draft && <DraftShape draft={draft} />}
              {selected && imageId && (
                <EditHandles annotation={selected} svgRef={svgRef} imageId={imageId} />
              )}
            </g>
          </svg>
        )}
      </div>
      <div className="flex items-center gap-3 border-t border-gray-200 bg-white px-3 py-1 text-xs text-gray-600">
        <span>{Math.round(zoom * 100)}%</span>
        <span className="capitalize">{effectiveMode}</span>
        {selected && <span>{selected.label || selected.uuid.slice(0, 8)}</span>}
      </div>
    </div>
  );
}

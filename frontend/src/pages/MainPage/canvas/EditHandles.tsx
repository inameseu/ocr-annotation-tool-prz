import { useState } from 'react';
import type { AnnotationOut, Point } from '../../../types';
import { useCanvasStore } from '../../../store/canvasStore';
import { usePatchAnnotation } from '../../../api/hooks';
import { getBoundingBox, toImageCoords } from './utils/coords';

interface RotateFrame {
  cx: number;
  cy: number;
  halfH: number;
  angle: number;
}

interface Props {
  annotation: AnnotationOut;
  svgRef: React.RefObject<SVGSVGElement | null>;
  imageId: string;
}

interface RotateFrame {
  cx: number;
  cy: number;
  halfH: number;
  angle: number;
}

export function EditHandles({ annotation, svgRef, imageId }: Props) {
  const zoom = useCanvasStore((s) => s.zoom);
  const pan = useCanvasStore((s) => s.pan);
  const editingPoints = useCanvasStore((s) => s.editingPoints);
  const setEditingPoints = useCanvasStore((s) => s.setEditingPoints);
  const patch = usePatchAnnotation(imageId);
  const [rotateFrame, setRotateFrame] = useState<RotateFrame | null>(null);

  const points = editingPoints ?? annotation.points;

  const commit = (latest: Point[]) => {
    patch.mutate(
      { path: { annotation_id: annotation.uuid }, body: { points: latest } },
      { onSettled: () => setEditingPoints(null) },
    );
  };

  const handlePointDown = (i: number) => (e: React.MouseEvent) => {
    e.stopPropagation();
    let latest: Point[] = [...annotation.points];
    setEditingPoints(latest);

    const onMove = (ev: MouseEvent) => {
      if (!svgRef.current) return;
      const p = toImageCoords(ev.clientX, ev.clientY, svgRef.current, zoom, pan);
      latest = latest.map((pt, idx) => (idx === i ? p : pt));
      setEditingPoints(latest);
    };

    const onUp = () => {
      window.removeEventListener('mousemove', onMove);
      window.removeEventListener('mouseup', onUp);
      commit(latest);
    };

    window.addEventListener('mousemove', onMove);
    window.addEventListener('mouseup', onUp);
  };

  const handleRotateDown = (e: React.MouseEvent) => {
    e.stopPropagation();
    if (!svgRef.current) return;
    const initial = [...annotation.points];
    const bbox = getBoundingBox(initial);
    const cx = bbox.x + bbox.w / 2;
    const cy = bbox.y + bbox.h / 2;
    const halfH = bbox.h / 2;
    const start = toImageCoords(e.clientX, e.clientY, svgRef.current, zoom, pan);
    const startAngle = Math.atan2(start.y - cy, start.x - cx);
    let latest: Point[] = initial;
    setEditingPoints(initial);
    setRotateFrame({ cx, cy, halfH, angle: 0 });

    const onMove = (ev: MouseEvent) => {
      if (!svgRef.current) return;
      const cur = toImageCoords(ev.clientX, ev.clientY, svgRef.current, zoom, pan);
      const angle = Math.atan2(cur.y - cy, cur.x - cx) - startAngle;
      const cos = Math.cos(angle);
      const sin = Math.sin(angle);
      latest = initial.map((p) => ({
        x: cx + (p.x - cx) * cos - (p.y - cy) * sin,
        y: cy + (p.x - cx) * sin + (p.y - cy) * cos,
      }));
      setEditingPoints(latest);
      setRotateFrame({ cx, cy, halfH, angle });
    };

    const onUp = () => {
      window.removeEventListener('mousemove', onMove);
      window.removeEventListener('mouseup', onUp);
      setRotateFrame(null);
      commit(latest);
    };

    window.addEventListener('mousemove', onMove);
    window.addEventListener('mouseup', onUp);
  };

  const handleOffset = 28 / zoom;
  let topCx: number;
  let topCy: number;
  let rotateHx: number;
  let rotateHy: number;
  if (rotateFrame) {
    const { cx, cy, halfH, angle } = rotateFrame;
    const sin = Math.sin(angle);
    const cos = Math.cos(angle);
    topCx = cx + sin * halfH;
    topCy = cy - cos * halfH;
    rotateHx = cx + sin * (halfH + handleOffset);
    rotateHy = cy - cos * (halfH + handleOffset);
  } else {
    const bbox = getBoundingBox(points);
    topCx = bbox.x + bbox.w / 2;
    topCy = bbox.y;
    rotateHx = topCx;
    rotateHy = topCy - handleOffset;
  }
  const rotateR = 9 / zoom;
  const iconSize = 14 / zoom;
  const stroke = 1.5 / zoom;

  return (
    <g>
      <line
        x1={topCx}
        y1={topCy}
        x2={rotateHx}
        y2={rotateHy}
        stroke="#3b82f6"
        strokeWidth={stroke}
      />
      <g style={{ cursor: 'grab' }} onMouseDown={handleRotateDown}>
        <circle
          cx={rotateHx}
          cy={rotateHy}
          r={rotateR}
          fill="white"
          stroke="#3b82f6"
          strokeWidth={stroke}
        />
        <svg
          x={rotateHx - iconSize / 2}
          y={rotateHy - iconSize / 2}
          width={iconSize}
          height={iconSize}
          viewBox="0 0 24 24"
          fill="none"
          stroke="#3b82f6"
          strokeWidth={2}
          strokeLinecap="round"
          strokeLinejoin="round"
          style={{ pointerEvents: 'none' }}
        >
          <path d="M21 12a9 9 0 1 1-9-9c2.52 0 4.93 1 6.74 2.74L21 8" />
          <path d="M21 3v5h-5" />
        </svg>
      </g>
      {points.map((p, i) => (
        <circle
          key={`handle-${annotation.uuid}-${i}`}
          cx={p.x}
          cy={p.y}
          r={5 / zoom}
          fill="white"
          stroke="#3b82f6"
          strokeWidth={stroke}
          style={{ cursor: 'grab' }}
          onMouseDown={handlePointDown(i)}
        />
      ))}
    </g>
  );
}

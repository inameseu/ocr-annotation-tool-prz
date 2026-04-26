import type { AnnotationOut, Point } from '../../../types';
import { useCanvasStore } from '../../../store/canvasStore';
import { usePatchAnnotation } from '../../../api/hooks';
import { pointsToPolygonAttr } from './utils/geometry';
import { SHAPE_COLORS } from './utils/constants';
import { toImageCoords } from './utils/coords';

interface Props {
  annotation: AnnotationOut;
  svgRef: React.RefObject<SVGSVGElement | null>;
  imageId: string;
}

export function AnnotationShape({ annotation, svgRef, imageId }: Props) {
  const zoom = useCanvasStore((s) => s.zoom);
  const pan = useCanvasStore((s) => s.pan);
  const selectedId = useCanvasStore((s) => s.selectedId);
  const selectAnnotation = useCanvasStore((s) => s.selectAnnotation);
  const editingPoints = useCanvasStore((s) => s.editingPoints);
  const setEditingPoints = useCanvasStore((s) => s.setEditingPoints);
  const patch = usePatchAnnotation(imageId);

  const selected = selectedId === annotation.uuid;
  const points = selected && editingPoints ? editingPoints : annotation.points;
  const colors = selected ? SHAPE_COLORS.selected : SHAPE_COLORS[annotation.status];

  const handleMouseDown = (e: React.MouseEvent) => {
    if (e.button !== 0) return;
    e.stopPropagation();
    if (!selected) {
      selectAnnotation(annotation.uuid);
      return;
    }
    if (!svgRef.current) return;
    const start = toImageCoords(e.clientX, e.clientY, svgRef.current, zoom, pan);
    const initial = annotation.points;
    let latest: Point[] = initial;
    let moved = false;

    const onMove = (ev: MouseEvent) => {
      if (!svgRef.current) return;
      const cur = toImageCoords(ev.clientX, ev.clientY, svgRef.current, zoom, pan);
      const dx = cur.x - start.x;
      const dy = cur.y - start.y;
      if (!moved && Math.hypot(dx, dy) * zoom < 2) return;
      moved = true;
      latest = initial.map((p) => ({ x: p.x + dx, y: p.y + dy }));
      setEditingPoints(latest);
    };

    const onUp = () => {
      window.removeEventListener('mousemove', onMove);
      window.removeEventListener('mouseup', onUp);
      if (moved) {
        patch.mutate(
          { path: { annotation_id: annotation.uuid }, body: { points: latest } },
          { onSettled: () => setEditingPoints(null) },
        );
      }
    };

    window.addEventListener('mousemove', onMove);
    window.addEventListener('mouseup', onUp);
  };

  return (
    <polygon
      points={pointsToPolygonAttr(points)}
      fill={colors.fill}
      stroke={colors.stroke}
      strokeWidth={(selected ? 2 : 1) / zoom}
      onMouseDown={handleMouseDown}
      style={{ cursor: selected ? 'move' : 'pointer' }}
    />
  );
}

import type { Draft, Point } from '../../../types';
import { useCanvasStore } from '../../../store/canvasStore';
import { CLOSE_THRESHOLD, SHAPE_COLORS } from './utils/constants';
import { pointsToPolygonAttr } from './utils/geometry';

interface Props {
  draft: Draft;
}

export function DraftShape({ draft }: Props) {
  const zoom = useCanvasStore((s) => s.zoom);
  const cursorPos = useCanvasStore((s) => s.cursorPos);
  const sw = 1 / zoom;

  if (draft.type === 'rect') {
    const x = Math.min(draft.start.x, draft.end.x);
    const y = Math.min(draft.start.y, draft.end.y);
    const w = Math.abs(draft.end.x - draft.start.x);
    const h = Math.abs(draft.end.y - draft.start.y);
    return (
      <rect
        x={x}
        y={y}
        width={w}
        height={h}
        fill={SHAPE_COLORS.draft.fill}
        stroke={SHAPE_COLORS.draft.stroke}
        strokeWidth={sw}
      />
    );
  }

  const pts: Point[] = [...draft.points, cursorPos];
  const first = draft.points[0];
  return (
    <g>
      <polyline
        points={pointsToPolygonAttr(pts)}
        fill={SHAPE_COLORS.draft.fill}
        stroke={SHAPE_COLORS.draft.stroke}
        strokeWidth={sw}
      />
      {draft.points.map((p, i) => (
        <circle
          key={`draft-${i}-${p.x}-${p.y}`}
          cx={p.x}
          cy={p.y}
          r={3 / zoom}
          fill={SHAPE_COLORS.draft.stroke}
        />
      ))}
      {first && (
        <circle
          cx={first.x}
          cy={first.y}
          r={CLOSE_THRESHOLD / zoom}
          fill="rgba(59,130,246,0.3)"
        />
      )}
    </g>
  );
}

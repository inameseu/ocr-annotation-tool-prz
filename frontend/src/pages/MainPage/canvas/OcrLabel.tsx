import type { AnnotationOut } from '../../../types';
import { useCanvasStore } from '../../../store/canvasStore';
import { getBoundingBox } from './utils/coords';

interface Props {
  annotation: AnnotationOut;
}

export function OcrLabel({ annotation }: Props) {
  const zoom = useCanvasStore((s) => s.zoom);
  const text = annotation.label || annotation.ocr_text;
  if (!text) return null;

  const bbox = getBoundingBox(annotation.points);
  const h = 14 / zoom;

  return (
    <g style={{ pointerEvents: 'none' }}>
      <rect
        x={bbox.x}
        y={bbox.y - h}
        width={Math.max(bbox.w, 20 / zoom)}
        height={h}
        fill="#3b82f6"
        rx={2 / zoom}
      />
      <text
        x={bbox.x + 2 / zoom}
        y={bbox.y - 3 / zoom}
        fontSize={10 / zoom}
        fill="white"
        style={{ userSelect: 'none' }}
      >
        {text}
      </text>
    </g>
  );
}

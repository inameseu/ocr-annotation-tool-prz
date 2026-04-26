import { Check, Trash2 } from 'lucide-react';
import { useState } from 'react';
import {
  useAcceptAnnotation,
  useDeleteAnnotation,
  usePatchAnnotation,
} from '../../../api/hooks';
import { useCanvasStore } from '../../../store/canvasStore';
import type { AnnotationOut } from '../../../types';

interface Props {
  annotation: AnnotationOut;
  imageId: string;
}

export function AnnotationItem({ annotation, imageId }: Props) {
  const selectedId = useCanvasStore((s) => s.selectedId);
  const focusAnnotation = useCanvasStore((s) => s.focusAnnotation);
  const patch = usePatchAnnotation(imageId);
  const accept = useAcceptAnnotation(imageId);
  const del = useDeleteAnnotation(imageId);

  const [label, setLabel] = useState(annotation.label ?? annotation.ocr_text ?? '');
  const selected = selectedId === annotation.uuid;
  const isAccepted = annotation.status === 'accepted';

  const commitLabel = () => {
    const next = label.trim() || null;
    if (next === (annotation.label ?? null)) return;
    patch.mutate({
      path: { annotation_id: annotation.uuid },
      body: { label: next },
    });
  };

  return (
    <div
      role="button"
      tabIndex={0}
      onClick={() => focusAnnotation(annotation.uuid)}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          focusAnnotation(annotation.uuid);
        }
      }}
      className={`cursor-pointer border-b border-gray-100 p-2 text-sm hover:bg-gray-50 ${
        selected ? 'bg-blue-50' : ''
      }`}
    >
      {isAccepted ? (
        <p
          className="truncate px-2 py-1 text-xs text-gray-800"
          title={label || undefined}
        >
          {label || <span className="text-gray-400">(no label)</span>}
        </p>
      ) : (
        <input
          value={label}
          onChange={(e) => setLabel(e.target.value)}
          onBlur={commitLabel}
          onClick={(e) => e.stopPropagation()}
          placeholder="label"
          className="w-full rounded border border-gray-200 px-2 py-1 text-xs focus:border-blue-500 focus:outline-none"
        />
      )}
      <div className="mt-1 flex items-center justify-between gap-1">
        <div className="flex items-center gap-1 text-[10px] text-gray-500">
          <span className="rounded bg-gray-100 px-1">{annotation.source}</span>
          <span className="rounded bg-gray-100 px-1">{annotation.status}</span>
          {annotation.confidence != null && (
            <span className="rounded bg-gray-100 px-1">
              {(annotation.confidence * 100).toFixed(0)}%
            </span>
          )}
        </div>
        <div className="flex items-center gap-1">
          {annotation.status === 'pending' && (
            <button
              type="button"
              title="Accept"
              onClick={(e) => {
                e.stopPropagation();
                accept.mutate({ path: { annotation_id: annotation.uuid } });
              }}
              className="rounded p-1 text-green-600 hover:bg-green-50"
            >
              <Check size={14} />
            </button>
          )}
          <button
            type="button"
            title="Delete"
            onClick={(e) => {
              e.stopPropagation();
              del.mutate({ path: { annotation_id: annotation.uuid } });
            }}
            className="rounded p-1 text-gray-500 hover:bg-gray-100"
          >
            <Trash2 size={14} />
          </button>
        </div>
      </div>
    </div>
  );
}

import { Loader2, ScanText } from 'lucide-react';
import { useTriggerOcr } from '../../../api/hooks';
import { confirmDialog } from '../../../components/ConfirmModal';
import { useOcrStore } from '../../../store/ocrStore';
import { usePresenceStore } from '../../../store/presenceStore';
import type { ImageOut, ImageStatus } from '../../../types';

interface Props {
  image: ImageOut;
  selected: boolean;
  currentUserId: string | null;
  onSelect: () => void;
}

function initials(user: { name: string | null; email: string }): string {
  const source = (user.name || user.email).trim();
  if (!source) return '?';
  const parts = source.split(/\s+/);
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
  return source.slice(0, 2).toUpperCase();
}

const STATUS_STYLES: Record<ImageStatus, string> = {
  pending: 'bg-gray-100 text-gray-600',
  labeled: 'bg-green-100 text-green-700',
};

export function ImageItem({ image, selected, currentUserId, onSelect }: Props) {
  const ocr = useTriggerOcr();
  const startOcr = useOcrStore((s) => s.start);
  const finishOcr = useOcrStore((s) => s.finish);
  const ocrTracked = useOcrStore((s) => s.running.has(image.uuid));
  const ocrRunning = ocrTracked || ocr.isPending;
  const occupants = usePresenceStore((s) => s.byImage[image.uuid]);
  const others = (occupants ?? []).filter((u) => u.user_uuid !== currentUserId);

  const annotationCount = image.annotation_count ?? 0;
  const acceptedCount = image.accepted_count ?? 0;
  const ocrCount = image.ocr_annotation_count ?? 0;
  const status: ImageStatus = image.status ?? 'pending';
  const hasBeenOcred = ocrCount > 0;
  const isLabeled = status === 'labeled';
  const hasAccepted = acceptedCount > 0;

  const runOcr = () => {
    startOcr(image.uuid);
    ocr.mutate(
      { path: { image_id: image.uuid } },
      { onError: () => finishOcr(image.uuid) },
    );
  };

  const handleRunOcr = (e: React.MouseEvent) => {
    e.stopPropagation();
    if (!hasAccepted) {
      runOcr();
      return;
    }
    void confirmDialog({
      title: 'Replace annotations?',
      body:
        "Running OCR will delete all existing annotations for this image, including ones you've already accepted.",
      confirmLabel: 'Replace',
      tone: 'danger',
    }).then((ok) => {
      if (ok) runOcr();
    });
  };

  return (
    <div
      role="button"
      tabIndex={0}
      onClick={onSelect}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          onSelect();
        }
      }}
      className={`flex w-full cursor-pointer items-center gap-2 border-b border-gray-100 p-2 text-left text-sm hover:bg-gray-50 ${
        selected ? 'bg-blue-50' : ''
      }`}
    >
      <div className="h-12 w-12 shrink-0 overflow-hidden rounded border border-gray-200 bg-gray-100">
        {image.thumb_ready ? (
          <img
            src={`/api/images/${image.uuid}/thumb`}
            alt=""
            className="h-full w-full object-cover"
          />
        ) : (
          <div className="flex h-full w-full items-center justify-center text-[10px] text-gray-400">
            …
          </div>
        )}
      </div>
      <div className="flex min-w-0 flex-1 flex-col gap-1">
        <span className="truncate font-mono text-xs text-gray-700">
          {image.uuid.slice(0, 8)}
        </span>
        <div className="flex flex-wrap items-center gap-1">
          <span
            className={`rounded px-1.5 py-0.5 text-[10px] ${STATUS_STYLES[status]}`}
            title={
              isLabeled
                ? 'All annotations accepted'
                : `${acceptedCount}/${annotationCount} accepted`
            }
          >
            {status}
          </span>
          {hasBeenOcred && !isLabeled && (
            <span
              className="rounded bg-blue-100 px-1.5 py-0.5 text-[10px] text-blue-700"
              title={`${ocrCount} OCR annotation(s)`}
            >
              OCR'd
            </span>
          )}
          {others.map((u) => (
            <span
              key={u.user_uuid}
              className="inline-flex h-4 min-w-4 items-center justify-center rounded-full bg-amber-200 px-1 text-[9px] font-semibold text-amber-900"
              title={`${u.name || u.email} is editing`}
            >
              {initials(u)}
            </span>
          ))}
        </div>
      </div>
      {!isLabeled && (
        <button
          type="button"
          disabled={ocrRunning}
          onClick={handleRunOcr}
          title="Run OCR"
          className="shrink-0 rounded border border-gray-300 p-1 text-gray-600 hover:bg-gray-100 disabled:opacity-50"
        >
          {ocrRunning ? <Loader2 size={14} className="animate-spin" /> : <ScanText size={14} />}
        </button>
      )}
    </div>
  );
}

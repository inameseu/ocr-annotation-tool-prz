import { Loader2, ScanText } from 'lucide-react';
import { useQuery } from '@tanstack/react-query';
import { imagesQueryOptions, useTriggerOcr } from '../../../api/hooks';
import { useOcrStore } from '../../../store/ocrStore';

export function BulkOcrButton() {
  const imagesQuery = useQuery(imagesQueryOptions());
  const images = imagesQuery.data?.items ?? [];
  const triggerOcr = useTriggerOcr();
  const startOcr = useOcrStore((s) => s.start);
  const finishOcr = useOcrStore((s) => s.finish);
  const runningCount = useOcrStore((s) => s.running.size);

  const busy = runningCount > 0;
  const eligible = images.filter((img) => (img.accepted_count ?? 0) === 0);

  const handleClick = () => {
    for (const image of eligible) {
      startOcr(image.uuid);
      triggerOcr.mutate(
        { path: { image_id: image.uuid } },
        { onError: () => finishOcr(image.uuid) },
      );
    }
  };

  return (
    <button
      type="button"
      disabled={busy || eligible.length === 0}
      onClick={handleClick}
      title="Run OCR on every image that has no accepted annotations"
      className="flex items-center justify-center gap-2 rounded border border-gray-300 bg-white px-3 py-1.5 text-xs text-gray-700 hover:bg-gray-50 disabled:opacity-50"
    >
      {busy ? <Loader2 size={12} className="animate-spin" /> : <ScanText size={12} />}
      {runningCount > 0
        ? `Running OCR (${runningCount})`
        : `Run OCR on all${eligible.length > 0 ? ` (${eligible.length})` : ''}`}
    </button>
  );
}

import { useState } from 'react';
import * as Dialog from '@radix-ui/react-dialog';
import NiceModal, { useModal } from '@ebay/nice-modal-react';
import { useCreateExport } from '../api/hooks';
import type {
  AnnotationSource,
  AnnotationStatus,
  ExportFormat,
  ExportRequest,
} from '../api/generated/types.gen';
import { useToastsStore } from '../store/toastsStore';

interface FormatOption {
  value: ExportFormat;
  label: string;
  hint: string;
}

const FORMATS: FormatOption[] = [
  { value: 'coco', label: 'COCO JSON', hint: 'Detection + segmentation' },
  { value: 'paddle_rec', label: 'PaddleOCR recognition', hint: 'rec_gt.txt + crop_img/' },
  { value: 'yolo', label: 'YOLO txt', hint: 'Bbox only — polygons reduced' },
];

const STATUSES: { value: AnnotationStatus; label: string }[] = [
  { value: 'accepted', label: 'Accepted' },
  { value: 'pending', label: 'Pending' },
];

const SOURCES: { value: AnnotationSource; label: string }[] = [
  { value: 'manual', label: 'Manual' },
  { value: 'ocr', label: 'OCR' },
];

export interface ExportDialogProps {
  selectedImageId?: string | null;
}

function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

function toggle<T>(arr: T[], v: T): T[] {
  return arr.includes(v) ? arr.filter((x) => x !== v) : [...arr, v];
}

export const ExportDialog = NiceModal.create((props: ExportDialogProps) => {
  const modal = useModal();
  const exportMutation = useCreateExport();
  const pushToast = useToastsStore((s) => s.push);

  const hasSelection = !!props.selectedImageId;
  const [scope, setScope] = useState<'all' | 'selected'>(hasSelection ? 'selected' : 'all');
  const [formats, setFormats] = useState<ExportFormat[]>(['coco']);
  const [statuses, setStatuses] = useState<AnnotationStatus[]>(['accepted']);
  const [sources, setSources] = useState<AnnotationSource[]>(['manual', 'ocr']);
  const [includeImages, setIncludeImages] = useState(true);

  const close = () => {
    modal.resolve(false);
    void modal.hide();
  };

  const submit = () => {
    if (formats.length === 0) {
      pushToast('error', 'Select at least one format');
      return;
    }
    const body: ExportRequest = {
      formats,
      include_images: includeImages,
      image_ids:
        scope === 'selected' && props.selectedImageId
          ? [props.selectedImageId]
          : null,
      status_filter: statuses.length ? statuses : null,
      source_filter: sources.length ? sources : null,
    };
    exportMutation.mutate(body, {
      onSuccess: (blob) => {
        const stamp = new Date().toISOString().replace(/[:.]/g, '-');
        downloadBlob(blob, `export-${stamp}.zip`);
        pushToast('info', 'Export downloaded');
        modal.resolve(true);
        void modal.hide();
      },
    });
  };

  const busy = exportMutation.isPending;

  return (
    <Dialog.Root
      open={modal.visible}
      onOpenChange={(open) => {
        if (!open && !busy) close();
      }}
    >
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-black/40" />
        <Dialog.Content
          className="fixed left-1/2 top-1/2 z-50 w-[28rem] -translate-x-1/2 -translate-y-1/2 rounded bg-white p-5 shadow-lg focus:outline-none"
          onPointerDownOutside={(e) => {
            if (busy) e.preventDefault();
          }}
        >
          <Dialog.Title className="text-sm font-semibold text-gray-800">
            Export annotations
          </Dialog.Title>
          <Dialog.Description className="mt-1 text-xs text-gray-500">
            Bundle annotations and (optionally) images into a ZIP.
          </Dialog.Description>

          <div className="mt-4 space-y-4 text-xs text-gray-700">
            <section>
              <div className="mb-1 font-medium text-gray-800">Formats</div>
              <div className="space-y-1">
                {FORMATS.map((f) => (
                  <label key={f.value} className="flex cursor-pointer items-start gap-2">
                    <input
                      type="checkbox"
                      checked={formats.includes(f.value)}
                      onChange={() => setFormats(toggle(formats, f.value))}
                      className="mt-0.5"
                    />
                    <span>
                      <span className="font-medium">{f.label}</span>
                      <span className="ml-1 text-gray-500">— {f.hint}</span>
                    </span>
                  </label>
                ))}
              </div>
            </section>

            <section>
              <div className="mb-1 font-medium text-gray-800">Scope</div>
              <div className="flex gap-3">
                <label className="flex items-center gap-1">
                  <input
                    type="radio"
                    checked={scope === 'all'}
                    onChange={() => setScope('all')}
                  />
                  All images
                </label>
                <label className="flex items-center gap-1">
                  <input
                    type="radio"
                    checked={scope === 'selected'}
                    onChange={() => setScope('selected')}
                    disabled={!hasSelection}
                  />
                  Selected image only
                </label>
              </div>
            </section>

            <section className="grid grid-cols-2 gap-4">
              <div>
                <div className="mb-1 font-medium text-gray-800">Status</div>
                {STATUSES.map((s) => (
                  <label key={s.value} className="flex cursor-pointer items-center gap-2">
                    <input
                      type="checkbox"
                      checked={statuses.includes(s.value)}
                      onChange={() => setStatuses(toggle(statuses, s.value))}
                    />
                    {s.label}
                  </label>
                ))}
              </div>
              <div>
                <div className="mb-1 font-medium text-gray-800">Source</div>
                {SOURCES.map((s) => (
                  <label key={s.value} className="flex cursor-pointer items-center gap-2">
                    <input
                      type="checkbox"
                      checked={sources.includes(s.value)}
                      onChange={() => setSources(toggle(sources, s.value))}
                    />
                    {s.label}
                  </label>
                ))}
              </div>
            </section>

            <label className="flex cursor-pointer items-center gap-2">
              <input
                type="checkbox"
                checked={includeImages}
                onChange={(e) => setIncludeImages(e.target.checked)}
              />
              Include image files in ZIP
            </label>
          </div>

          <div className="mt-5 flex justify-end gap-2">
            <button
              type="button"
              onClick={close}
              disabled={busy}
              className="rounded border border-gray-300 px-3 py-1 text-xs text-gray-700 hover:bg-gray-100 disabled:opacity-50"
            >
              Cancel
            </button>
            <button
              type="button"
              onClick={submit}
              disabled={busy || formats.length === 0}
              className="rounded bg-blue-600 px-3 py-1 text-xs text-white hover:bg-blue-700 disabled:opacity-50"
            >
              {busy ? 'Exporting…' : 'Export'}
            </button>
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
});

export function exportDialog(props: ExportDialogProps): Promise<boolean> {
  return NiceModal.show(ExportDialog, props).then((r) => r === true);
}

import { useRef } from 'react';
import { FileArchive, Loader2, Upload } from 'lucide-react';
import { useBulkUploadImages, useUploadImage } from '../../../api/hooks';
import { BulkOcrButton } from './BulkOcrButton';

export function ImageUploadButton() {
  const singleInputRef = useRef<HTMLInputElement>(null);
  const zipInputRef = useRef<HTMLInputElement>(null);
  const uploadImage = useUploadImage();
  const bulkUpload = useBulkUploadImages();

  const busy = uploadImage.isPending || bulkUpload.isPending;

  const handleSingle = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (!files) return;
    Array.from(files).forEach((file) => {
      uploadImage.mutate({ body: { file } });
    });
    e.target.value = '';
  };

  const handleZip = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    bulkUpload.mutate({ body: { file } });
    e.target.value = '';
  };

  return (
    <div className="flex flex-col gap-2 border-b border-gray-200 p-3">
      <input
        ref={singleInputRef}
        type="file"
        accept="image/*"
        multiple
        hidden
        onChange={handleSingle}
      />
      <input
        ref={zipInputRef}
        type="file"
        accept=".zip,application/zip"
        hidden
        onChange={handleZip}
      />
      <button
        type="button"
        disabled={busy}
        onClick={() => singleInputRef.current?.click()}
        className="flex items-center justify-center gap-2 rounded bg-blue-600 px-3 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
      >
        {uploadImage.isPending ? (
          <Loader2 size={14} className="animate-spin" />
        ) : (
          <Upload size={14} />
        )}
        Upload images
      </button>
      <button
        type="button"
        disabled={busy}
        onClick={() => zipInputRef.current?.click()}
        className="flex items-center justify-center gap-2 rounded border border-gray-300 bg-white px-3 py-1.5 text-xs text-gray-700 hover:bg-gray-50 disabled:opacity-50"
      >
        {bulkUpload.isPending ? (
          <Loader2 size={12} className="animate-spin" />
        ) : (
          <FileArchive size={12} />
        )}
        Upload ZIP
      </button>
      <BulkOcrButton />
      {(uploadImage.isError || bulkUpload.isError) && (
        <p className="text-xs text-red-600">Upload failed.</p>
      )}
    </div>
  );
}

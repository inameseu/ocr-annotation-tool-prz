import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { imagesQueryOptions } from '../../../api/hooks';
import { confirmDialog } from '../../../components/ConfirmModal';
import { useCurrentUser } from '../../../hooks/useAuth';
import { usePresenceStore } from '../../../store/presenceStore';
import type { ImageStatus } from '../../../types';
import { ImageItem } from './ImageItem';
import { ImageUploadButton } from './ImageUploadButton';

interface Props {
  selectedId: string | null;
  onSelect: (id: string) => void;
}

type Filter = ImageStatus | 'all';

const FILTERS: Filter[] = ['all', 'pending', 'labeled'];

export function ImagePanel({ selectedId, onSelect }: Props) {
  const [filter, setFilter] = useState<Filter>('all');
  const { data, isLoading, isError } = useQuery(
    imagesQueryOptions(filter === 'all' ? undefined : { query: { status: filter } }),
  );
  const { data: currentUser } = useCurrentUser();
  const currentUserId = currentUser?.uuid ?? null;
  const byImage = usePresenceStore((s) => s.byImage);

  const handleSelect = (id: string) => {
    if (id === selectedId) {
      onSelect(id);
      return;
    }
    const others = (byImage[id] ?? []).filter((u) => u.user_uuid !== currentUserId);
    if (others.length === 0) {
      onSelect(id);
      return;
    }
    const names = others.map((u) => u.name || u.email).join(', ');
    const verb = others.length > 1 ? 'are' : 'is';
    void confirmDialog({
      title: 'Already being edited',
      body: `${names} ${verb} editing this image. Open it anyway?`,
      confirmLabel: 'Open anyway',
    }).then((ok) => {
      if (ok) onSelect(id);
    });
  };

  return (
    <div className="flex h-full flex-col">
      <ImageUploadButton />
      <div className="flex gap-1 border-b border-gray-200 p-2">
        {FILTERS.map((f) => (
          <button
            key={f}
            type="button"
            onClick={() => setFilter(f)}
            className={`rounded px-2 py-0.5 text-xs capitalize ${
              filter === f
                ? 'bg-blue-600 text-white'
                : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
            }`}
          >
            {f}
          </button>
        ))}
      </div>
      <div className="flex-1 overflow-y-auto">
        {isLoading && (
          <p className="p-3 text-xs text-gray-500">Loading…</p>
        )}
        {isError && (
          <p className="p-3 text-xs text-red-600">Failed to load images.</p>
        )}
        {data?.items.length === 0 && !isLoading && (
          <p className="p-3 text-xs text-gray-500">No images.</p>
        )}
        {data?.items.map((image) => (
          <ImageItem
            key={image.uuid}
            image={image}
            selected={selectedId === image.uuid}
            currentUserId={currentUserId}
            onSelect={() => handleSelect(image.uuid)}
          />
        ))}
      </div>
    </div>
  );
}

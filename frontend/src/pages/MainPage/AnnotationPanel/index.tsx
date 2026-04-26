import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { annotationsQueryOptions } from '../../../api/hooks';
import type { AnnotationStatus } from '../../../types';
import { AnnotationItem } from './AnnotationItem';

interface Props {
  imageId: string | null;
}

type Filter = AnnotationStatus | 'all';

const FILTERS: Filter[] = ['all', 'pending', 'accepted'];

export function AnnotationPanel({ imageId }: Props) {
  const [filter, setFilter] = useState<Filter>('all');
  const query = useQuery({
    ...annotationsQueryOptions(imageId ?? ''),
    enabled: !!imageId,
  });

  if (!imageId) {
    return (
      <div className="p-3 text-xs text-gray-500">
        Select an image to see annotations.
      </div>
    );
  }

  const items = (query.data ?? []).filter((a) =>
    filter === 'all' ? true : a.status === filter,
  );

  return (
    <div className="flex h-full flex-col">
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
        {query.isLoading && (
          <p className="p-3 text-xs text-gray-500">Loading…</p>
        )}
        {items.length === 0 && !query.isLoading && (
          <p className="p-3 text-xs text-gray-500">No annotations.</p>
        )}
        {items.map((a) => (
          <AnnotationItem key={a.uuid} annotation={a} imageId={imageId} />
        ))}
      </div>
    </div>
  );
}

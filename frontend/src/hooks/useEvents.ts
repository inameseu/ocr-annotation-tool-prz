import { useEffect } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { annotationsQueryKey, imagesQueryKey } from '../api/hooks';
import { useOcrStore } from '../store/ocrStore';
import { type PresenceUser, usePresenceStore } from '../store/presenceStore';
import { useToastsStore } from '../store/toastsStore';

interface ImageEventPayload {
  image_id: string;
  error?: string;
}

interface PresenceChangedPayload {
  image_id: string;
  users: PresenceUser[];
}

interface PresenceMapResponse {
  by_image: Record<string, PresenceUser[]>;
}

async function refetchPresence() {
  try {
    const res = await fetch('/api/presence', { credentials: 'include' });
    if (!res.ok) return;
    const data = (await res.json()) as PresenceMapResponse;
    usePresenceStore.getState().setAll(data.by_image ?? {});
  } catch {
    /* ignore */
  }
}

export function useEvents() {
  const qc = useQueryClient();

  useEffect(() => {
    const source = new EventSource('/api/events');
    const ocrStore = useOcrStore.getState;

    const parseImageId = (e: MessageEvent<string>): string | null => {
      try {
        const payload = JSON.parse(e.data) as ImageEventPayload;
        return payload.image_id ?? null;
      } catch {
        return null;
      }
    };

    const invalidateForImage = (e: MessageEvent<string>) => {
      const imageId = parseImageId(e);
      if (imageId) {
        void qc.invalidateQueries({ queryKey: annotationsQueryKey(imageId) });
      }
      void qc.invalidateQueries({ queryKey: imagesQueryKey() });
    };

    const onOcrStarted = (e: MessageEvent<string>) => {
      const imageId = parseImageId(e);
      if (imageId) ocrStore().start(imageId);
      invalidateForImage(e);
    };

    const onOcrFinished = (e: MessageEvent<string>) => {
      const imageId = parseImageId(e);
      if (imageId) ocrStore().finish(imageId);
      invalidateForImage(e);
    };

    const onOcrFailed = (e: MessageEvent<string>) => {
      let payload: ImageEventPayload | null = null;
      try {
        payload = JSON.parse(e.data) as ImageEventPayload;
      } catch {
        payload = null;
      }
      if (payload?.image_id) ocrStore().finish(payload.image_id);
      const shortId = payload?.image_id ? payload.image_id.slice(0, 8) : '';
      const reason = payload?.error ?? 'OCR job failed';
      useToastsStore.getState().push(
        'error',
        shortId ? `OCR failed (${shortId}): ${reason}` : `OCR failed: ${reason}`,
      );
      invalidateForImage(e);
    };

    const onPresenceChanged = (e: MessageEvent<string>) => {
      try {
        const payload = JSON.parse(e.data) as PresenceChangedPayload;
        if (payload?.image_id) {
          usePresenceStore.getState().apply(payload.image_id, payload.users ?? []);
        }
      } catch {
        /* ignore malformed event */
      }
    };

    const onOpen = () => {
      void refetchPresence();
    };

    source.addEventListener('open', onOpen);
    source.addEventListener('ocr_started', onOcrStarted);
    source.addEventListener('ocr_done', onOcrFinished);
    source.addEventListener('ocr_failed', onOcrFailed);
    source.addEventListener('ocr_finished', onOcrFinished);
    source.addEventListener('image_status_changed', invalidateForImage);
    source.addEventListener('image_thumb_ready', invalidateForImage);
    source.addEventListener('presence_changed', onPresenceChanged);

    return () => source.close();
  }, [qc]);
}

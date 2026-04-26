import { useEffect } from 'react';

const HEARTBEAT_MS = 10_000;

async function sendHeartbeat(imageId: string) {
  try {
    await fetch('/api/presence/heartbeat', {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ image_uuid: imageId }),
    });
  } catch {
    /* next tick will retry */
  }
}

async function clearPresence() {
  try {
    await fetch('/api/presence', { method: 'DELETE', credentials: 'include' });
  } catch {
    /* ignore */
  }
}

export function usePresenceHeartbeat(imageId: string | null) {
  useEffect(() => {
    if (!imageId) {
      void clearPresence();
      return;
    }
    void sendHeartbeat(imageId);
    const interval = window.setInterval(() => {
      void sendHeartbeat(imageId);
    }, HEARTBEAT_MS);

    const onUnload = () => {
      // keepalive lets the request survive tab close
      void fetch('/api/presence', { method: 'DELETE', credentials: 'include', keepalive: true });
    };
    window.addEventListener('beforeunload', onUnload);

    return () => {
      window.clearInterval(interval);
      window.removeEventListener('beforeunload', onUnload);
      void clearPresence();
    };
  }, [imageId]);
}

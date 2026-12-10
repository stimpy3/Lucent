'use client';

import { useEffect } from 'react';
import { LIVE_API, parseMessage } from '@/lib/sources/live';
import { useApp } from '@/store/app-store';
import { useDesk } from '@/store/desk-store';

const RETRY_MS = 5000;

/** Keeps the backend's event stream open, retrying while it is not there. */
export function LiveConnection() {
  useEffect(() => {
    const { connect, receive, disconnect } = useDesk.getState();
    let source: EventSource;
    let retry: ReturnType<typeof setTimeout>;

    const open = () => {
      source = new EventSource(`${LIVE_API}/events`);
      source.onopen = () => {
        connect();
        void useApp.getState().loadPromises();
      };
      source.onmessage = (event) =>
        receive(parseMessage(event.data) ?? { type: 'error', message: 'unreadable message' });
      source.onerror = () => {
        source.close();
        disconnect();
        retry = setTimeout(open, RETRY_MS);
      };
    };
    open();

    return () => {
      clearTimeout(retry);
      source.close();
    };
  }, []);

  return null;
}

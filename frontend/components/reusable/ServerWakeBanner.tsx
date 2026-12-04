'use client';

/**
 * This component tells visitors when the backend is waking up.
 * The free backend host sleeps when idle; the first request can take a minute or two,
 * so without this the app would look broken.
 */
import { useEffect, useState } from 'react';
import { API_BASE_URL } from '@/lib/api';

const SHOW_AFTER_MS = 2500;
const POLL_EVERY_MS = 5000;
const SLOW_AFTER_S = 180;

async function isHealthy(): Promise<boolean> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 10000);
  try {
    const res = await fetch(`${API_BASE_URL.replace(/\/+$/, '')}/health`, { signal: controller.signal, cache: 'no-store' });
    return res.ok;
  } catch {
    return false;
  } finally {
    clearTimeout(timer);
  }
}

export default function ServerWakeBanner() {
  const [waking, setWaking] = useState(false);
  const [seconds, setSeconds] = useState(0);

  useEffect(() => {
    let done = false;
    const started = Date.now();
    const showTimer = setTimeout(() => {
      if (!done) setWaking(true);
    }, SHOW_AFTER_MS);
    const tick = setInterval(() => setSeconds(Math.round((Date.now() - started) / 1000)), 1000);

    const poll = async () => {
      while (!done) {
        if (await isHealthy()) {
          done = true;
          setWaking(false);
          break;
        }
        await new Promise((resolve) => setTimeout(resolve, POLL_EVERY_MS));
      }
      clearInterval(tick);
    };
    poll();

    return () => {
      done = true;
      clearTimeout(showTimer);
      clearInterval(tick);
    };
  }, []);

  if (!waking) return null;

  return (
    <div role="status" className="fixed inset-x-0 top-0 z-50 bg-amber-100 border-b border-amber-300 px-4 py-2 text-center text-sm text-amber-900">
      {seconds < SLOW_AFTER_S ? (
        <>
          Waking up the demo server ({seconds}s)… It sleeps when nobody is using it and usually starts in 1–2 minutes.
        </>
      ) : (
        <>The server is taking longer than usual to start. Please try refreshing in a minute.</>
      )}
    </div>
  );
}

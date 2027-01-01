import { useEffect } from 'react';
import { useLocation } from 'react-router-dom';

// Visible stretches shorter than this are noise (e.g. flicking past a tab).
const MIN_SECONDS = 0.5;

// Only sent with the first view: it describes the visit, not each route.
let referrer: string | undefined = document.referrer || undefined;

/** Random id per browser tab, so events from one visit can be grouped. */
function sessionId(): string {
  const id = sessionStorage.getItem('telemetry-session') ?? crypto.randomUUID();
  sessionStorage.setItem('telemetry-session', id);
  return id;
}

function send(event: {
  event: 'view' | 'time';
  page: string;
  seconds?: number;
  referrer?: string;
}): void {
  // Skip automated browsers; only real visitors are interesting.
  if (navigator.webdriver) return;
  try {
    const body = JSON.stringify({ ...event, session: sessionId() });
    // sendBeacon is delivered even while the page is closing.
    navigator.sendBeacon(
      '/api/telemetry',
      new Blob([body], { type: 'application/json' })
    );
  } catch {
    // Telemetry must never break the site.
  }
}

/**
 * Reports a `view` for every route opened, and a `time` event with how long
 * that route was visible. Time in a background tab is not counted.
 */
export function Telemetry(): null {
  const { pathname: page } = useLocation();

  useEffect(() => {
    send({ event: 'view', page, referrer });
    referrer = undefined;

    let visibleSince = document.hidden ? null : performance.now();

    // Report the visible time accumulated since the last flush.
    const flush = () => {
      if (visibleSince === null) return;
      const seconds = (performance.now() - visibleSince) / 1000;
      visibleSince = null;
      if (seconds >= MIN_SECONDS) send({ event: 'time', page, seconds });
    };

    // Also fires when the tab is closed or navigates away.
    const onVisibilityChange = () => {
      if (document.hidden) flush();
      else visibleSince = performance.now();
    };

    document.addEventListener('visibilitychange', onVisibilityChange);
    return () => {
      document.removeEventListener('visibilitychange', onVisibilityChange);
      flush();
    };
  }, [page]);

  return null;
}

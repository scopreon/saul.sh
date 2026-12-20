import { useEffect } from 'react';
import { useLocation } from 'react-router-dom';

const ENDPOINT = '/api/telemetry';
// Visible stretches shorter than this are noise (e.g. flicking past a tab).
const MIN_SECONDS = 0.5;

// The referrer is only meaningful for the first page of a visit.
let referrerSent = false;

/** Random id per browser tab, so events from one visit can be grouped. */
function sessionId(): string {
  let id = sessionStorage.getItem('telemetry-session');
  if (!id) {
    id = crypto.randomUUID();
    sessionStorage.setItem('telemetry-session', id);
  }
  return id;
}

function send(event: Record<string, string | number | undefined>): void {
  try {
    const body = JSON.stringify({ ...event, session: sessionId() });
    // sendBeacon is delivered even while the page is closing.
    if (!navigator.sendBeacon(ENDPOINT, body)) {
      void fetch(ENDPOINT, { method: 'POST', body, keepalive: true }).catch(
        () => {}
      );
    }
  } catch {
    // Telemetry must never break the site.
  }
}

/**
 * Reports a `view` for every route opened, and a `time` event with how long
 * that route was visible. Time in a background tab is not counted.
 */
export function Telemetry(): null {
  const { pathname } = useLocation();

  useEffect(() => {
    const page = pathname;
    let visibleSince: number | null =
      document.visibilityState === 'visible' ? performance.now() : null;

    send({
      event: 'view',
      page,
      referrer:
        !referrerSent && document.referrer ? document.referrer : undefined,
    });
    referrerSent = true;

    // Report the visible time accumulated since the last flush.
    const flush = () => {
      if (visibleSince === null) return;
      const seconds = (performance.now() - visibleSince) / 1000;
      visibleSince = null;
      if (seconds >= MIN_SECONDS) send({ event: 'time', page, seconds });
    };

    const onVisibilityChange = () => {
      if (document.visibilityState === 'hidden') flush();
      else if (visibleSince === null) visibleSince = performance.now();
    };

    document.addEventListener('visibilitychange', onVisibilityChange);
    window.addEventListener('pagehide', flush);
    return () => {
      // Route change (or unmount): report time spent on the old route.
      flush();
      document.removeEventListener('visibilitychange', onVisibilityChange);
      window.removeEventListener('pagehide', flush);
    };
  }, [pathname]);

  return null;
}

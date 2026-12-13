// One account state for the cabinet and the Telegram Mini App: GET /api/me/sync long-polls until the
// subscription, wallet, pending payments or server list change, then the page reloads its data.
// A paid order therefore appears without a manual refresh, whichever client the customer paid in.

export type SyncFetch = (url: string, init: RequestInit) => Promise<Response>;

export function watchAccount(api: string, onChange: () => void, fetcher: SyncFetch = (u, i) => fetch(u, i)): () => void {
  let stopped = false;
  let version = "";
  let cancel: () => void;
  const pause = (ms: number) => new Promise<void>(resolve => {
    const timer = setTimeout(resolve, ms);
    cancel = () => { clearTimeout(timer); resolve(); };
  });
  (async () => {
    let failures = 0;
    while (!stopped) {
      if (typeof document !== "undefined" && document.visibilityState === "hidden") { await pause(5000); continue; }
      const ctrl = new AbortController();
      const timer = setTimeout(() => ctrl.abort(), 35000);
      cancel = () => { clearTimeout(timer); ctrl.abort(); };
      try {
        const query = version ? `?since=${encodeURIComponent(version)}&wait=25` : "";
        const r = await fetcher(`${api}/api/me/sync${query}`, {credentials: "include", signal: ctrl.signal});
        if (stopped) break;
        if (r.status === 200) {
          const body = await r.json();
          if (stopped) break;
          const changed = Boolean(version) && body.version !== version;
          version = body.version || "";
          if (changed) onChange();
        } else if (r.status !== 304) {
          throw new Error(`HTTP ${r.status}`);
        }
        failures = 0;
      } catch {
        if (stopped) break;
        failures += 1;
      } finally {
        clearTimeout(timer);
      }
      if (failures) await pause(Math.min(60000, 2000 * 2 ** Math.min(failures, 5)));
    }
  })();
  return () => {
    if (stopped) return;
    stopped = true;
    cancel();
  };
}

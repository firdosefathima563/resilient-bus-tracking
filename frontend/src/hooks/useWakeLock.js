import { useEffect, useState } from "react";

// Screen Wake Lock API: stops the phone screen from sleeping while `active`.
export default function useWakeLock(active) {
  const [status, setStatus] = useState("off");

  useEffect(() => {
    if (!active) { setStatus("off"); return; }
    if (!("wakeLock" in navigator)) { setStatus("unsupported"); return; }
    let lock = null;
    let ended = false;
    async function request() {
      if (document.visibilityState !== "visible") return;
      try {
        const fresh = await navigator.wakeLock.request("screen");
        if (ended) { fresh.release(); return; }
        lock = fresh;
        setStatus("on");
        fresh.addEventListener("release", () => !ended && setStatus("released"));
      } catch {
        setStatus("refused"); // for example in battery saver mode
      }
    }
    // The browser drops the lock when the page is hidden, so ask again on return.
    document.addEventListener("visibilitychange", request);
    request();
    return () => {
      ended = true;
      document.removeEventListener("visibilitychange", request);
      lock?.release().catch(() => {});
    };
  }, [active]);

  return status;
}

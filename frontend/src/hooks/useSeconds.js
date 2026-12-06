import { useEffect, useState } from "react";

// Whole seconds passed since `since` last changed. Drives timers and countdowns.
export default function useSeconds(since) {
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    setSeconds(0);
    if (!since) return;
    const started = Date.now();
    const timer = setInterval(() => setSeconds(Math.floor((Date.now() - started) / 1000)), 1000);
    return () => clearInterval(timer);
  }, [since]);
  return seconds;
}

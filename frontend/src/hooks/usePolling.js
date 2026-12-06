import { useEffect, useState } from "react";

// Calls `load` now and then every `ms` milliseconds.
export default function usePolling(load, ms, deps) {
  const [state, setState] = useState({ data: null, error: null });

  useEffect(() => {
    let stopped = false;
    let timer;
    setState({ data: null, error: null });
    async function run() {
      try {
        const data = await load();
        if (!stopped) setState({ data, error: null });
      } catch (error) {
        // keep the old data on screen, but remember that the call failed
        if (!stopped) setState((old) => ({ data: old.data, error }));
      }
      if (!stopped) timer = setTimeout(run, ms);
    }
    run();
    return () => { stopped = true; clearTimeout(timer); };
  }, deps); // eslint-disable-line react-hooks/exhaustive-deps

  return state;
}

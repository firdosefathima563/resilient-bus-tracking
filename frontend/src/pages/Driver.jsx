import React, { useCallback, useEffect, useRef, useState } from "react";
import { api } from "../api.js";
import Icon from "../icons.jsx";
import { useLang } from "../i18n.jsx";
import useSeconds from "../hooks/useSeconds.js";
import { clock, metresBetween } from "../lib/format.js";
import usePolling from "../hooks/usePolling.js";
import useWakeLock from "../hooks/useWakeLock.js";
import { enqueue, readQueue, remove } from "../lib/queue.js";

const SEND_EVERY_MS = 5000;
const GEO_OPTIONS = { enableHighAccuracy: true, maximumAge: 0, timeout: 15000 };

// Turn GPS accuracy (metres) into 0-4 signal bars.
function signal(accuracy) {
  if (accuracy === undefined) return [0, "—"];
  if (accuracy <= 10) return [4, "Excellent"];
  if (accuracy <= 25) return [3, "Good"];
  if (accuracy <= 50) return [2, "Fair"];
  if (accuracy <= 100) return [1, "Weak"];
  return [0, "Too weak"];
}

export default function Driver() {
  const buses = usePolling(() => api("/buses"), 30000, []);
  const routes = usePolling(() => api("/routes"), 60000, []);
  const [busId, setBusId] = useState("");
  const [routeId, setRouteId] = useState("");
  const [pin, setPin] = useState("");
  const [trip, setTrip] = useState(null);          // {busId, routeId, pin} while running
  const [busy, setBusy] = useState(false);
  const [fix, setFix] = useState(null);            // latest GPS position
  const [send, setSend] = useState({ ok: null, text: "Nothing sent yet" });
  const [queued, setQueued] = useState(readQueue().length);
  const [error, setError] = useState("");

  const latest = useRef(null);       // newest fix from the phone
  const lastQueued = useRef(0);      // timestamp of the last fix we saved
  const flushing = useRef(false);    // only one upload loop at a time
  const credentials = useRef({});    // PIN per bus, kept in memory only
  const pendingStop = useRef(null);  // "end trip" that could not be delivered yet

  const wake = useWakeLock(Boolean(trip));
  const { t } = useLang();
  const elapsed = useSeconds(trip);               // trip timer
  const [distance, setDistance] = useState(0);    // metres travelled this trip
  const counted = useRef(null);                   // last point added to the distance

  useEffect(() => { if (!busId && buses.data?.length) setBusId(String(buses.data[0].id)); },
    [buses.data, busId]);
  useEffect(() => { if (!routeId && routes.data?.length) setRouteId(String(routes.data[0].id)); },
    [routes.data, routeId]);

  // Upload saved readings, oldest first.
  const flush = useCallback(async () => {
    if (flushing.current) return;
    flushing.current = true;
    try {
      for (;;) {
        const next = readQueue().find((r) => credentials.current[r.bus_id]);
        if (!next) break;
        const headers = { "X-Driver-Pin": credentials.current[next.bus_id] };
        try {
          const reply = await api("/gps", { method: "POST", body: next, headers });
          remove(next);
          setSend(reply.stored
            ? { ok: true, text: `Sent successfully at ${new Date().toLocaleTimeString()}` }
            : { ok: false, text: `Server skipped a reading: ${reply.reason}` });
        } catch (e) {
          if (e.status === 422) { remove(next); continue; } // invalid: never retry
          if (e.status === 401) delete credentials.current[next.bus_id];
          setSend({ ok: false, text: e.status === 0
            ? "No internet. Readings are saved and will be retried."
            : e.message });
          break;
        }
        setQueued(readQueue().length);
      }
      const stop = pendingStop.current;
      if (stop && !readQueue().some((r) => r.bus_id === stop.busId)) {
        try {
          await api("/trips/stop", { method: "POST", body: { bus_id: stop.busId },
                                     headers: { "X-Driver-Pin": stop.pin } });
          if (pendingStop.current === stop) pendingStop.current = null;
          setSend({ ok: true, text: "Trip ended on the server" });
        } catch {
          setSend({ ok: false, text: "Will end the trip on the server when online." });
        }
      }
    } finally {
      flushing.current = false;
      setQueued(readQueue().length);
    }
  }, []);

  // Retry regularly, and immediately when the internet comes back.
  useEffect(() => {
    const timer = setInterval(flush, SEND_EVERY_MS);
    window.addEventListener("online", flush);
    return () => { clearInterval(timer); window.removeEventListener("online", flush); };
  }, [flush]);

  // While a trip runs: watch the GPS and save one reading every 5 seconds.
  useEffect(() => {
    if (!trip) return;
    let ended = false;
    function onFix(position) {
      latest.current = position;
      setFix(position.coords);
      setError("");
      const c = position.coords;
      if (c.accuracy <= 50) {
        if (!counted.current) counted.current = c;
        else {
          const moved = metresBetween(counted.current, c);
          // ignore small jitter while the bus stands still
          if (moved > Math.max(15, c.accuracy)) {
            setDistance((d) => d + moved);
            counted.current = c;
          }
        }
      }
    }
    function onError(e) {
      setError(e.code === 1
        ? "Location permission was denied. Allow it in the browser settings."
        : "Waiting for a GPS signal…");
    }
    // Save a fix to the queue (each fix only once) and try to upload it.
    function save(position) {
      if (ended || position.timestamp <= lastQueued.current) return;
      lastQueued.current = position.timestamp;
      const c = position.coords;
      enqueue({
        bus_id: trip.busId,
        lat: c.latitude,
        lng: c.longitude,
        speed: c.speed === null || Number.isNaN(c.speed) || c.speed < 0 ? null : c.speed,
        accuracy: Math.max(c.accuracy, 0.1),
        timestamp: new Date(position.timestamp).toISOString(),
      });
      setQueued(readQueue().length);
      flush();
    }
    function sample() {
      const position = latest.current;
      if (position && position.timestamp > lastQueued.current) { save(position); return; }
      // No new fix since last time (bus standing still): ask for one and save it at once.
      navigator.geolocation.getCurrentPosition(
        (p) => { onFix(p); save(p); }, onError, GEO_OPTIONS);
    }
    const watch = navigator.geolocation.watchPosition(onFix, onError, GEO_OPTIONS);
    const first = setTimeout(sample, 1000);
    const timer = setInterval(sample, SEND_EVERY_MS);
    return () => {
      ended = true;
      navigator.geolocation.clearWatch(watch);
      clearTimeout(first);
      clearInterval(timer);
    };
  }, [trip, flush]);

  // Warn before closing the page in the middle of a trip.
  useEffect(() => {
    if (!trip) return;
    const warn = (e) => { e.preventDefault(); e.returnValue = ""; };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [trip]);

  async function start() {
    setError("");
    if (!window.isSecureContext) {
      setError("GPS works only on HTTPS or localhost. Open this page using an https:// address.");
      return;
    }
    if (!navigator.geolocation) { setError("This browser has no GPS support."); return; }
    if (!busId || !routeId || !pin) { setError("Choose a bus and route and enter the PIN."); return; }
    setBusy(true);
    try {
      // Ask for permission first, so we never start a trip without GPS.
      await new Promise((resolve, reject) =>
        navigator.geolocation.getCurrentPosition(resolve, reject, GEO_OPTIONS));
      await api("/trips/start", {
        method: "POST", headers: { "X-Driver-Pin": pin },
        body: { bus_id: Number(busId), route_id: Number(routeId) },
      });
      credentials.current[Number(busId)] = pin;
      pendingStop.current = null;
      latest.current = null;
      counted.current = null;
      setDistance(0);
      setTrip({ busId: Number(busId), routeId: Number(routeId), pin });
    } catch (e) {
      if (e.code === 1) setError("Location permission was denied. Allow it and try again.");
      else if (e.code === 2 || e.code === 3) setError("No GPS signal. Move to an open area and try again.");
      else setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  function stop() {
    pendingStop.current = { busId: trip.busId, pin: trip.pin };
    setTrip(null);
    setFix(null);
    flush();
  }

  const [bars, quality] = signal(fix?.accuracy);

  return (
    <div className="narrow">
      <section className={`driver-hero ${trip ? "running" : ""}`}>
        <span className="logo big-logo"><Icon name="wheel" size={34} /></span>
        <div>
          <h2>{t("Driver")}</h2>
          <p>{trip ? `${t("Trip time")} ${clock(elapsed)}` : t("Start Trip")}</p>
        </div>
      </section>

      <section className="card">
        <label>{t("Bus")}
          <select value={busId} disabled={!!trip} onChange={(e) => setBusId(e.target.value)}>
            {buses.data?.map((b) => <option key={b.id} value={b.id}>{b.number}</option>)}
          </select>
        </label>
        <label>{t("Route")}
          <select value={routeId} disabled={!!trip} onChange={(e) => setRouteId(e.target.value)}>
            {routes.data?.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
          </select>
        </label>
        <label>{t("Driver PIN")}
          <input type="password" inputMode="numeric" autoComplete="off" value={pin}
                 disabled={!!trip} onChange={(e) => setPin(e.target.value)} />
        </label>
        <button className={trip ? "big stop" : "big start"} disabled={busy} onClick={trip ? stop : start}>
          <Icon name={trip ? "clock" : "send"} size={26} />
          {t(busy ? "Starting…" : trip ? "Stop Trip" : "Start Trip")}
        </button>
        {error && <p className="notice offline" role="alert">{error}</p>}
        {buses.error && <p className="notice offline">{buses.error.message}</p>}
      </section>

      <section className="card">
        <div className="row">
          <strong><Icon name="signal" size={18} /> {t("GPS signal")}: {quality}</strong>
          <span className="bars" aria-hidden="true">
            {[1, 2, 3, 4].map((n) => <i key={n} className={n <= bars ? "on" : ""} />)}
          </span>
        </div>
        <div className="facts">
          <div><Icon name="pin" /><small>{t("GPS accuracy")}</small>
            <strong>{fix ? `± ${Math.round(fix.accuracy)} m` : "—"}</strong></div>
          <div><Icon name="speed" /><small>{t("Speed")}</small>
            <strong>{fix && fix.speed !== null ? `${Math.round(fix.speed * 3.6)} km/h` : "—"}</strong></div>
          <div><Icon name="route" /><small>{t("Distance")}</small>
            <strong>{(distance / 1000).toFixed(2)} km</strong></div>
          <div><Icon name="send" /><small>{t("Waiting to send")}</small><strong>{queued}</strong></div>
          <div><Icon name="sun" /><small>{t("Screen awake")}</small><strong>{wake}</strong></div>
        </div>
        <p className={`notice ${send.ok === false ? "estimated" : send.ok ? "live" : ""}`}>{send.text}</p>
        {fix && fix.accuracy > 100 && (
          <p className="notice estimated">Accuracy is poor, so the server will skip these readings.</p>
        )}
        {queued > 0 && !trip && (
          <p className="muted">To upload saved readings after reloading, enter the PIN and start a trip.</p>
        )}
      </section>

      <p className="card notice estimated">
        <strong>{t("Keep this page open with the screen on for the whole trip. Phones pause web pages in the background, and tracking stops if you switch apps or lock the screen.")}</strong>
      </p>
    </div>
  );
}

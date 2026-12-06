import React, { useEffect, useMemo, useState } from "react";
import { api } from "../api.js";
import Icon from "../icons.jsx";
import { useLang } from "../i18n.jsx";
import usePolling from "../hooks/usePolling.js";
import usePersistent from "../hooks/usePersistent.js";
import MapView from "../components/MapView.jsx";
import Search from "../components/Search.jsx";
import StatusPanel from "../components/StatusPanel.jsx";
import StopsList from "../components/StopsList.jsx";
import { askPermission, notify } from "../lib/notify.js";

const NONE = [];

export default function Passenger() {
  const { t } = useLang();
  const shared = Number(new URLSearchParams(window.location.search).get("bus")) || null;
  const [busId, setBusId] = useState(shared);
  const [stopsByRoute, setStopsByRoute] = useState({});
  const [favStops, setFavStops] = usePersistent("fav-stops", []);
  const [favBuses, setFavBuses] = usePersistent("fav-buses", []);
  const [alert, setAlert] = usePersistent("alert", null); // {busId, stopId, name}
  const [minutes, setMinutes] = usePersistent("alert-minutes", 3);
  const [focus, setFocus] = useState(null);
  const [toast, setToast] = useState("");

  const buses = usePolling(() => api("/buses"), 15000, []);
  const routes = usePolling(() => api("/routes"), 60000, []);

  // Pick a bus automatically: a saved running one, then any running one.
  useEffect(() => {
    const list = buses.data;
    if (!list?.length || list.some((b) => b.id === busId)) return;
    setBusId((list.find((b) => b.trip_active && favBuses.includes(b.id)) ||
              list.find((b) => b.trip_active) || list[0]).id);
  }, [buses.data, busId]);

  // Load the stops of every route (used by the map and the search box).
  useEffect(() => {
    if (!routes.data) return;
    let cancelled = false;
    Promise.all(routes.data.map((r) => api(`/routes/${r.id}/stops`).then((s) => [r.id, s])))
      .then((pairs) => !cancelled && setStopsByRoute(Object.fromEntries(pairs)))
      .catch(() => {});
    return () => { cancelled = true; };
  }, [routes.data]);

  // Ask for the status every 5 seconds.
  const poll = usePolling(
    () => (busId ? api(`/bus/${busId}/status`) : Promise.resolve(null)), 5000, [busId]);
  const status = poll.data?.bus_id === busId ? poll.data : null;

  const route = useMemo(
    () => routes.data?.find((r) => r.id === status?.route_id), [routes.data, status?.route_id]);
  const stops = (route && stopsByRoute[route.id]) || NONE;

  // Nearby-stop alert: fire once when the ETA drops below the chosen minutes.
  useEffect(() => {
    if (!status || !alert || alert.busId !== status.bus_id || poll.error) return;
    const stop = status.upcoming_stops.find((s) => s.stop_id === alert.stopId);
    if (!stop || stop.eta_seconds > minutes * 60) return;
    const message = `${t("Your bus is near")}: ${alert.name}` +
      (status.data_type === "LIVE" ? "" : ` (${t("ESTIMATED")})`);
    setToast(message);
    notify("Resilient Bus", message);
    setAlert(null);
  }, [status]);

  const toggle = (list, setList, id) =>
    setList(list.includes(id) ? list.filter((x) => x !== id) : [...list, id]);

  function chooseAlert(stop) {
    if (alert?.stopId === stop.stop_id) { setAlert(null); return; }
    askPermission();
    setAlert({ busId, stopId: stop.stop_id, name: stop.name });
  }

  function pickFromSearch(pickedRoute, stop) {
    const onRoute = buses.data?.filter((b) => b.route_id === pickedRoute.id) || [];
    const bus = onRoute.find((b) => b.trip_active) || onRoute[0];
    if (!bus) { setToast(`No bus is assigned to ${pickedRoute.name} yet.`); return; }
    setBusId(bus.id);
    if (stop) setFocus({ ...stop });
  }

  async function share() {
    const url = `${window.location.origin}/track?bus=${busId}`;
    try {
      if (navigator.share) await navigator.share({ title: "Track this bus", url });
      else { await navigator.clipboard.writeText(url); setToast(t("Link copied")); }
    } catch (e) {
      if (e.name !== "AbortError") setToast(url); // show it so it can be copied by hand
    }
  }

  const error = poll.error || buses.error;
  const ordered = [...(buses.data || [])].sort(
    (a, b) => favBuses.includes(b.id) - favBuses.includes(a.id));

  return (
    <>
      <Search routes={routes.data || NONE} stopsByRoute={stopsByRoute}
              favourites={favStops} onPick={pickFromSearch} />
      <div className="layout">
        <div>
          <div className="card toolbar">
            <label>{t("Bus")}
              <select value={busId ?? ""} onChange={(e) => setBusId(Number(e.target.value))}>
                {ordered.map((b) => (
                  <option key={b.id} value={b.id}>
                    {favBuses.includes(b.id) ? "★ " : ""}{b.number}
                    {b.trip_active ? ` (${t("running")})` : ""}
                  </option>
                ))}
              </select>
            </label>
            <button className={`round ${favBuses.includes(busId) ? "on" : ""}`} disabled={!busId}
                    aria-label={`${t("Save")} ${t("Bus")}`}
                    onClick={() => toggle(favBuses, setFavBuses, busId)}>
              <Icon name="star" filled={favBuses.includes(busId)} />
            </button>
            <button className="round" disabled={!busId} aria-label={t("Share")} onClick={share}>
              <Icon name="share" />
            </button>
          </div>
          <MapView path={route?.path} stops={stops} position={status?.position}
                   estimated={status?.data_type !== "LIVE"} focus={focus} />
          {route && <p className="muted"><Icon name="route" size={16} /> {route.name}</p>}
        </div>
        <div>
          {error && (
            <p className="card notice offline" role="alert">
              <Icon name="wifiOff" size={18} /> {error.message}. {t("Retrying automatically…")}
            </p>
          )}
          {status && !poll.error ? (
            <>
              <StatusPanel status={status} />
              <StopsList status={status} favourites={favStops}
                         onFavourite={(id) => toggle(favStops, setFavStops, id)}
                         alert={alert?.busId === busId ? alert : null} onAlert={chooseAlert} />
              <div className="card">
                <label>{t("Alert me when within")}
                  <select value={minutes} onChange={(e) => setMinutes(Number(e.target.value))}>
                    {[2, 3, 5, 10].map((m) => <option key={m} value={m}>{m} {t("min")}</option>)}
                  </select>
                </label>
                {alert && <p className="notice live"><Icon name="bell" size={16} /> {alert.name}</p>}
                <small>{t("Alerts work only while this page is open.")}</small>
              </div>
            </>
          ) : (!error && <><div className="skeleton tall" /><div className="skeleton tall" /></>)}
        </div>
      </div>
      {toast && (
        <button className="toast" role="alert" onClick={() => setToast("")}>
          <Icon name="bell" /> {toast} ✕
        </button>
      )}
    </>
  );
}

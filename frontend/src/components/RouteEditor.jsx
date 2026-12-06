import React, { useState } from "react";
import { api } from "../api.js";
import Icon from "../icons.jsx";
import MapPicker from "./MapPicker.jsx";

let nextKey = 0;
const makeStop = (name = "", lat = "", lng = "") => ({ key: nextKey++, name, lat, lng });

// Form for adding a new route or editing an existing one.
export default function RouteEditor({ initial, headers, onDone, onCancel }) {
  const [name, setName] = useState(initial?.name || "");
  const [stops, setStops] = useState(() => initial
    ? initial.stops.map((s) => makeStop(s.name, s.lat, s.lng))
    : []);
  // Show a road shape only if it is more detailed than "straight lines between stops".
  const [path, setPath] = useState(() => {
    if (!initial) return "";
    const plain = initial.path.length === initial.stops.length && initial.path.every(
      (p, i) => Math.abs(p[0] - initial.stops[i].lat) < 1e-6 &&
                Math.abs(p[1] - initial.stops[i].lng) < 1e-6);
    return plain ? "" : initial.path.map((p) => p.join(", ")).join("\n");
  });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const change = (key, fields) =>
    setStops((list) => list.map((s) => (s.key === key ? { ...s, ...fields } : s)));
  const swap = (i, j) => setStops((list) => {
    const copy = [...list];
    [copy[i], copy[j]] = [copy[j], copy[i]];
    return copy;
  });

  function readPath() {
    if (!path.trim()) return null;
    return path.trim().split("\n").map((line) => {
      const parts = line.split(",").map((x) => Number(x.trim()));
      if (parts.length !== 2 || parts.some(Number.isNaN)) throw new Error(`Bad path line: ${line}`);
      return parts;
    });
  }

  async function save(event) {
    event.preventDefault();
    setError("");
    if (stops.length < 2) { setError("A route needs at least two stops."); return; }
    setBusy(true);
    try {
      const body = {
        name: name.trim(),
        stops: stops.map((s) => ({ name: s.name.trim(), lat: Number(s.lat), lng: Number(s.lng) })),
        path: readPath(),
      };
      await api(initial ? `/admin/routes/${initial.id}` : "/admin/routes",
                { method: initial ? "PUT" : "POST", body, headers });
      onDone(`Saved "${body.name}".`);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={save}>
      <section className="card">
        <h2>{initial ? "Edit route" : "New route"}</h2>
        <label>Route name
          <input required maxLength="120" value={name} onChange={(e) => setName(e.target.value)} />
        </label>
        <p className="muted">Click the map to add stops in travel order. Drag a marker to move it.</p>
        <MapPicker stops={stops}
                   onAdd={(lat, lng) => setStops((l) => [...l, makeStop(`Stop ${l.length + 1}`, lat, lng)])}
                   onMove={(key, lat, lng) => change(key, { lat, lng })} />
        {initial && <p className="notice estimated">Changing stops or the road shape deletes the
          travel times learned for this route.</p>}
      </section>

      {stops.map((s, i) => (
        <section className="card" key={s.key}>
          <div className="row">
            <strong>Stop {i + 1}</strong>
            <span>
              <button type="button" className="round" disabled={i === 0} aria-label="Move up"
                      onClick={() => swap(i, i - 1)}><Icon name="up" size={16} /></button>
              <button type="button" className="round" disabled={i === stops.length - 1}
                      aria-label="Move down" onClick={() => swap(i, i + 1)}><Icon name="down" size={16} /></button>
              <button type="button" className="round danger" aria-label="Remove stop"
                      onClick={() => setStops(stops.filter((x) => x.key !== s.key))}>
                <Icon name="trash" size={16} /></button>
            </span>
          </div>
          <label>Name
            <input required value={s.name} onChange={(e) => change(s.key, { name: e.target.value })} />
          </label>
          <div className="pair">
            <label>Latitude
              <input required type="number" step="any" min="-90" max="90" value={s.lat}
                     onChange={(e) => change(s.key, { lat: e.target.value })} />
            </label>
            <label>Longitude
              <input required type="number" step="any" min="-180" max="180" value={s.lng}
                     onChange={(e) => change(s.key, { lng: e.target.value })} />
            </label>
          </div>
        </section>
      ))}

      <section className="card">
        <button type="button" className="secondary" onClick={() => setStops([...stops, makeStop()])}>
          <Icon name="plus" /> Add stop by typing
        </button>
        <label>Road shape (optional, one "lat, lng" per line, in travel order)
          <textarea rows="4" value={path} onChange={(e) => setPath(e.target.value)} />
        </label>
        {error && <p className="notice offline" role="alert">{error}</p>}
        <button className="big start" disabled={busy}>{busy ? "Saving…" : "Save route"}</button>
        <button type="button" className="secondary" onClick={onCancel}>Cancel</button>
      </section>
    </form>
  );
}

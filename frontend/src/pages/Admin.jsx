import React, { useEffect, useState } from "react";
import { api } from "../api.js";
import Icon from "../icons.jsx";
import RouteEditor from "../components/RouteEditor.jsx";
import BusManager from "../components/BusManager.jsx";

const when = (t) => (t ? new Date(t * 1000).toLocaleString() : "running");

export default function Admin() {
  const [token, setToken] = useState("");      // kept in memory only, never saved
  const [signedIn, setSignedIn] = useState(false);
  const [tab, setTab] = useState("routes");
  const [data, setData] = useState({ routes: [], buses: [], trips: [] });
  const [editing, setEditing] = useState(null); // null, "new" or a route
  const [message, setMessage] = useState(null);
  const [version, setVersion] = useState(0);    // change it to reload the lists
  const headers = { "X-Admin-Token": token };

  useEffect(() => {
    if (!signedIn) return;
    Promise.all([api("/routes"), api("/buses"), api("/admin/trips", { headers })])
      .then(([routes, buses, trips]) => setData({ routes, buses, trips }))
      .catch((e) => setMessage({ ok: false, text: e.message }));
  }, [signedIn, version, tab]);

  async function signIn(event) {
    event.preventDefault();
    try {
      await api("/admin/check", { headers });
      setSignedIn(true);
      setMessage(null);
    } catch (e) {
      setMessage({ ok: false, text: e.message });
    }
  }

  function done(text) {
    setEditing(null);
    setMessage({ ok: true, text });
    setVersion((v) => v + 1);
  }

  async function remove(url, question) {
    if (!window.confirm(question)) return;
    try {
      await api(url, { method: "DELETE", headers });
      done("Deleted.");
    } catch (e) {
      setMessage({ ok: false, text: e.message });
    }
  }

  async function edit(route) {
    try {
      setEditing({ ...route, stops: await api(`/routes/${route.id}/stops`) });
      setMessage(null);
    } catch (e) {
      setMessage({ ok: false, text: e.message });
    }
  }

  const notice = message && (
    <p className={`card notice ${message.ok ? "live" : "offline"}`} role="status">{message.text}</p>);

  if (!signedIn) {
    return (
      <form className="narrow card" onSubmit={signIn}>
        <h2><Icon name="shield" /> Admin dashboard</h2>
        <label>Admin token
          <input type="password" required value={token} onChange={(e) => setToken(e.target.value)} />
        </label>
        <button className="big start">Open dashboard</button>
        {notice}
      </form>
    );
  }

  return (
    <div className="narrow">
      <div className="grid stats">
        {[["route", "Routes", data.routes.length], ["bus", "Buses", data.buses.length],
          ["send", "Running now", data.buses.filter((b) => b.trip_active).length]].map(([i, l, n]) => (
          <div className="stat" key={l}><Icon name={i} /><strong>{n}</strong><small>{l}</small></div>
        ))}
      </div>
      <div className="tabs" role="tablist">
        {["routes", "buses", "trips"].map((x) => (
          <button key={x} role="tab" aria-selected={tab === x} className={tab === x ? "active" : ""}
                  onClick={() => { setTab(x); setEditing(null); setMessage(null); }}>{x}</button>
        ))}
      </div>
      {notice}

      {tab === "routes" && (editing ? (
        <RouteEditor initial={editing === "new" ? null : editing} headers={headers}
                     onDone={done} onCancel={() => setEditing(null)} />
      ) : (
        <>
          <button className="big start" onClick={() => setEditing("new")}>
            <Icon name="plus" /> New route
          </button>
          {data.routes.map((r) => (
            <div className="card row" key={r.id}>
              <span><Icon name="route" /> <strong>{r.name}</strong><small>{r.stop_count} stops</small></span>
              <span>
                <button className="round" aria-label={`Edit ${r.name}`} onClick={() => edit(r)}>
                  <Icon name="edit" size={16} /></button>
                <button className="round danger" aria-label={`Delete ${r.name}`}
                        onClick={() => remove(`/admin/routes/${r.id}`,
                          `Delete "${r.name}" and its learned travel times?`)}>
                  <Icon name="trash" size={16} /></button>
              </span>
            </div>
          ))}
        </>
      ))}

      {tab === "buses" && <BusManager buses={data.buses} headers={headers} onDone={done} onDelete={remove} />}

      {tab === "trips" && (
        <section className="card">
          <h2>Trip history</h2>
          {data.trips.length === 0 ? <p className="muted">No trips yet.</p> : data.trips.map((x) => (
            <div className="trip" key={x.id}>
              <strong>{x.bus_number}</strong> <small>{x.route_name}</small>
              <small>{when(x.started_at)} → {when(x.ended_at)}</small>
              <small>{x.readings} readings · average speed {x.avg_speed_kmph ?? "—"} km/h</small>
            </div>
          ))}
        </section>
      )}
    </div>
  );
}

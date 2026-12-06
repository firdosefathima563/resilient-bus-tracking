import React from "react";
import Icon from "../icons.jsx";
import Video from "../components/Video.jsx";

const FLOW = [
  ["phone", "Driver's phone", "GPS every 5 s, offline queue"],
  ["server", "FastAPI server", "Checks, snaps to route, stores in SQLite"],
  ["brain", "ML model", "Predicts time to each stop"],
  ["map", "Passenger page", "Map, status and ETAs every 5 s"],
];

export default function Help() {
  return (
    <div className="narrow">
      <h2 className="title"><Icon name="help" /> About this project</h2>
      <section className="card">
        <h3>The problem</h3>
        <p>Bus trackers often freeze when the GPS or mobile network drops, so passengers cannot
          tell where the bus is or whether the screen is out of date.</p>
        <h3>The solution</h3>
        <p>The server keeps estimating along the stored route, says clearly that it is estimating,
          and lowers its confidence the longer the gap lasts.</p>
      </section>
      <section className="card">
        <h3>Architecture</h3>
        <ol className="flow">
          {FLOW.map(([icon, title, body], i) => (
            <li key={title}><span className={`chip c${i % 3}`}><Icon name={icon} /></span>
              <div><strong>{title}</strong><small>{body}</small></div></li>
          ))}
        </ol>
      </section>
      <section className="card">
        <h3>Resilient mode</h3>
        <pre>{`v_hat = alpha * v_last + (1 - alpha) * v_hist
s_hat = s_last + v_hat * dt
confidence = exp(-dt / tau)`}</pre>
        <p className="muted">Defaults: alpha 0.6, tau 120 s, data counted as lost after 15 s.</p>
      </section>
      <div className="card"><Video name="how-it-works" label="How the system works" /></div>
      <section className="card">
        <h3>Driver instructions</h3>
        <ol>
          <li>Open the Driver page using an https:// address (or localhost).</li>
          <li>Choose your bus and route, enter the PIN and tap Start Trip.</li>
          <li>Allow location access.</li>
          <li>Keep the page open with the screen on, and keep the phone charging.</li>
          <li>Tap Stop Trip at the end.</li>
        </ol>
      </section>
    </div>
  );
}

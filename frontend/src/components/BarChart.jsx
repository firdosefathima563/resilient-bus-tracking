import React from "react";

// Simple horizontal bar chart made with HTML, so no chart library is needed.
export default function BarChart({ title, note, rows, unit = "", max }) {
  const top = max ?? Math.max(...rows.flatMap((r) => r.bars.map((b) => b.value)), 1e-9);
  return (
    <section className="card">
      <h3>{title}</h3>
      {note && <small>{note}</small>}
      {rows.map((r) => (
        <div className="chart-row" key={r.label}>
          <span>{r.label}</span>
          {r.bars.map((b) => (
            <div className="chart-line" key={b.name || r.label}>
              <div className="chart-track">
                <div className={`chart-bar ${b.colour}`}
                     style={{ width: `${Math.max(0, Math.min(100, (b.value / top) * 100))}%` }} />
              </div>
              <strong>{b.value}{unit}{b.name ? ` ${b.name}` : ""}</strong>
            </div>
          ))}
        </div>
      ))}
    </section>
  );
}

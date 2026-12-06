import React, { useEffect, useState } from "react";
import { api } from "../api.js";
import Icon from "../icons.jsx";
import BarChart from "../components/BarChart.jsx";

export default function Models() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => { api("/models/compare").then(setData).catch((e) => setError(e.message)); }, []);

  const rows = (key, colour) => data.models.map((m) => ({
    label: m.name + (m.name === data.best_model ? " ★" : ""),
    bars: [{ value: Number(m[key].toFixed(key === "r2" ? 3 : 2)), colour }],
  }));
  const gapRows = (key) => data.gaps.map((g) => ({
    label: `${g.gap_s} s gap`,
    bars: [{ name: "resilient", value: g[`${key}_resilient`], colour: "teal" },
           { name: "frozen", value: g[`${key}_frozen`], colour: "grey" }],
  }));

  return (
    <>
      <h2 className="title"><Icon name="brain" /> Model insights</h2>
      {error && <p className="card notice offline">{error}</p>}
      {!data && !error && <div className="skeleton tall" />}
      {data && !data.available && <p className="card muted">{data.message}</p>}
      {data?.available && (
        <>
          <p className="card notice estimated">
            <strong>{data.data_note}.</strong> These results do not show accuracy on real roads.
          </p>
          <div className="grid three">
            <BarChart title="MAE (seconds)" note="Lower is better" rows={rows("mae", "violet")} />
            <BarChart title="RMSE (seconds)" note="Lower is better" rows={rows("rmse", "amber")} />
            <BarChart title="R²" note="Closer to 1 is better" rows={rows("r2", "teal")} max={1} />
          </div>
          <section className="card">
            <div className="table-wrap">
              <table>
                <thead><tr><th>Model</th><th>MAE (s)</th><th>RMSE (s)</th><th>R²</th></tr></thead>
                <tbody>
                  {data.models.map((m) => (
                    <tr key={m.name} className={m.name === data.best_model ? "best" : ""}>
                      <td>{m.name}{m.name === data.best_model ? " ★" : ""}</td>
                      <td>{m.mae.toFixed(2)}</td><td>{m.rmse.toFixed(2)}</td><td>{m.r2.toFixed(3)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <small>★ model in use, chosen by cross-validation on the training trips.
              Trained {data.trained_at}.</small>
          </section>
          <h2 className="title"><Icon name="wifiOff" /> Resilient estimate against a frozen tracker</h2>
          {data.gaps?.length ? (
            <div className="grid two">
              <BarChart title="Arrival time error" note="Average, lower is better" unit=" s"
                        rows={gapRows("eta_mae")} />
              <BarChart title="Position error" note="Average, lower is better" unit=" m"
                        rows={gapRows("pos_mae")} />
            </div>
          ) : <p className="card muted">Run python ml/evaluate.py to see this comparison.</p>}
        </>
      )}
    </>
  );
}

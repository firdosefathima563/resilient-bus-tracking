import React from "react";
import Icon from "../icons.jsx";
import useSeconds from "../hooks/useSeconds.js";
import { clock } from "../lib/format.js";
import { useLang } from "../i18n.jsx";

// Vertical timeline of the stops ahead, with a countdown for each.
export default function StopsList({ status, favourites, onFavourite, alert, onAlert }) {
  const { t } = useLang();
  const elapsed = useSeconds(status); // counts down between two polls
  const stops = status.upcoming_stops;
  const estimated = status.data_type !== "LIVE";

  return (
    <section className="card">
      <h2>{t("Upcoming stops")}</h2>
      {stops.length === 0 ? (
        <p className="muted">
          {t(status.is_offline ? "Arrival times will return when the bus is back online."
                               : "The bus has reached the end of the route.")}
        </p>
      ) : (
        <ol className={`timeline ${estimated ? "estimated" : ""}`}>
          {stops.map((s, i) => {
            const saved = favourites.includes(s.stop_id);
            const watching = alert?.stopId === s.stop_id;
            return (
              <li key={s.stop_id} className={i === 0 ? "next" : ""}>
                <div className="what">
                  {i === 0 && <small className="tag">{t("Next stop")}</small>}
                  <strong>{s.name}</strong>
                  <small>{(s.distance_remaining_m / 1000).toFixed(1)} {t("km away")}</small>
                </div>
                <span className="eta">{estimated ? "~" : ""}{clock(s.eta_seconds - elapsed)}</span>
                <button className={`round ${saved ? "on" : ""}`} aria-pressed={saved}
                        aria-label={`${t("Save")} ${s.name}`} onClick={() => onFavourite(s.stop_id)}>
                  <Icon name="star" size={18} filled={saved} />
                </button>
                <button className={`round ${watching ? "on" : ""}`} aria-pressed={watching}
                        aria-label={`${t("Notify me")} ${s.name}`} onClick={() => onAlert(s)}>
                  <Icon name="bell" size={18} filled={watching} />
                </button>
              </li>
            );
          })}
        </ol>
      )}
    </section>
  );
}

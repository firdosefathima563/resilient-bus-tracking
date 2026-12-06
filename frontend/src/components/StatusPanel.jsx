import React from "react";
import Icon from "../icons.jsx";
import useSeconds from "../hooks/useSeconds.js";
import { useLang } from "../i18n.jsx";

// Circular confidence gauge: the coloured arc is the confidence value.
function Gauge({ percent, kind, label }) {
  const round = 2 * Math.PI * 42;
  return (
    <div className={`gauge ${kind}`} role="img" aria-label={`${label} ${percent}%`}>
      <svg viewBox="0 0 100 100">
        <circle cx="50" cy="50" r="42" className="track" />
        <circle cx="50" cy="50" r="42" className="value" strokeDasharray={round}
                strokeDashoffset={round * (1 - percent / 100)} />
      </svg>
      <div><strong>{percent}%</strong><small>{label}</small></div>
    </div>
  );
}

export default function StatusPanel({ status }) {
  const { t } = useLang();
  const extra = useSeconds(status);
  const offline = status.is_offline;
  const kind = offline ? "offline" : status.data_type === "LIVE" ? "live" : "estimated";
  const age = status.seconds_since_last_reading;

  return (
    <section className="card">
      <div className="row">
        <span className={`badge ${kind}`}>
          {kind === "live" && <i className="dot" />}
          {t(offline ? "OFFLINE" : status.data_type)}
        </span>
        <span className="muted"><Icon name="bus" size={16} /> {status.bus_number}</span>
      </div>
      <p className={`notice ${kind}`} role="status">
        {kind !== "live" && <Icon name="wifiOff" size={18} />} {t(status.message)}
      </p>
      <div className="status">
        <Gauge percent={Math.round(status.confidence * 100)} kind={kind} label={t("Confidence")} />
        <div className="facts one">
          <div><Icon name="clock" /><small>{t("Last update")}</small>
            <strong>{age === null ? "—" : `${age + extra} ${t("seconds ago")}`}</strong></div>
          <div><Icon name="speed" />
            <small>{t(status.data_type === "LIVE" ? "Speed" : "Estimated speed")}</small>
            <strong>{status.speed_kmph === null || offline ? "—" : `${status.speed_kmph} km/h`}</strong></div>
        </div>
      </div>
    </section>
  );
}

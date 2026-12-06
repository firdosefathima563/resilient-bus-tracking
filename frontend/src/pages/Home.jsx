import React from "react";
import Icon from "../icons.jsx";
import Video from "../components/Video.jsx";
import { Link } from "../App.jsx";
import { useLang } from "../i18n.jsx";

const STEPS = [
  ["phone", "The driver taps Start Trip", "The phone sends its position every 5 seconds."],
  ["brain", "The model predicts arrival", "You see the bus and the time to every stop."],
  ["wifiOff", "Tracking survives signal loss", "The position is estimated until live data returns."],
];
const FEATURES = [
  ["map", "Live map", "/track"],
  ["bell", "Arrival alerts", "/track"],
  ["wifiOff", "Works through signal loss", "/help"],
  ["chart", "Machine learning ETAs", "/models"],
];

export default function Home() {
  const { t } = useLang();
  return (
    <>
      <section className="hero">
        <div>
          <h1>{t("Know where your bus is, even when the signal drops")}</h1>
          <p>{t("Live GPS from the driver's phone, arrival times from machine learning, and honest estimates when data is lost.")}</p>
          <div className="actions">
            <Link to="/track" className="button primary"><Icon name="map" />{t("Track a bus")}</Link>
            <Link to="/driver" className="button ghost"><Icon name="wheel" />{t("I am a driver")}</Link>
          </div>
        </div>
        <Video name="hero" label="Animation of a bus passing through a tunnel" autoPlay />
      </section>

      <h2 className="title">{t("How it works")}</h2>
      <div className="grid three">
        {STEPS.map(([icon, title, body], i) => (
          <article className="card step" key={title}>
            <span className={`chip c${i}`}><Icon name={icon} size={26} /></span>
            <h3>{i + 1}. {t(title)}</h3>
            <p className="muted">{t(body)}</p>
          </article>
        ))}
      </div>
      <div className="card wide"><Video name="how-it-works" label="How the system works" /></div>

      <h2 className="title">{t("Features")}</h2>
      <div className="grid four">
        {FEATURES.map(([icon, title, to], i) => (
          <Link to={to} className={`feature f${i}`} key={title}>
            <Icon name={icon} size={30} /><strong>{t(title)}</strong><Icon name="arrow" />
          </Link>
        ))}
      </div>
    </>
  );
}

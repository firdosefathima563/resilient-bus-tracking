import React, { useState } from "react";
import Icon from "../icons.jsx";
import { useLang } from "../i18n.jsx";

// Finds routes and stops by name. Saved stops are offered before you type.
export default function Search({ routes, stopsByRoute, favourites, onPick }) {
  const { t } = useLang();
  const [text, setText] = useState("");
  const [open, setOpen] = useState(false);
  const query = text.trim().toLowerCase();

  const allStops = routes.flatMap((r) =>
    (stopsByRoute[r.id] || []).map((s) => ({ key: `s${s.id}`, label: s.name, sub: r.name,
                                            route: r, stop: s })));
  const results = query
    ? [...routes.map((r) => ({ key: `r${r.id}`, label: r.name, sub: t("Route"), route: r })),
       ...allStops].filter((x) => x.label.toLowerCase().includes(query)).slice(0, 8)
    : allStops.filter((x) => favourites.includes(x.stop.id));

  function pick(item) {
    setText("");
    setOpen(false);
    onPick(item.route, item.stop);
  }

  return (
    <div className="search" onBlur={(e) => !e.currentTarget.contains(e.relatedTarget) && setOpen(false)}>
      <Icon name="search" />
      <input type="search" value={text} placeholder={t("Search a route or stop")}
             aria-label={t("Search a route or stop")} onFocus={() => setOpen(true)}
             onChange={(e) => { setText(e.target.value); setOpen(true); }} />
      {open && (query || results.length > 0) && (
        <ul>
          {!query && <li className="muted">{t("Saved stops")}</li>}
          {results.length === 0 && <li className="muted">{t("No matches")}</li>}
          {results.map((x) => (
            <li key={x.key}>
              <button onClick={() => pick(x)}>
                <Icon name={x.stop ? "pin" : "route"} size={18} />
                <span><strong>{x.label}</strong><small>{x.sub}</small></span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

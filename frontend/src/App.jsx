import React, { createContext, useContext, useEffect, useState } from "react";
import Icon from "./icons.jsx";
import { useLang } from "./i18n.jsx";
import usePersistent from "./hooks/usePersistent.js";
import Home from "./pages/Home.jsx";
import Passenger from "./pages/Passenger.jsx";
import Driver from "./pages/Driver.jsx";
import Models from "./pages/Models.jsx";
import Admin from "./pages/Admin.jsx";
import Help from "./pages/Help.jsx";

const PAGES = {
  "/": ["Home", "home", Home],
  "/track": ["Track", "map", Passenger],
  "/driver": ["Driver", "wheel", Driver],
  "/models": ["Insights", "chart", Models],
  "/admin": ["Admin", "shield", Admin],
  "/help": ["Help", "help", Help],
};

const NavContext = createContext(() => {});

// A link that changes the page without reloading it.
export function Link({ to, children, ...rest }) {
  const go = useContext(NavContext);
  return (
    <a href={to} {...rest} onClick={(e) => {
      if (e.metaKey || e.ctrlKey) return;
      e.preventDefault();
      go(to);
    }}>{children}</a>
  );
}

export default function App() {
  const [path, setPath] = useState(window.location.pathname);
  const { t, lang, setLang } = useLang();
  const prefersDark = window.matchMedia?.("(prefers-color-scheme: dark)").matches;
  const [theme, setTheme] = usePersistent("theme", prefersDark ? "dark" : "light");

  useEffect(() => { document.documentElement.dataset.theme = theme; }, [theme]);
  useEffect(() => {
    const onBack = () => setPath(window.location.pathname);
    window.addEventListener("popstate", onBack);
    return () => window.removeEventListener("popstate", onBack);
  }, []);

  function go(to) {
    window.history.pushState({}, "", to);
    setPath(window.location.pathname);
    window.scrollTo(0, 0);
  }

  const current = PAGES[path] ? path : "/";
  const Page = PAGES[current][2];

  // The driver page stays mounted once opened, so switching tabs never stops a trip.
  const [driverOpened, setDriverOpened] = useState(current === "/driver");
  useEffect(() => { if (current === "/driver") setDriverOpened(true); }, [current]);

  return (
    <NavContext.Provider value={go}>
      <header className="top">
        <Link to="/" className="brand">
          <span className="logo"><Icon name="bus" size={22} /></span>
          <span>Resilient Bus</span>
        </Link>
        <nav className="menu" aria-label="Main">
          {Object.entries(PAGES).map(([to, [label, icon]]) => (
            <Link key={to} to={to} className={to === current ? "active" : ""}
                  aria-current={to === current ? "page" : undefined}>
              <Icon name={icon} /><span>{t(label)}</span>
            </Link>
          ))}
        </nav>
        <div className="tools">
          <button className="tool" onClick={() => setLang(lang === "en" ? "kn" : "en")}
                  aria-label="Change language">
            <Icon name="globe" size={18} />{lang === "en" ? "ಕನ್ನಡ" : "English"}
          </button>
          <button className="tool" onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
                  aria-label="Switch light or dark mode">
            <Icon name={theme === "dark" ? "sun" : "moon"} size={18} />
          </button>
        </div>
      </header>
      <main>
        {driverOpened && <div hidden={current !== "/driver"}><Driver /></div>}
        {current !== "/driver" && <div className="page" key={current}><Page /></div>}
      </main>
    </NavContext.Provider>
  );
}

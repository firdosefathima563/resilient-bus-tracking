import React from "react";
import { createRoot } from "react-dom/client";
import "leaflet/dist/leaflet.css";
import "./styles.css";
import App from "./App.jsx";
import { LanguageProvider } from "./i18n.jsx";

createRoot(document.getElementById("root")).render(
  <LanguageProvider><App /></LanguageProvider>);

// The service worker makes the app installable (only in the built version).
if (import.meta.env.PROD && "serviceWorker" in navigator) {
  window.addEventListener("load", () => navigator.serviceWorker.register("/sw.js").catch(() => {}));
}

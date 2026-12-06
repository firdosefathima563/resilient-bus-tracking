// A small built-in icon set (simple line drawings), so no extra library is needed.
import React from "react";

const PATHS = {
  bus: "M6 3h12a2 2 0 0 1 2 2v11a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V5a2 2 0 0 1 2-2z M4 11h16 M8 14h.01 M16 14h.01 M7 17v3 M17 17v3",
  home: "M3 11l9-8 9 8 M5 10v10h5v-6h4v6h5V10",
  map: "M3 6l6-3 6 3 6-3v15l-6 3-6-3-6 3z M9 3v15 M15 6v15",
  wheel: "M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18z M12 10a2 2 0 1 0 0 4a2 2 0 0 0 0-4z M3.5 10.5L10 12 M20.5 10.5L14 12 M12 14v7",
  chart: "M4 20V4 M4 20h16 M8 16v-5 M13 16V7 M18 16v-8",
  shield: "M12 3l8 3v6c0 5-3.5 8-8 9-4.500-1-8-4-8-9V6z M9 12l2 2 4-4",
  help: "M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18z M9.500 9a2.500 2.500 0 1 1 3.500 2.300c-.700.400-1 .900-1 1.700 M12 17h.01",
  sun: "M12 8a4 4 0 1 0 0 8a4 4 0 0 0 0-8z M12 2v2 M12 20v2 M2 12h2 M20 12h2 M5 5l1.500 1.500 M17.500 17.500L19 19 M19 5l-1.500 1.500 M6.500 17.500L5 19",
  moon: "M20 14.500A8.500 8.500 0 0 1 9.500 4a8.500 8.500 0 1 0 10.500 10.500z",
  search: "M11 4a7 7 0 1 0 0 14a7 7 0 0 0 0-14z M20 20l-4-4",
  star: "M12 3l2.700 5.800 6.300.800-4.600 4.300 1.200 6.200L12 17l-5.600 3.100 1.200-6.200L3 9.600l6.300-.800z",
  bell: "M6 16v-5a6 6 0 0 1 12 0v5l2 2H4z M10 21h4",
  share: "M12 15V3 M8 7l4-4 4 4 M5 12v8h14v-8",
  pin: "M12 21s7-6 7-11.500a7 7 0 0 0-14 0C5 15 12 21 12 21z M12 7a2.500 2.500 0 1 0 0 5a2.500 2.500 0 0 0 0-5z",
  clock: "M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18z M12 7v5l3 2",
  speed: "M4 18a9 9 0 1 1 16 0 M12 14l4-4",
  signal: "M5 20v-3 M10 20v-7 M15 20V9 M20 20V4",
  route: "M6 16a2.500 2.500 0 1 0 0 5a2.500 2.500 0 0 0 0-5z M18 3a2.500 2.500 0 1 0 0 5a2.500 2.500 0 0 0 0-5z M8.500 18.500H16a3.500 3.500 0 0 0 0-7H8a3.500 3.500 0 0 1 0-7h7.500",
  brain: "M9 4a3 3 0 0 0-3 3 3 3 0 0 0-2 5 3 3 0 0 0 2 5 3 3 0 0 0 6 0V6a2 2 0 0 0-3-2z M15 4a3 3 0 0 1 3 3 3 3 0 0 1 2 5 3 3 0 0 1-2 5 3 3 0 0 1-6 0",
  wifiOff: "M3 3l18 18 M8.500 16a5 5 0 0 1 7 0 M5 12.500a10 10 0 0 1 4-2.300 M19 12.500a10 10 0 0 0-5-2.600 M2 9a15 15 0 0 1 4-2.600 M22 9a15 15 0 0 0-11-3.900 M12 20h.01",
  phone: "M8 2h8a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z M11 18h2",
  server: "M4 4h16v6H4z M4 14h16v6H4z M8 7h.01 M8 17h.01",
  trash: "M4 7h16 M9 7V4h6v3 M6 7l1 14h10l1-14",
  edit: "M4 20h4L19 9l-4-4L4 16z M13 7l4 4",
  plus: "M12 5v14 M5 12h14",
  up: "M12 19V5 M6 11l6-6 6 6",
  down: "M12 5v14 M6 13l6 6 6-6",
  arrow: "M5 12h14 M13 6l6 6-6 6",
  send: "M21 3L3 11l7 3 3 7z M10 14l5-5",
  globe: "M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18z M3 12h18 M12 3c3 3 3 15 0 18 M12 3c-3 3-3 15 0 18",
};

export default function Icon({ name, size = 20, filled = false }) {
  return (
    <svg className="icon" width={size} height={size} viewBox="0 0 24 24" aria-hidden="true"
         fill={filled ? "currentColor" : "none"} stroke="currentColor" strokeWidth="2"
         strokeLinecap="round" strokeLinejoin="round">
      <path d={PATHS[name]} />
    </svg>
  );
}

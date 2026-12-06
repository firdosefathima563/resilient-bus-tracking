import React from "react";
import Icon from "../icons.jsx";

// Shown if a video file is missing: a bus travelling along a route, drawn with code.
export default function BusAnimation() {
  const route = "M20 190 C90 120 130 220 200 150 S310 70 380 60";
  return (
    <div className="animation" role="img" aria-label="A bus moving along its route">
      <svg viewBox="0 0 400 240">
        <path d={route} fill="none" stroke="#e8d5af" strokeWidth="7" strokeLinecap="round" />
        <circle r="16" fill="#fff" stroke="#22c55e" strokeWidth="4">
          <animateMotion dur="8s" repeatCount="indefinite" path={route} />
        </circle>
      </svg>
      <Icon name="bus" size={48} />
    </div>
  );
}

import React, { useState } from "react";
import BusAnimation from "./BusAnimation.jsx";

// Plays /videos/<name>.mp4. Replace the file with your own recording at any time.
export default function Video({ name, label, autoPlay = false }) {
  const [failed, setFailed] = useState(false);
  const calm = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  if (failed) return <BusAnimation />;
  const auto = autoPlay && !calm;
  return (
    <video className="video" controls playsInline muted autoPlay={auto} loop={autoPlay}
           preload={auto ? "auto" : "none"} poster={`/videos/${name}.jpg`} aria-label={label}>
      <source src={`/videos/${name}.mp4`} type="video/mp4" onError={() => setFailed(true)} />
    </video>
  );
}

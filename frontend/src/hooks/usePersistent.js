import { useEffect, useState } from "react";

// Like useState, but remembered on this device (favourites, theme, language).
export default function usePersistent(key, initial) {
  const [value, setValue] = useState(() => {
    try {
      const saved = localStorage.getItem(key);
      return saved === null ? initial : JSON.parse(saved);
    } catch {
      return initial;
    }
  });
  useEffect(() => {
    try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* blocked */ }
  }, [key, value]);
  return [value, setValue];
}

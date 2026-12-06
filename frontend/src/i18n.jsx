// English and Kannada. The English sentence itself is the key, so a missing
// translation simply shows English. Ask a Kannada reader to check the wording.
import React, { createContext, useContext, useEffect } from "react";
import usePersistent from "./hooks/usePersistent.js";

const kn = {
  "Home": "ಮುಖಪುಟ", "Track": "ಟ್ರ್ಯಾಕ್", "Driver": "ಚಾಲಕ", "Insights": "ವಿಶ್ಲೇಷಣೆ",
  "Admin": "ನಿರ್ವಾಹಕ", "Help": "ಸಹಾಯ",
  "Know where your bus is, even when the signal drops":
    "ಸಿಗ್ನಲ್ ಕಡಿತವಾದರೂ ನಿಮ್ಮ ಬಸ್ ಎಲ್ಲಿದೆ ಎಂದು ತಿಳಿಯಿರಿ",
  "Live GPS from the driver's phone, arrival times from machine learning, and honest estimates when data is lost.":
    "ಚಾಲಕರ ಫೋನ್‌ನಿಂದ ನೇರ GPS, ಮೆಷಿನ್ ಲರ್ನಿಂಗ್‌ನಿಂದ ಆಗಮನ ಸಮಯ, ಮತ್ತು ಡೇಟಾ ಕಳೆದಾಗ ಪ್ರಾಮಾಣಿಕ ಅಂದಾಜು.",
  "Track a bus": "ಬಸ್ ಟ್ರ್ಯಾಕ್ ಮಾಡಿ", "I am a driver": "ನಾನು ಚಾಲಕ",
  "How it works": "ಇದು ಹೇಗೆ ಕೆಲಸ ಮಾಡುತ್ತದೆ", "Features": "ವೈಶಿಷ್ಟ್ಯಗಳು",
  "The driver taps Start Trip": "ಚಾಲಕರು ಪ್ರಯಾಣ ಆರಂಭಿಸುತ್ತಾರೆ",
  "The phone sends its position every 5 seconds.": "ಫೋನ್ ಪ್ರತಿ 5 ಸೆಕೆಂಡಿಗೆ ಸ್ಥಳವನ್ನು ಕಳುಹಿಸುತ್ತದೆ.",
  "The model predicts arrival": "ಮಾದರಿಯು ಆಗಮನ ಸಮಯವನ್ನು ಊಹಿಸುತ್ತದೆ",
  "You see the bus and the time to every stop.": "ಬಸ್ ಮತ್ತು ಪ್ರತಿ ನಿಲ್ದಾಣದ ಸಮಯವನ್ನು ನೋಡಿ.",
  "Tracking survives signal loss": "ಸಿಗ್ನಲ್ ಕಳೆದರೂ ಟ್ರ್ಯಾಕಿಂಗ್ ಮುಂದುವರಿಯುತ್ತದೆ",
  "The position is estimated until live data returns.": "ನೇರ ಡೇಟಾ ಮರಳುವವರೆಗೆ ಸ್ಥಳವನ್ನು ಅಂದಾಜಿಸಲಾಗುತ್ತದೆ.",
  "Live map": "ನೇರ ನಕ್ಷೆ", "Arrival alerts": "ಆಗಮನ ಎಚ್ಚರಿಕೆಗಳು",
  "Works through signal loss": "ಸಿಗ್ನಲ್ ಇಲ್ಲದಾಗಲೂ ಕೆಲಸ ಮಾಡುತ್ತದೆ",
  "Machine learning ETAs": "ಮೆಷಿನ್ ಲರ್ನಿಂಗ್ ಆಗಮನ ಸಮಯ",
  "Search a route or stop": "ಮಾರ್ಗ ಅಥವಾ ನಿಲ್ದಾಣ ಹುಡುಕಿ", "Saved stops": "ಉಳಿಸಿದ ನಿಲ್ದಾಣಗಳು",
  "No matches": "ಯಾವುದೂ ಸಿಗಲಿಲ್ಲ", "Bus": "ಬಸ್", "Route": "ಮಾರ್ಗ", "running": "ಚಾಲನೆಯಲ್ಲಿದೆ",
  "Share": "ಹಂಚಿಕೊಳ್ಳಿ", "Link copied": "ಲಿಂಕ್ ನಕಲಿಸಲಾಗಿದೆ", "Save": "ಉಳಿಸಿ",
  "Upcoming stops": "ಮುಂದಿನ ನಿಲ್ದಾಣಗಳು", "Next stop": "ಮುಂದಿನ ನಿಲ್ದಾಣ",
  "km away": "ಕಿ.ಮೀ ದೂರ", "Notify me": "ನನಗೆ ತಿಳಿಸಿ", "Alert me when within": "ಇಷ್ಟು ಸಮಯವಿದ್ದಾಗ ತಿಳಿಸಿ",
  "min": "ನಿಮಿಷ", "Your bus is near": "ನಿಮ್ಮ ಬಸ್ ಹತ್ತಿರದಲ್ಲಿದೆ",
  "Alerts work only while this page is open.": "ಈ ಪುಟ ತೆರೆದಿರುವಾಗ ಮಾತ್ರ ಎಚ್ಚರಿಕೆಗಳು ಕೆಲಸ ಮಾಡುತ್ತವೆ.",
  "LIVE": "ನೇರ", "ESTIMATED": "ಅಂದಾಜು", "OFFLINE": "ಆಫ್‌ಲೈನ್", "Confidence": "ವಿಶ್ವಾಸ",
  "Last update": "ಕೊನೆಯ ನವೀಕರಣ", "seconds ago": "ಸೆಕೆಂಡುಗಳ ಹಿಂದೆ", "Speed": "ವೇಗ",
  "Estimated speed": "ಅಂದಾಜು ವೇಗ",
  "Live tracking.": "ನೇರ ಟ್ರ್ಯಾಕಿಂಗ್.",
  "Signal lost. Position and arrival times are estimates.":
    "ಸಿಗ್ನಲ್ ಕಳೆದಿದೆ. ಸ್ಥಳ ಮತ್ತು ಆಗಮನ ಸಮಯ ಅಂದಾಜು ಮಾತ್ರ.",
  "The bus is offline. Showing its last estimated position.":
    "ಬಸ್ ಆಫ್‌ಲೈನ್ ಆಗಿದೆ. ಕೊನೆಯ ಅಂದಾಜು ಸ್ಥಳವನ್ನು ತೋರಿಸಲಾಗುತ್ತಿದೆ.",
  "The bus appears to be off its usual route.": "ಬಸ್ ತನ್ನ ಸಾಮಾನ್ಯ ಮಾರ್ಗದಿಂದ ಹೊರಗಿರುವಂತಿದೆ.",
  "Waiting for the first GPS signal.": "ಮೊದಲ GPS ಸಿಗ್ನಲ್‌ಗಾಗಿ ಕಾಯಲಾಗುತ್ತಿದೆ.",
  "This bus is not running a trip right now.": "ಈ ಬಸ್ ಈಗ ಪ್ರಯಾಣದಲ್ಲಿಲ್ಲ.",
  "Arrival times will return when the bus is back online.":
    "ಬಸ್ ಮತ್ತೆ ಆನ್‌ಲೈನ್ ಆದಾಗ ಆಗಮನ ಸಮಯ ಕಾಣಿಸುತ್ತದೆ.",
  "The bus has reached the end of the route.": "ಬಸ್ ಮಾರ್ಗದ ಕೊನೆಯನ್ನು ತಲುಪಿದೆ.",
  "Retrying automatically…": "ಸ್ವಯಂಚಾಲಿತವಾಗಿ ಮರುಪ್ರಯತ್ನಿಸಲಾಗುತ್ತಿದೆ…",
  "Driver PIN": "ಚಾಲಕ PIN", "Start Trip": "ಪ್ರಯಾಣ ಆರಂಭಿಸಿ", "Stop Trip": "ಪ್ರಯಾಣ ನಿಲ್ಲಿಸಿ",
  "Starting…": "ಆರಂಭಿಸಲಾಗುತ್ತಿದೆ…", "GPS signal": "GPS ಸಿಗ್ನಲ್", "Trip time": "ಪ್ರಯಾಣ ಸಮಯ",
  "Distance": "ದೂರ", "Waiting to send": "ಕಳುಹಿಸಲು ಬಾಕಿ", "GPS accuracy": "GPS ನಿಖರತೆ",
  "Screen awake": "ಪರದೆ ಎಚ್ಚರ",
  "Keep this page open with the screen on for the whole trip. Phones pause web pages in the background, and tracking stops if you switch apps or lock the screen.":
    "ಪ್ರಯಾಣದುದ್ದಕ್ಕೂ ಪರದೆ ಆನ್ ಇಟ್ಟು ಈ ಪುಟವನ್ನು ತೆರೆದಿಡಿ. ಬೇರೆ ಆ್ಯಪ್‌ಗೆ ಹೋದರೆ ಅಥವಾ ಪರದೆ ಲಾಕ್ ಮಾಡಿದರೆ ಟ್ರ್ಯಾಕಿಂಗ್ ನಿಲ್ಲುತ್ತದೆ.",
};

const LanguageContext = createContext(null);

export function LanguageProvider({ children }) {
  const [lang, setLang] = usePersistent("lang", "en");
  useEffect(() => { document.documentElement.lang = lang; }, [lang]);
  const t = (text) => (lang === "kn" && kn[text]) || text;
  return (
    <LanguageContext.Provider value={{ lang, setLang, t }}>{children}</LanguageContext.Provider>
  );
}

export const useLang = () => useContext(LanguageContext);

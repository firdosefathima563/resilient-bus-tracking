import React, { useEffect, useRef } from "react";
import L from "leaflet";

// Admin map: click to add a stop, drag a numbered marker to move it.
export default function MapPicker({ stops, onAdd, onMove }) {
  const box = useRef(null);
  const map = useRef(null);
  const layer = useRef(null);
  const handlers = useRef({});
  handlers.current = { onAdd, onMove }; // always call the newest functions

  const placed = stops
    .map((s, i) => ({ ...s, number: i + 1 }))
    .filter((s) => s.lat !== "" && s.lng !== "");

  useEffect(() => {
    map.current = L.map(box.current).setView([13.41, 77.727], 13);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    }).addTo(map.current);
    layer.current = L.layerGroup().addTo(map.current);
    map.current.on("click", (e) =>
      handlers.current.onAdd(e.latlng.lat.toFixed(6), e.latlng.lng.toFixed(6)));
    if (placed.length > 1) {
      map.current.fitBounds(placed.map((s) => [Number(s.lat), Number(s.lng)]), { padding: [30, 30] });
    }
    return () => map.current.remove();
  }, []);

  useEffect(() => {
    layer.current.clearLayers();
    const points = placed.map((s) => [Number(s.lat), Number(s.lng)]);
    if (points.length > 1) {
      L.polyline(points, { color: "#8c1d2f", weight: 4, dashArray: "6 8" }).addTo(layer.current);
    }
    placed.forEach((s) => {
      const marker = L.marker([Number(s.lat), Number(s.lng)], {
        draggable: true,
        icon: L.divIcon({ className: "", iconSize: [30, 30], iconAnchor: [15, 15],
                          html: `<div class="stop-pin">${s.number}</div>` }),
      }).addTo(layer.current);
      marker.on("dragend", () => {
        const p = marker.getLatLng();
        handlers.current.onMove(s.key, p.lat.toFixed(6), p.lng.toFixed(6));
      });
    });
  }, [JSON.stringify(placed.map((s) => [s.lat, s.lng, s.number]))]);

  return <div ref={box} className="map picker" />;
}

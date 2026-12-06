import React, { useEffect, useRef } from "react";
import L from "leaflet";
import { busSvg } from "./busSvg.js";

// Leaflet map with OpenStreetMap tiles: route line, stop markers and a moving bus.
export default function MapView({ path, stops, position, estimated, focus }) {
  const box = useRef(null);
  const map = useRef(null);
  const routeLayer = useRef(null);
  const bus = useRef(null);
  const frame = useRef(0);
  const pathKey = JSON.stringify(path || []); // redraw only if the route really changes

  useEffect(() => {
    map.current = L.map(box.current).setView([13.41, 77.727], 13);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    }).addTo(map.current);
    routeLayer.current = L.layerGroup().addTo(map.current);
    return () => {
      cancelAnimationFrame(frame.current);
      map.current.remove();
      bus.current = null;
    };
  }, []);

  useEffect(() => {
    routeLayer.current.clearLayers();
    if (!path?.length) return;
    const line = L.polyline(path, { color: "#8c1d2f", weight: 6, opacity: 0.85 });
    line.addTo(routeLayer.current);
    stops.forEach((s) => {
      const label = document.createElement("span");
      label.textContent = `${s.seq}. ${s.name}`; // textContent keeps names harmless
      L.circleMarker([s.lat, s.lng], {
        radius: 7, color: "#6d1424", weight: 3, fillColor: "#fff", fillOpacity: 1,
      }).bindPopup(label).addTo(routeLayer.current);
    });
    map.current.fitBounds(line.getBounds(), { padding: [30, 30] });
  }, [pathKey, stops]);

  useEffect(() => {
    cancelAnimationFrame(frame.current);
    if (!position) {
      bus.current?.remove();
      bus.current = null;
      return;
    }
    const target = L.latLng(position.lat, position.lng);
    const icon = L.divIcon({
      className: "", iconSize: [40, 40], iconAnchor: [20, 20],
      html: `<div class="bus-icon ${estimated ? "estimated" : ""}">${busSvg}</div>`,
    });
    if (!bus.current) {
      bus.current = L.marker(target, { icon, zIndexOffset: 1000 }).addTo(map.current);
      return;
    }
    bus.current.setIcon(icon);
    // Glide from the old point to the new one over one second.
    const from = bus.current.getLatLng();
    const started = performance.now();
    function step(now) {
      const f = Math.min((now - started) / 1000, 1);
      bus.current.setLatLng([
        from.lat + (target.lat - from.lat) * f,
        from.lng + (target.lng - from.lng) * f,
      ]);
      if (f < 1) frame.current = requestAnimationFrame(step);
    }
    frame.current = requestAnimationFrame(step);
  }, [position?.lat, position?.lng, estimated]);

  // Move to a stop chosen in the search box.
  useEffect(() => {
    if (focus) map.current.setView([focus.lat, focus.lng], 15);
  }, [focus]);

  return <div ref={box} className="map" />;
}

// app/incidents/IncidentMap.tsx — leaflet map, client-only (loaded via dynamic import)
"use client";

// import { MapContainer, TileLayer, CircleMarker, Popup } from "react-leaflet";
// import "leaflet/dist/leaflet.css";
// import { IncidentCluster } from "@/lib/api";

import {
  MapContainer as LeafletMapContainer,
  TileLayer as LeafletTileLayer,
  CircleMarker as LeafletCircleMarker,
  Popup,
} from "react-leaflet";
import "leaflet/dist/leaflet.css";
import { IncidentCluster } from "@/lib/api";

/* react-leaflet v5 type definitions omit standard props like `center`;
   cast to permissive component types — runtime behavior is unaffected. */
const MapContainer = LeafletMapContainer as unknown as React.ComponentType<Record<string, unknown>>;
const TileLayer = LeafletTileLayer as unknown as React.ComponentType<Record<string, unknown>>;
const CircleMarker = LeafletCircleMarker as unknown as React.ComponentType<Record<string, unknown>>;

// district centroids (approximate)
const COORDS: Record<string, [number, number]> = {
  Harare: [-17.83, 31.05], Bulawayo: [-20.15, 28.58], Mutare: [-18.97, 32.67],
  Gweru: [-19.45, 29.82], Bindura: [-17.3, 31.33], Marondera: [-18.19, 31.55],
  Chinhoyi: [-17.37, 30.19], Masvingo: [-20.07, 30.83], Gokwe: [-18.21, 28.93],
  Kwekwe: [-18.93, 29.81], Chipinge: [-20.19, 32.62],
  "Mount Darwin": [-16.77, 31.58], Hwedza: [-18.62, 31.58],
};

export default function IncidentMap({ clusters }: { clusters: IncidentCluster[] }) {
  return (
    <MapContainer
      center={[-19.0, 30.0]}
      zoom={6}
      style={{ height: 420, width: "100%" }}
      scrollWheelZoom={false}
    >
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      {clusters.map((c, i) => {
        const pos = COORDS[c.district];
        if (!pos) return null;
        const alert = c.reports >= 3;
        return (
          <CircleMarker
            key={i}
            center={pos}
            radius={6 + Math.min(c.reports * 3, 18)}
            pathOptions={{
              color: alert ? "#b4552d" : "#1e5137",
              fillColor: alert ? "#b4552d" : "#1e5137",
              fillOpacity: 0.45,
              weight: 2,
            }}
          >
            <Popup>
              <strong>{c.suspected_name ?? c.incident_type}</strong>
              <br />
              {c.district} — {c.reports} report{c.reports > 1 ? "s" : ""} ({c.target_type})
              <br />
              latest: {c.latest.slice(0, 10)}
              {alert && (
                <>
                  <br />
                  <em>Active alert — contact AGRITEX / veterinary services.</em>
                </>
              )}
            </Popup>
          </CircleMarker>
        );
      })}
    </MapContainer>
  );
}

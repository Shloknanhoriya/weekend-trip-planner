import { useEffect } from "react";
import { MapContainer, TileLayer, Marker, Popup, Polyline, useMap } from "react-leaflet";
import { MapPin, Info, ExternalLink } from "lucide-react";
import "leaflet/dist/leaflet.css";
import "./RouteMap.css";

// Fix for Leaflet marker icon issue
import L from "leaflet";
import markerIcon from "leaflet/dist/images/marker-icon.png";
import markerIcon2x from "leaflet/dist/images/marker-icon-2x.png";
import markerShadow from "leaflet/dist/images/marker-shadow.png";

delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: markerIcon2x,
  iconUrl: markerIcon,
  shadowUrl: markerShadow,
});

function FitBounds({ bounds }) {
  const map = useMap();
  useEffect(() => {
    map.fitBounds(bounds, { padding: [20, 20], maxZoom: 10 });
  }, [map, bounds]);
  return null;
}

function RouteMap({
  origin,
  destination,
  routeGeometry,
  routingSource = "estimated_fallback",
  height = 300
}) {
  const coords = [origin, destination].filter(Boolean);
  if (routeGeometry?.coordinates) coords.push(...routeGeometry.coordinates.map(([lng, lat]) => [lat, lng]));
  const bounds = coords.length ? L.latLngBounds(coords) : null;

  // Default center (India)
  const center = [23.5937, 78.9629];
  const zoom = 5;

  const originCoords = origin ? [origin[0], origin[1]] : center;
  const destCoords = destination ? [destination[0], destination[1]] : center;

  // Determine if we have actual route geometry
  const hasActualRoute = routingSource === "road_network" && routeGeometry && routeGeometry.coordinates;

  if (!origin || !destination) {
    return (
      <div className="route-map-container" style={{ height }}>
        <div className="route-map-placeholder">
          <Info size={32} />
          <p>Enter a starting location and destination to see the route</p>
        </div>
      </div>
    );
  }

  return (
    <div className="route-map-container" style={{ height }}>
      <MapContainer
        center={center}
        zoom={zoom}
        style={{ height: "100%", width: "100%" }}
        scrollWheelZoom={false}
        touchZoom={true}
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          maxZoom={18}
        />

        {bounds && <FitBounds bounds={bounds} />}

        {/* Origin Marker */}
        <Marker position={originCoords}>
          <Popup>
            <div className="marker-popup">
              <MapPin size={16} color="#e74c3c" />
              <strong>Origin</strong>
              <br />
              <span>Lat: {origin[0].toFixed(4)}, Lng: {origin[1].toFixed(4)}</span>
            </div>
          </Popup>
          <div className="custom-marker origin-marker">
            <MapPin size={24} color="#e74c3c" />
          </div>
        </Marker>

        {/* Destination Marker */}
        <Marker position={destCoords}>
          <Popup>
            <div className="marker-popup">
              <MapPin size={16} color="#27ae60" />
              <strong>Destination</strong>
              <br />
              <span>Lat: {destination[0].toFixed(4)}, Lng: {destination[1].toFixed(4)}</span>
            </div>
          </Popup>
          <div className="custom-marker dest-marker">
            <MapPin size={24} color="#27ae60" />
          </div>
        </Marker>

        {/* Route Line */}
        {hasActualRoute && routeGeometry.coordinates && (
          <Polyline
            positions={routeGeometry.coordinates.map(([lng, lat]) => [lat, lng])}
            color="#3498db"
            weight={4}
            opacity={0.8}
            dashArray="5, 5"
          />
        )}

        {/* Fallback straight line for estimated routes */}
        {!hasActualRoute && (
          <Polyline
            positions={[originCoords, destCoords]}
            color="#e67e22"
            weight={3}
            opacity={0.6}
            dashArray="10, 10"
          />
        )}

        {/* Attribution */}
        <div className="map-attribution">
          <ExternalLink size={12} />
          <span>Map data: © OpenStreetMap contributors</span>
          {hasActualRoute && (
            <>
              <span> | </span>
              <span>Routing: © OSRM</span>
            </>
          )}
        </div>
      </MapContainer>

      {/* Route Info Badge */}
      <div className="route-info-badge">
        {hasActualRoute ? (
          <>
            <span className="badge road-network">
              <MapPin size={12} /> Road Network Route (OSRM)
            </span>
          </>
        ) : (
          <>
            <span className="badge estimated-fallback">
              <MapPin size={12} /> Estimated Straight-Line Route
            </span>
          </>
        )}
        <span className="distance-info">
          ~{originCoords && destCoords ? calculateDistance(originCoords, destCoords).toFixed(0) : "?"} km aerial
        </span>
      </div>
    </div>
  );
}

// Simple haversine distance calculation for display
function calculateDistance(coord1, coord2) {
  const R = 6371; // Earth radius in km
  const dLat = (coord2[0] - coord1[0]) * Math.PI / 180;
  const dLon = (coord2[1] - coord1[1]) * Math.PI / 180;
  const a =
    Math.sin(dLat/2) * Math.sin(dLat/2) +
    Math.cos(coord1[0] * Math.PI / 180) * Math.cos(coord2[0] * Math.PI / 180) *
    Math.sin(dLon/2) * Math.sin(dLon/2);
  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1-a));
  return R * c;
}

export default RouteMap;
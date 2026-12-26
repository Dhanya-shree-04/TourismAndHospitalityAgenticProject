import { useEffect, useMemo, useState } from 'react';
import L from 'leaflet';
import {
  MapContainer,
  Marker,
  Polyline,
  Popup,
  TileLayer,
  useMap
} from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import { geocodePlace } from '../utils/geocode';
import { readCoordinates } from '../utils/journeyMapData';

const createMarkerIcon = (label, kind) => L.divIcon({
  className: `journey-marker journey-marker-${kind}`,
  html: `<span><b>${label}</b></span>`,
  iconSize: [34, 42],
  iconAnchor: [17, 35],
  popupAnchor: [0, -32]
});

const originIcon = createMarkerIcon('O', 'origin');
const destinationIcon = createMarkerIcon('D', 'destination');
const stopIcons = new Map();
const EMPTY_LIST = [];

function getStopIcon(number) {
  if (!stopIcons.has(number)) {
    stopIcons.set(number, createMarkerIcon(String(number), 'stop'));
  }
  return stopIcons.get(number);
}

function formatDuration(minutes) {
  if (!Number.isFinite(minutes) || minutes <= 0) {
    return '';
  }
  const hours = Math.floor(minutes / 60);
  const remainingMinutes = Math.round(minutes % 60);
  return [
    hours > 0 ? `${hours} hr${hours === 1 ? '' : 's'}` : '',
    remainingMinutes > 0 ? `${remainingMinutes} min` : ''
  ].filter(Boolean).join(' ');
}

function formatTraffic(status) {
  const normalized = String(status || '').toLowerCase();
  if (!normalized) {
    return '';
  }
  return `${normalized.charAt(0).toUpperCase()}${normalized.slice(1)} traffic`;
}

function MapControls() {
  const map = useMap();
  return (
    <div className="journey-map-controls" aria-label="Map zoom controls">
      <button type="button" aria-label="Zoom in" onClick={() => map.zoomIn()}>
        +
      </button>
      <button type="button" aria-label="Zoom out" onClick={() => map.zoomOut()}>
        −
      </button>
    </div>
  );
}

function FitJourneyBounds({ positions }) {
  const map = useMap();

  useEffect(() => {
    if (positions.length > 1) {
      map.fitBounds(positions, { padding: [36, 36], maxZoom: 12 });
    } else if (positions.length === 1) {
      map.setView(positions[0], 10);
    }
  }, [map, positions]);

  useEffect(() => {
    if (typeof ResizeObserver === 'undefined') {
      return undefined;
    }
    const resizeObserver = new ResizeObserver(() => map.invalidateSize());
    resizeObserver.observe(map.getContainer());
    return () => resizeObserver.disconnect();
  }, [map]);

  return null;
}

export default function JourneyMap({
  origin = '',
  destination = '',
  routeData = null,
  stops = [],
  compact = false,
  className = ''
}) {
  const [resolvedLocations, setResolvedLocations] = useState(null);
  const [lookupError, setLookupError] = useState('');
  const [tileError, setTileError] = useState(false);
  const [selectedLocation, setSelectedLocation] = useState(null);
  const [selectedRouteNumber, setSelectedRouteNumber] = useState(null);

  const routes = routeData?.routes || EMPTY_LIST;
  const routeKey = JSON.stringify(routes.map((route) => [
    route.routeNumber,
    route.distanceKm,
    route.travelTimeMinutes,
    route.trafficStatus,
    route.geometry
  ]));
  useEffect(() => {
    setSelectedRouteNumber(routes[0]?.routeNumber ?? null);
  }, [routeKey]);

  const selectedRoute = routes.find(
    (route) => route.routeNumber === selectedRouteNumber
  ) || routes[0] || null;

  const routeGeometry = selectedRoute?.geometry || EMPTY_LIST;
  const start = routeData?.start || null;
  const end = routeData?.destination || null;
  const locationKey = JSON.stringify({
    origin,
    destination,
    start: start ? [start.name, readCoordinates(start)] : null,
    end: end ? [end.name, readCoordinates(end)] : null,
    routeGeometry,
    stops: stops.map((stop) => [stop.id, stop.name, stop.coordinates])
  });

  useEffect(() => {
    const controller = new AbortController();
    let cancelled = false;
    setResolvedLocations(null);
    setLookupError('');
    const timer = window.setTimeout(async () => {
      const endpoints = [
        {
          id: 'origin',
          name: origin || start?.name || '',
          coordinates: readCoordinates(start) || routeGeometry[0] || null
        },
        {
          id: 'destination',
          name: destination || end?.name || '',
          coordinates: readCoordinates(end) || routeGeometry.at(-1) || null
        }
      ];
      const itineraryStops = stops.map((stop) => ({
        ...stop,
        coordinates: stop.coordinates || null
      }));
      const locations = [...endpoints, ...itineraryStops];
      const resolved = [];
      let error = '';

      for (const location of locations) {
        let coordinates = location.coordinates;
        if (!coordinates && location.name) {
          try {
            coordinates = await geocodePlace(location.name, controller.signal);
          } catch (lookupFailure) {
            if (lookupFailure?.name === 'AbortError') {
              return;
            }
            error = lookupFailure?.message || 'Location lookup failed.';
          }
        }
        resolved.push({ ...location, coordinates });
      }

      if (!cancelled) {
        setResolvedLocations(resolved);
        setLookupError(error);
      }
    }, 280);

    return () => {
      cancelled = true;
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [locationKey]);

  const routeLocations = resolvedLocations || EMPTY_LIST;
  const resolvedOrigin = routeLocations.find((place) => place.id === 'origin');
  const resolvedDestination = routeLocations.find((place) => place.id === 'destination');
  const resolvedStops = useMemo(
    () => routeLocations.filter((place) => place.id !== 'origin' && place.id !== 'destination'),
    [routeLocations]
  );
  const mappedStops = resolvedStops.filter((stop) => stop.coordinates);
  const unresolvedStopCount = resolvedStops.length - mappedStops.length;

  const overviewPositions = useMemo(
    () => [
      resolvedOrigin?.coordinates,
      ...resolvedStops.map((stop) => stop.coordinates),
      resolvedDestination?.coordinates
    ].filter(Boolean),
    [resolvedDestination?.coordinates, resolvedOrigin?.coordinates, resolvedStops]
  );

  const validRouteGeometry = useMemo(
    () => routeGeometry.filter(
      ([latitude, longitude]) =>
        Number.isFinite(latitude) &&
        Number.isFinite(longitude) &&
        Math.abs(latitude) <= 90 &&
        Math.abs(longitude) <= 180
    ),
    [routeGeometry]
  );
  const mapPositions = useMemo(
    () => [...validRouteGeometry, ...overviewPositions],
    [overviewPositions, validRouteGeometry]
  );
  const mapReady = Boolean(
    resolvedLocations &&
    resolvedOrigin?.coordinates &&
    resolvedDestination?.coordinates
  );
  const selectedStop = selectedLocation
    ? routeLocations.find((place) => place.id === selectedLocation)
    : null;
  const hasVerifiedRoute = validRouteGeometry.length > 1;

  const routeLabel = `${origin || start?.name || 'Origin'} → ${destination || end?.name || 'Destination'}`;
  const distance = Number.isFinite(selectedRoute?.distanceKm) && selectedRoute.distanceKm > 0
    ? `${selectedRoute.distanceKm.toLocaleString()} km`
    : '';
  const duration = formatDuration(selectedRoute?.travelTimeMinutes);
  const traffic = formatTraffic(selectedRoute?.trafficStatus);
  const trafficDelay = Number.isFinite(selectedRoute?.trafficDelayMinutes) &&
    selectedRoute.trafficDelayMinutes > 0
    ? `${selectedRoute.trafficDelayMinutes.toLocaleString()} min delay`
    : '';

  return (
    <section className={`journey-map-section ${compact ? 'compact' : ''} ${className}`.trim()}>
      <div className="journey-map-caption">
        <div>
          <span className="journey-map-kicker">Journey canvas</span>
          <p className="journey-map-route-label">{routeLabel}</p>
        </div>
        {routes.length > 1 ? (
          <div className="journey-route-choices" aria-label="Available routes">
            {routes.map((route) => (
              <button
                key={route.routeNumber}
                type="button"
                aria-pressed={selectedRouteNumber === route.routeNumber}
                className={selectedRouteNumber === route.routeNumber ? 'active' : ''}
                onClick={() => setSelectedRouteNumber(route.routeNumber)}
              >
                Route {route.routeNumber}
              </button>
            ))}
          </div>
        ) : null}
      </div>

      <div
        className={`journey-map-frame ${mapReady ? '' : 'is-pending'}`}
        role="region"
        aria-label={`Interactive route map: ${routeLabel}`}
      >
        {mapReady ? (
          <>
            <MapContainer
              center={resolvedOrigin.coordinates}
              zoom={7}
              zoomControl={false}
              scrollWheelZoom
              className="journey-map-canvas"
            >
              <TileLayer
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                eventHandlers={{ tileerror: () => setTileError(true) }}
              />
              <FitJourneyBounds positions={mapPositions} />
              <MapControls />

              {hasVerifiedRoute ? (
                <Polyline
                  positions={validRouteGeometry}
                  pathOptions={{
                    color: '#1e4939',
                    weight: 5,
                    opacity: selectedRouteNumber === selectedRoute?.routeNumber ? 0.94 : 0.56
                  }}
                />
              ) : null}
              {!hasVerifiedRoute && overviewPositions.length > 1 ? (
                <Polyline
                  positions={overviewPositions}
                  pathOptions={{
                    color: '#1e4939',
                    weight: 4,
                    opacity: 0.78,
                    dashArray: '8 9'
                  }}
                />
              ) : null}
              {hasVerifiedRoute && resolvedStops.length > 0 && overviewPositions.length > 1 ? (
                <Polyline
                  positions={overviewPositions}
                  pathOptions={{
                    color: '#b86e4f',
                    weight: 3,
                    opacity: 0.9,
                    dashArray: '5 8'
                  }}
                />
              ) : null}

              {resolvedOrigin?.coordinates ? (
                <Marker
                  position={resolvedOrigin.coordinates}
                  icon={originIcon}
                  title={`Origin: ${resolvedOrigin.name}`}
                  alt={`Origin: ${resolvedOrigin.name}`}
                  eventHandlers={{ click: () => setSelectedLocation('origin') }}
                >
                  <Popup>
                    <strong>Origin</strong><br />
                    {resolvedOrigin.name}
                  </Popup>
                </Marker>
              ) : null}

              {mappedStops.map((stop, index) => (
                <Marker
                  key={stop.id}
                  position={stop.coordinates}
                  icon={getStopIcon(index + 1)}
                  title={`Stop ${index + 1}: ${stop.name}`}
                  alt={`Stop ${index + 1}: ${stop.name}`}
                  eventHandlers={{ click: () => setSelectedLocation(stop.id) }}
                >
                  <Popup>
                    <strong>{index + 1}. {stop.name}</strong>
                    {stop.details ? <><br />{stop.details}</> : null}
                  </Popup>
                </Marker>
              ))}

              {resolvedDestination?.coordinates ? (
                <Marker
                  position={resolvedDestination.coordinates}
                  icon={destinationIcon}
                  title={`Destination: ${resolvedDestination.name}`}
                  alt={`Destination: ${resolvedDestination.name}`}
                  eventHandlers={{ click: () => setSelectedLocation('destination') }}
                >
                  <Popup>
                    <strong>Destination</strong><br />
                    {resolvedDestination.name}
                  </Popup>
                </Marker>
              ) : null}
            </MapContainer>

            <div className="journey-map-legend" aria-label="Map legend">
              <span><i className="legend-origin" /> Origin</span>
              {resolvedStops.length ? <span><i className="legend-stop" /> Itinerary stops</span> : null}
              <span><i className="legend-destination" /> Destination</span>
            </div>

            {tileError ? (
              <p className="journey-map-note" role="status">
                Map tiles could not be loaded. Check your connection and try again.
              </p>
            ) : null}
            {lookupError ? (
              <p className="journey-map-note" role="status">{lookupError}</p>
            ) : null}
            {unresolvedStopCount > 0 ? (
              <p className="journey-map-note" role="status">
                {unresolvedStopCount} itinerary location{unresolvedStopCount === 1 ? '' : 's'} could not be located and {unresolvedStopCount === 1 ? 'was' : 'were'} omitted rather than guessed.
              </p>
            ) : null}
            {selectedStop ? (
              <p className="journey-map-selected" aria-live="polite">
                <strong>{selectedStop.name}</strong>
                {selectedStop.details ? ` — ${selectedStop.details}` : ''}
              </p>
            ) : null}
            <p className="journey-map-note">
              {hasVerifiedRoute
                ? 'Solid line: road geometry from TravelMate’s route service.'
                : 'City-level overview only. This connector is not street-level directions.'}
            </p>
            <p className="journey-map-note">Map data &copy; OpenStreetMap contributors.</p>
            {hasVerifiedRoute && resolvedStops.length > 0 ? (
              <p className="journey-map-note">
                Dashed clay line connects itinerary locations in order; it is not turn-by-turn directions.
              </p>
            ) : null}
          </>
        ) : resolvedLocations ? (
          <div className="journey-map-empty" role="status">
            <strong>Map coordinates unavailable</strong>
            <span>
              We couldn’t resolve verified coordinates for both ends of this journey.
              No route has been drawn.
            </span>
            {lookupError ? <span>{lookupError}</span> : null}
          </div>
        ) : (
          <div className="journey-map-loading" role="status">
            Finding verified locations for your route…
          </div>
        )}
      </div>

      <div className="journey-map-metrics">
        {distance ? <span><small>Distance</small><strong>{distance}</strong></span> : null}
        {duration ? <span><small>Travel time</small><strong>{duration}</strong></span> : null}
        {traffic ? (
          <span className={`traffic-status traffic-${selectedRoute.trafficStatus.toLowerCase()}`}>
            <small>Traffic</small>
            <strong>{traffic}</strong>
          </span>
        ) : null}
        {trafficDelay ? <span><small>Traffic delay</small><strong>{trafficDelay}</strong></span> : null}
        {selectedRoute && !distance && !duration && !traffic ? (
          <span><small>Route details</small><strong>Not provided by route service</strong></span>
        ) : null}
        {routeData?.error ? (
          <span className="journey-route-error" role="status">{routeData.error}</span>
        ) : null}
      </div>
    </section>
  );
}

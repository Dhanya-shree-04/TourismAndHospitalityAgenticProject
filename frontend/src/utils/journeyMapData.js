const isValidCoordinate = (latitude, longitude) => (
  Number.isFinite(latitude) &&
  Number.isFinite(longitude) &&
  latitude >= -90 &&
  latitude <= 90 &&
  longitude >= -180 &&
  longitude <= 180
);

export function readCoordinates(value) {
  if (!value || typeof value !== 'object') {
    return null;
  }

  if (
    Array.isArray(value.coordinates) &&
    value.coordinates.length >= 2 &&
    value.coordinates[0] !== null &&
    value.coordinates[1] !== null &&
    value.coordinates[0] !== '' &&
    value.coordinates[1] !== ''
  ) {
    const [longitude, latitude] = value.coordinates.map(Number);
    if (isValidCoordinate(latitude, longitude)) {
      return [latitude, longitude];
    }
  }

  const position = value.position || value.coordinate;
  if (
    Array.isArray(position) &&
    position.length >= 2 &&
    position[0] !== null &&
    position[1] !== null &&
    position[0] !== '' &&
    position[1] !== ''
  ) {
    const [latitude, longitude] = position.map(Number);
    if (isValidCoordinate(latitude, longitude)) {
      return [latitude, longitude];
    }
  }

  const latitude = Number(
    value.latitude ??
    value.lat ??
    value.position?.lat ??
    value.coordinates?.lat ??
    value.coordinates?.latitude
  );
  const longitude = Number(
    value.longitude ??
    value.lon ??
    value.lng ??
    value.position?.lon ??
    value.position?.lng ??
    value.coordinates?.lon ??
    value.coordinates?.lng ??
    value.coordinates?.longitude
  );

  return isValidCoordinate(latitude, longitude)
    ? [latitude, longitude]
    : null;
}

function readGeometry(value) {
  const geometry = value?.geometry;
  const points = Array.isArray(geometry)
    ? geometry
    : Array.isArray(geometry?.coordinates)
      ? geometry.coordinates.map(([longitude, latitude]) => [latitude, longitude])
      : [];

  return points
    .map((point) => {
      if (Array.isArray(point) && point.length >= 2) {
        const [latitude, longitude] = point.map(Number);
        return isValidCoordinate(latitude, longitude)
          ? [latitude, longitude]
          : null;
      }
      return readCoordinates(point);
    })
    .filter(Boolean);
}

export function extractTrafficRoute(response) {
  const coordinator =
    response?.coordinator_result ||
    response?.specialist_results ||
    {};
  const result =
    coordinator.traffic_route ||
    coordinator.route_traffic ||
    coordinator.route ||
    {};

  const rawRoutes = Array.isArray(result.routes)
    ? result.routes
    : Array.isArray(result.route_options)
      ? result.route_options
      : result.route && typeof result.route === 'object'
        ? [result.route]
        : result.geometry || result.distance_km !== undefined
          ? [result]
          : [];

  const routes = rawRoutes.map((route, index) => ({
    routeNumber: route.route_number ?? route.routeNumber ?? index + 1,
    distanceKm: Number(route.distance_km ?? route.distanceKm),
    travelTimeMinutes: Number(
      route.travel_time_minutes ?? route.travelTimeMinutes
    ),
    trafficDelayMinutes: Number(
      route.traffic_delay_minutes ?? route.trafficDelayMinutes
    ),
    trafficStatus: route.traffic_status ?? route.trafficStatus ?? '',
    geometry: readGeometry(route)
  }));

  return {
    start: result.start || result.origin || null,
    destination: result.destination || result.end || null,
    routes,
    error: result.error || ''
  };
}

const normalizePlace = (value) => String(value ?? '')
  .trim()
  .toLowerCase()
  .replace(/[.,]/g, '')
  .replace(/\s+/g, ' ');

export function routeMatchesLocations(routeData, origin, destination) {
  if (!routeData?.start || !routeData?.destination || !origin || !destination) {
    return false;
  }

  const start = normalizePlace(routeData.start.name);
  const end = normalizePlace(routeData.destination.name);
  const requestedStart = normalizePlace(origin);
  const requestedEnd = normalizePlace(destination);
  if (!start || !end || !requestedStart || !requestedEnd) {
    return false;
  }

  const matches = (left, right) => (
    left === right ||
    left.startsWith(`${right} `) ||
    right.startsWith(`${left} `) ||
    left.includes(right) ||
    right.includes(left)
  );

  return matches(start, requestedStart) && matches(end, requestedEnd);
}

function extractStopName(item) {
  const namedFields = [
    item?.location_name,
    item?.location,
    item?.place,
    item?.attraction,
    item?.attraction_name,
    item?.stop
  ];

  for (const field of namedFields) {
    const value = typeof field === 'string'
      ? field
      : field?.name || field?.label;
    if (value?.trim()) {
      return value.trim();
    }
  }

  if (readCoordinates(item)) {
    return item.name || item.title || item.label || '';
  }

  return '';
}

export function getItineraryLocations(itinerary) {
  if (!Array.isArray(itinerary)) {
    return [];
  }

  return itinerary
    .map((item, index) => {
      if (typeof item === 'string') {
        const text = item
          .replace(/^day\s*\d+\s*[-–:]?\s*/i, '')
          .trim();
        const visitedPlace = text.match(
          /\b(?:visit|explore|stop at|arrive at|travel to)\s+([^.;,\n]+)/i
        );
        const location = visitedPlace?.[1]?.trim() ||
          (text.length <= 48 && !/\b(check.?in|free time|return journey|local sightseeing)\b/i.test(text)
            ? text
            : '');
        if (/^(arrival|arrive|departure|depart|hotel|travel from|local|selected|popular|nearby|explore the|free time|return journey)\b/i.test(location || '') ||
          /^the\s+(hills|area|region|surroundings|town|city|places)\b/i.test(location || '')) {
          return null;
        }

        return location
          ? { id: `stop-${index}`, name: location, details: '' }
          : null;
      }

      if (!item || typeof item !== 'object') {
        return null;
      }

      const name = extractStopName(item);
      return name
        ? {
            id: `stop-${index}`,
            name,
            details: item.description || item.details || item.summary || '',
            coordinates: readCoordinates(item)
          }
        : null;
    })
    .filter(Boolean)
    .filter((stop, index, allStops) => (
      allStops.findIndex(
        (candidate) => normalizePlace(candidate.name) === normalizePlace(stop.name)
      ) === index
    ));
}

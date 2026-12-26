const geocodeCache = new Map();
let lastRequestAt = 0;

const normalizeQuery = (value) => String(value ?? '')
  .trim()
  .toLowerCase()
  .replace(/\s+/g, ' ');

function readCachedLocation(query) {
  const memoryValue = geocodeCache.get(query);
  if (memoryValue) {
    return memoryValue;
  }

  try {
    const stored = window.sessionStorage.getItem(`travelmate-geocode:${query}`);
    if (stored) {
      const coordinates = JSON.parse(stored);
      geocodeCache.set(query, coordinates);
      return coordinates;
    }
  } catch {
    return null;
  }

  return null;
}

function waitForRateLimit(signal) {
  const wait = Math.max(0, 1100 - (Date.now() - lastRequestAt));
  if (!wait) {
    return Promise.resolve();
  }

  return new Promise((resolve, reject) => {
    const timer = window.setTimeout(resolve, wait);
    signal?.addEventListener('abort', () => {
      window.clearTimeout(timer);
      reject(new DOMException('Location lookup was cancelled.', 'AbortError'));
    }, { once: true });
  });
}

export async function geocodePlace(place, signal) {
  const query = normalizeQuery(place);
  if (!query) {
    return null;
  }

  const cached = readCachedLocation(query);
  if (cached) {
    return cached;
  }

  await waitForRateLimit(signal);
  if (signal?.aborted) {
    throw new DOMException('Location lookup was cancelled.', 'AbortError');
  }

  lastRequestAt = Date.now();
  const parameters = new URLSearchParams({
    q: place.trim(),
    format: 'jsonv2',
    limit: '1',
    addressdetails: '0'
  });
  const response = await fetch(
    `https://nominatim.openstreetmap.org/search?${parameters}`,
    {
      signal,
      headers: { Accept: 'application/json' }
    }
  );

  if (response.status === 429) {
    throw new Error('Location lookup is busy. Please try again in a moment.');
  }
  if (!response.ok) {
    throw new Error('Location lookup is temporarily unavailable.');
  }

  const [match] = await response.json();
  if (!match) {
    return null;
  }

  const latitude = Number(match.lat);
  const longitude = Number(match.lon);
  if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) {
    return null;
  }

  const coordinates = [latitude, longitude];
  geocodeCache.set(query, coordinates);
  try {
    window.sessionStorage.setItem(
      `travelmate-geocode:${query}`,
      JSON.stringify(coordinates)
    );
  } catch {
    // Keep the in-memory result when browser storage is unavailable.
  }

  return coordinates;
}

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

async function requestApi(path, options = {}) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options.headers
    }
  });
  const result = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = result?.detail;
    const message = typeof detail === 'string'
      ? detail
      : detail?.message || result?.message || 'The travel service could not complete this request.';
    throw new Error(message);
  }
  return result;
}

const postJson = (path, payload) => requestApi(path, {
  method: 'POST',
  body: JSON.stringify(payload)
});

export async function generateTripPlan(tripData) {
  const payload = {
    from: tripData?.from ?? '',
    destination: tripData?.destination ?? '',
    travelDate: tripData?.travelDate ?? '',
    duration: tripData?.duration ?? 0,
    travelers: tripData?.travelers ?? 0,
    budget: tripData?.budget ?? 0,
    preferences: tripData?.preferences ?? '',
    transport: tripData?.transport ?? '',
    hotel: tripData?.hotel ?? '',
    specialRequirements: tripData?.specialRequirements ?? ''
  };

  const response = await fetch(`${API_BASE_URL}/api/trip/plan`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify(payload)
  });

  const result = await response.json().catch(() => ({}));

  if (!response.ok) {
    const detail = result?.detail ?? {};
    const message = typeof detail === 'string' ? detail : detail.message || 'Travel planning service is temporarily rate limited. Please try again later.';

    if (response.status === 429) {
      throw new Error('Travel planning service is temporarily rate limited. Please try again later.');
    }

    throw new Error(message === 'Trip details are incomplete.'
      ? 'TravelMate AI backend is unavailable. Please start the backend server and try again.'
      : message);
  }

  return result;
}

export async function selectTripPlan(payload) {
  const response = await fetch(`${API_BASE_URL}/api/trip/select-plan`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify(payload)
  });

  const result = await response.json().catch(() => ({}));

  if (!response.ok) {
    const detail = result?.detail ?? {};
    const message = typeof detail === 'string'
      ? detail
      : detail.message || 'Unable to select this travel plan. Please try again.';

    if (message.toLowerCase().includes('unavailable') || message.toLowerCase().includes('invalid') || message.toLowerCase().includes('not found')) {
      throw new Error('This plan is currently unavailable.');
    }

    throw new Error('Unable to select this travel plan. Please try again.');
  }

  return result;
}

export const getTrip = (tripId) => requestApi(`/api/trip/${encodeURIComponent(tripId)}`);

export const getTripHotels = (tripId) => requestApi(
  `/api/trip/${encodeURIComponent(tripId)}/hotels`
);

export const selectTripHotel = (payload) => postJson('/api/trip/hotel/select', payload);

export const getTripTransportOptions = (tripId) => requestApi(
  `/api/trip/${encodeURIComponent(tripId)}/transport`
);

export const selectTripTransport = (payload) => postJson('/api/trip/transport/select', payload);

export const checkTripAvailability = (tripId) => postJson('/api/trip/availability', { trip_id: tripId });

export const prepareTripBooking = (tripId) => postJson('/api/trip/booking', { trip_id: tripId });

export const payForTrip = (tripId, paymentMethod) => postJson('/api/trip/payment', {
  trip_id: tripId,
  payment_method: paymentMethod
});

export const getTripConfirmation = (tripId) => requestApi(
  `/api/trip/${encodeURIComponent(tripId)}/confirmation`
);

export const replanTrip = (payload) => postJson('/api/trip/replan', payload);

export const createEmergency = (payload) => postJson('/api/emergency', payload);

export const translateText = (payload) => postJson('/api/voice/translate', payload);

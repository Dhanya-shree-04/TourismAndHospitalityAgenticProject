import { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Header from '../components/Header';
import { mockHotels } from '../data/mockHotels';
import { mockPlans } from '../data/mockPlans';
import { getSelectedPlanObject, readGeneratedPlanResponse } from '../utils/planData';
import { getHotelImage } from '../utils/travelImages';
import { getTripHotels, selectTripHotel } from '../services/api';

const formatCurrency = (value) => `₹${Number(value).toLocaleString('en-IN')}`;

function getSelectedPlanFromStorage() {
  try {
    const savedPlanObject = getSelectedPlanObject();
    if (savedPlanObject && savedPlanObject.id) {
      return savedPlanObject;
    }

    const savedPlanId = localStorage.getItem('travelmate-selected-plan');
    if (savedPlanId) {
      return mockPlans.find((plan) => plan.id === savedPlanId) ?? mockPlans[0];
    }
  } catch {
    // no-op in restricted browser contexts
  }

  return mockPlans[0];
}

export default function HotelSelectionPage() {
  const navigate = useNavigate();
  const selectedPlan = useMemo(() => getSelectedPlanFromStorage(), []);
  const tripId = readGeneratedPlanResponse()?.trip_id;
  const [hotels, setHotels] = useState(() => (tripId ? [] : mockHotels));
  const [selectedHotelId, setSelectedHotelId] = useState(() => {
    try {
      const saved = JSON.parse(localStorage.getItem('travelmate-hotel-selection') || 'null');
      return saved?.hotelId || null;
    } catch {
      return null;
    }
  });
  const [selectedRoom, setSelectedRoom] = useState('');
  const [showRoomSelection, setShowRoomSelection] = useState(false);
  const [hotelError, setHotelError] = useState('');
  const [isSaving, setIsSaving] = useState(false);

  useEffect(() => {
    if (!tripId) {
      return;
    }

    getTripHotels(tripId).then(({ hotels: backendHotels }) => {
      setHotels(backendHotels.map((hotel, index) => ({
        ...hotel,
        id: hotel.name || `hotel-${index}`,
        name: hotel.name,
        description: hotel.description || '',
        pricePerNight: Number(hotel.price_per_night) || 0,
        rating: hotel.rating ?? 'Not rated',
        availableRooms: Number(hotel.available_rooms) || 0,
        roomTypes: (hotel.room_types || []).map((room) => ({
          name: typeof room === 'string' ? room : room.name,
          description: typeof room === 'string' ? 'Room type provided by hotel agent.' : room.description || ''
        }))
      })));
    }).catch((error) => setHotelError(error.message));
  }, [tripId]);

  const tripNights = Math.max(1, Number.parseInt(selectedPlan.tripDuration, 10) || 1);
  const requiredRooms = Math.max(1, Math.ceil(selectedPlan.travelers / 2));

  const selectedHotel = hotels.find((hotel) => hotel.id === selectedHotelId) ?? null;

  useEffect(() => {
    if (!selectedHotel) {
      setSelectedRoom('');
      setShowRoomSelection(false);
      return;
    }

    const roomNames = selectedHotel.roomTypes.map((room) => room.name);
    if (!roomNames.includes(selectedRoom)) {
      setSelectedRoom('');
    }
  }, [selectedHotel, selectedRoom]);

  const hotelTotal = selectedHotel ? selectedHotel.pricePerNight * requiredRooms * tripNights : 0;

  const handleContinueToTransport = async () => {
    if (!selectedHotel || !selectedRoom) {
      return;
    }

    setIsSaving(true);
    setHotelError('');
    try {
      if (tripId) {
        await selectTripHotel({
          trip_id: tripId,
          hotel_name: selectedHotel.name,
          room_name: selectedRoom
        });
      }
    } catch (error) {
      setHotelError(error.message);
      setIsSaving(false);
      return;
    }

    const selectionState = {
      planId: selectedPlan.id,
      hotelId: selectedHotel.id,
      hotelName: selectedHotel.name,
      location: selectedHotel.location || selectedHotel.address || selectedHotel.city || '',
      description: selectedHotel.description,
      pricePerNight: selectedHotel.pricePerNight,
      rating: selectedHotel.rating,
      availableRooms: selectedHotel.availableRooms,
      roomTypes: selectedHotel.roomTypes,
      roomName: selectedRoom,
      requiredRooms,
      hotelTotal,
      tripNights
    };

    try {
      localStorage.setItem('travelmate-hotel-selection', JSON.stringify(selectionState));
    } catch {
      // no-op in restricted browser contexts
    }

    navigate('/transport-selection');
    setIsSaving(false);
  };

  return (
    <div className="hotel-selection-page">
      <div className="plan-details-shell">
        <Header
          title="Choose Your Stay"
          subtitle="Select a hotel for your trip."
          showBack
          backLabel="← Back to Plans"
          onBack={() => navigate('/plans')}
        />

        {hotelError ? <div className="warning-banner">{hotelError}</div> : null}

        <div className="selection-summary-card">
          <div className="summary-block">
            <span>Selected Plan</span>
            <strong>{selectedPlan.name}</strong>
          </div>
          <div className="summary-block">
            <span>Destination</span>
            <strong>{selectedPlan.destination}</strong>
          </div>
          <div className="summary-block">
            <span>Travelers</span>
            <strong>{selectedPlan.travelers}</strong>
          </div>
          <div className="summary-block">
            <span>Duration</span>
            <strong>{selectedPlan.tripDuration}</strong>
          </div>
        </div>

        {hotels.length === 0 && !hotelError ? (
          <div className="empty-state">No stay options have been returned for this trip yet.</div>
        ) : null}

        <div className="hotel-selection-layout">
          <div className="hotel-list-column">
            <div className="section-head">
              <span className="section-kicker">{tripId ? 'Stays returned for your trip' : 'A few places to stay'}</span>
              <h3>Find a place to land</h3>
            </div>
            <div className="hotel-grid">
              {hotels.map((hotel, index) => {
                const isSelected = selectedHotelId === hotel.id;

                return (
                  <article key={hotel.id} className={`hotel-card ${isSelected ? 'selected' : ''}`}>
                    <div className="hotel-card-image">
                      <img src={hotel.image || hotel.image_url || hotel.photo || getHotelImage(index)} alt={`${hotel.name} accommodation`} loading="lazy" />
                    </div>

                    <div className="hotel-card-body">
                      <div className="hotel-header-row">
                        <h3>{hotel.name}</h3>
                        {isSelected ? <span className="selection-badge" aria-label="Selected">Selected</span> : null}
                      </div>

                      <p>{hotel.description}</p>

                      <div className="hotel-meta-row">
                        <span>{hotel.rating === 'Not rated' ? 'Rating not provided' : `Rating ${hotel.rating}`}</span>
                        <span>{formatCurrency(hotel.pricePerNight)} / night</span>
                      </div>

                      <div className="hotel-meta-row subtle">
                        <span>{hotel.availableRooms} rooms available</span>
                        {hotel.location || hotel.address ? <span>{hotel.location || hotel.address}</span> : null}
                      </div>

                      {Array.isArray(hotel.amenities) && hotel.amenities.length ? (
                        <div className="hotel-amenities">
                          {hotel.amenities.slice(0, 3).map((amenity) => (
                            <span key={typeof amenity === 'string' ? amenity : amenity.name}>
                              {typeof amenity === 'string' ? amenity : amenity.name}
                            </span>
                          ))}
                        </div>
                      ) : null}

                      <div className="hotel-room-list">
                        {hotel.roomTypes.map((room) => (
                          <span key={room.name}>{room.name}</span>
                        ))}
                      </div>

                      <button
                        type="button"
                        className={`secondary-btn hotel-button ${isSelected ? 'selected' : ''}`}
                        onClick={() => {
                          setSelectedHotelId(hotel.id);
                          setShowRoomSelection(false);
                        }}
                      >
                        {isSelected ? 'Selected stay' : 'Select stay'}
                      </button>
                    </div>
                  </article>
                );
              })}
            </div>
          </div>

          <aside className="hotel-spotlight" aria-live="polite">
            {selectedHotel ? (
              <>
                <img
                  className="hotel-spotlight-image"
                  src={selectedHotel.image || selectedHotel.image_url || selectedHotel.photo || getHotelImage(hotels.findIndex((hotel) => hotel.id === selectedHotel.id))}
                  alt={`${selectedHotel.name} accommodation`}
                />
                <div className="hotel-spotlight-copy">
                  <span className="section-kicker">Your selected stay</span>
                  <h3>{selectedHotel.name}</h3>
                  <p>{selectedHotel.description}</p>
                  <div className="hotel-spotlight-price">
                    <strong>{formatCurrency(selectedHotel.pricePerNight)}</strong><span>per night</span>
                  </div>
                  <div className="hotel-spotlight-facts">
                    <span>{selectedHotel.availableRooms} rooms listed</span>
                    {selectedHotel.location || selectedHotel.address ? <span>{selectedHotel.location || selectedHotel.address}</span> : null}
                  </div>
                  <button type="button" className="primary-btn" onClick={() => setShowRoomSelection(true)}>
                    Choose a room
                  </button>
                </div>
              </>
            ) : (
              <div className="hotel-spotlight-empty">
                <span className="section-kicker">Your stay</span>
                <h3>Choose a place to land.</h3>
                <p>Select an available stay to see its details and room options here.</p>
              </div>
            )}
          </aside>
        </div>

        {selectedHotel && showRoomSelection ? (
          <section className="room-selection-panel">
            <div className="section-head">
              <span className="section-kicker">Room Selection</span>
              <h3>Choose Your Room</h3>
            </div>

            <div className="traveler-summary">
              {selectedPlan.travelers} travelers • {requiredRooms} rooms required
            </div>

            <div className="room-option-list">
              {selectedHotel.roomTypes.map((room) => (
                <label key={room.name} className={`room-option ${selectedRoom === room.name ? 'selected' : ''}`}>
                  <input
                    type="radio"
                    name="selected-room"
                    value={room.name}
                    checked={selectedRoom === room.name}
                    onChange={() => setSelectedRoom(room.name)}
                  />
                  <div className="room-option-copy">
                    <strong>{room.name}</strong>
                    <span>{room.description}</span>
                  </div>
                </label>
              ))}
            </div>

            <div className="hotel-selection-summary">
              <div className="summary-line">
                <span>Selected Hotel:</span>
                <strong>{selectedHotel.name}</strong>
              </div>
              <div className="summary-line">
                <span>Selected Room:</span>
                <strong>{selectedRoom || 'Not selected'}</strong>
              </div>
              <div className="summary-line">
                <span>Required Rooms:</span>
                <strong>{requiredRooms}</strong>
              </div>
              <div className="summary-line">
                <span>Duration:</span>
                <strong>{tripNights} nights</strong>
              </div>
              <div className="summary-line">
                <span>Hotel Cost:</span>
                <strong>{formatCurrency(selectedHotel.pricePerNight)} × {requiredRooms} rooms × {tripNights} nights</strong>
              </div>
              <div className="summary-line total">
                <span>Estimated Hotel Total:</span>
                <strong>{formatCurrency(hotelTotal)}</strong>
              </div>
            </div>

            <button
              type="button"
              className="primary-btn continue-button"
              disabled={!selectedRoom}
              onClick={handleContinueToTransport}
            >
              {isSaving ? 'Saving hotel selection...' : 'Continue to Transport'}
            </button>
          </section>
        ) : null}
      </div>
    </div>
  );
}

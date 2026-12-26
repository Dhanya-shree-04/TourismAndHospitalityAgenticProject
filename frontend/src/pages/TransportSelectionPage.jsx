import { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import AsyncJourneyMap from '../components/AsyncJourneyMap';
import Header from '../components/Header';
import { mockPlans } from '../data/mockPlans';
import { mockTransport } from '../data/mockTransport';
import { getSelectedPlanObject, readGeneratedPlanResponse } from '../utils/planData';
import { getTripTransportOptions, selectTripTransport } from '../services/api';
import { extractTrafficRoute, routeMatchesLocations } from '../utils/journeyMapData';

const seatLayout = [
  ['A1', 'A2', 'B1', 'B2'],
  ['A3', 'A4', 'B3', 'B4'],
  ['A5', 'A6', 'B5', 'B6'],
  ['A7', 'A8', 'B7', 'B8']
];

const formatCurrency = (value) => `₹${Number(value).toLocaleString('en-IN')}`;

function readStorageJson(key, fallbackValue) {
  try {
    const value = localStorage.getItem(key);
    return value ? JSON.parse(value) : fallbackValue;
  } catch {
    return fallbackValue;
  }
}

function getSelectedPlanFromStorage() {
  try {
    const savedPlan = getSelectedPlanObject();
    if (savedPlan?.id) {
      return savedPlan;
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

function getHotelSelectionFromStorage() {
  return readStorageJson('travelmate-hotel-selection', {
    hotelName: 'Poovar Island Resort',
    roomName: 'Standard Room',
    requiredRooms: 2,
    hotelTotal: 28800
  });
}

function getSavedTransportSelection() {
  return readStorageJson('travelmate-transport-selection', null);
}

export default function TransportSelectionPage() {
  const navigate = useNavigate();
  const selectedPlan = useMemo(() => getSelectedPlanFromStorage(), []);
  const tripId = readGeneratedPlanResponse()?.trip_id;
  const [transports, setTransports] = useState(() => (tripId ? [] : mockTransport));
  const [selectionError, setSelectionError] = useState('');
  const [isSaving, setIsSaving] = useState(false);
  const hotelSelection = useMemo(() => getHotelSelectionFromStorage(), []);
  const savedTransportSelection = useMemo(() => getSavedTransportSelection(), []);

  const [selectedTransportId, setSelectedTransportId] = useState(
    savedTransportSelection?.transportId ?? null
  );
  const [selectedSeats, setSelectedSeats] = useState(savedTransportSelection?.selectedSeats ?? []);

  useEffect(() => {
    if (!tripId) {
      return;
    }

    getTripTransportOptions(tripId).then(({ options }) => {
      setTransports(options.map((option, index) => ({
        id: option.name || `transport-${index}`,
        name: option.name,
        type: option.transport_type,
        icon: option.transport_type,
        from: option.from,
        to: option.to,
        departure: option.departure,
        arrival: option.arrival,
        duration: option.duration,
        pricePerPerson: Number(option.price) || 0,
        availableSeats: Number(option.seats) || 0
      })));
    }).catch((error) => setSelectionError(error.message));
  }, [tripId]);

  const travelerCount = Number(selectedPlan.travelers) || 1;
  const requiredSeats = travelerCount;
  const hotelTotal = Number(hotelSelection.hotelTotal) || 0;
  const selectedHotelName = hotelSelection.hotelName || 'Poovar Island Resort';
  const selectedRoomName = hotelSelection.roomName || 'Standard Room';
  const roomCount = Number(hotelSelection.requiredRooms) || 1;

  const selectedTransport = transports.find((option) => option.id === selectedTransportId) ?? null;
  const routeDetails = extractTrafficRoute(readGeneratedPlanResponse());
  const selectedOrigin = selectedTransport?.from || selectedPlan.from;
  const selectedDestination = selectedTransport?.to || selectedPlan.destination;
  const selectedRouteDetails = /\b(car|drive|driving)\b/i.test(selectedTransport?.type || '') &&
    routeMatchesLocations(
    routeDetails,
    selectedOrigin,
    selectedDestination
  )
    ? routeDetails
    : null;
  const transportTotal = selectedTransport ? selectedTransport.pricePerPerson * travelerCount : 0;
  const currentTotal = hotelTotal + transportTotal;
  const isSeatSelectionComplete = selectedSeats.length === requiredSeats;

  const handleTransportSelect = (transportId) => {
    const transport = transports.find((option) => option.id === transportId);
    if (!transport || transport.availableSeats < travelerCount) {
      return;
    }

    setSelectedTransportId(transport.id);
    setSelectedSeats([]);
  };

  const handleSeatToggle = (seatName) => {
    if (!selectedTransport) {
      return;
    }

    if (selectedSeats.includes(seatName)) {
      setSelectedSeats((previousSeats) => previousSeats.filter((seat) => seat !== seatName));
      return;
    }

    if (selectedSeats.length >= requiredSeats) {
      return;
    }

    setSelectedSeats((previousSeats) => [...previousSeats, seatName]);
  };

  const handleContinueToAvailability = async () => {
    if (!selectedTransport || !isSeatSelectionComplete) {
      return;
    }

    setIsSaving(true);
    setSelectionError('');
    try {
      if (tripId) {
        await selectTripTransport({
          trip_id: tripId,
          transport_name: selectedTransport.name,
          seats: selectedSeats
        });
      }
    } catch (error) {
      setSelectionError(error.message);
      setIsSaving(false);
      return;
    }

    const bookingState = {
      planId: selectedPlan.id,
      planName: selectedPlan.name,
      hotelName: selectedHotelName,
      roomName: selectedRoomName,
      roomCount,
      transportId: selectedTransport.id,
      transportName: selectedTransport.name,
      type: selectedTransport.type,
      from: selectedTransport.from,
      to: selectedTransport.to,
      departure: selectedTransport.departure,
      arrival: selectedTransport.arrival,
      duration: selectedTransport.duration,
      pricePerPerson: selectedTransport.pricePerPerson,
      availableSeats: selectedTransport.availableSeats,
      selectedSeats,
      requiredSeats,
      hotelTotal,
      transportTotal,
      currentTotal,
      travelers: travelerCount,
      tripSummary: {
        selectedPlan: selectedPlan.name,
        from: selectedPlan.from,
        destination: selectedPlan.destination,
        travelDate: selectedPlan.travelDate,
        travelers: travelerCount
      }
    };

    localStorage.setItem('travelmate-transport-selection', JSON.stringify(bookingState));
    navigate('/availability');
    setIsSaving(false);
  };

  return (
    <div className="transport-selection-page">
      <div className="plan-details-shell">
        <Header
          title="Transport + Seat Selection"
          showBack
          backLabel="← Back to Hotel Selection"
          onBack={() => navigate('/hotel-selection')}
        />

        {selectionError ? <div className="warning-banner">{selectionError}</div> : null}

        <div className="transport-layout">
          <div className="summary-banner">
            <div className="summary-block">
              <span>Selected Plan</span>
              <strong>{selectedPlan.name}</strong>
            </div>
            <div className="summary-block">
              <span>From</span>
              <strong>{selectedPlan.from}</strong>
            </div>
            <div className="summary-block">
              <span>Destination</span>
              <strong>{selectedPlan.destination}</strong>
            </div>
            <div className="summary-block">
              <span>Travel Date</span>
              <strong>{selectedPlan.travelDate}</strong>
            </div>
            <div className="summary-block">
              <span>Travelers</span>
              <strong>{travelerCount}</strong>
            </div>

            <div className="summary-block">
              <span>Selected Hotel</span>
              <strong>{selectedHotelName}</strong>
            </div>
            <div className="summary-block">
              <span>Selected Room</span>
              <strong>{selectedRoomName}</strong>
            </div>
            <div className="summary-block">
              <span>Required Rooms</span>
              <strong>{roomCount}</strong>
            </div>
            <div className="summary-block">
              <span>Transport</span>
              <strong>{selectedTransport ? selectedTransport.name : 'Not chosen'}</strong>
            </div>
            <div className="summary-block">
              <span>Seats</span>
              <strong>{selectedSeats.length ? selectedSeats.join(', ') : 'Not chosen'}</strong>
            </div>
          </div>

          <div className="transport-route-workspace">
            <section className="adjust-seat-panel transport-options-panel">
              <div className="section-head">
                <span className="section-kicker">Timetable · {transports.length} option{transports.length === 1 ? '' : 's'}</span>
                <h3>Choose your way there</h3>
              </div>

              <div className="transport-grid">
                {transports.map((transport) => {
                  const isSelected = selectedTransportId === transport.id;
                  const notEnoughSeats = transport.availableSeats < travelerCount;

                  return (
                    <article
                      key={transport.id}
                      className={`transport-card ${isSelected ? 'selected' : ''} ${notEnoughSeats ? 'unavailable' : ''}`}
                    >
                      <div className="transport-top">
                        <span className="transport-type-tag">{transport.type}</span>
                        {notEnoughSeats ? <span className="transport-seat-status">Not enough seats</span> : null}
                      </div>

                      <h3>{transport.name}</h3>
                      <div className="transport-route">{transport.from} → {transport.to}</div>

                      <div className="transport-meta">
                        <div className="transport-meta-row">
                          <span>Departure</span>
                          <strong>{transport.departure}</strong>
                        </div>
                        <div className="transport-meta-row">
                          <span>Arrival</span>
                          <strong>{transport.arrival}</strong>
                        </div>
                        <div className="transport-meta-row">
                          <span>Duration</span>
                          <strong>{transport.duration}</strong>
                        </div>
                        <div className="transport-meta-row">
                          <span>Fare</span>
                          <strong>{formatCurrency(transport.pricePerPerson)} / person</strong>
                        </div>
                        <div className="transport-meta-row">
                          <span>Seats available</span>
                          <strong>{transport.availableSeats}</strong>
                        </div>
                      </div>

                      <button
                        type="button"
                        className={isSelected ? 'primary-btn' : 'secondary-btn'}
                        onClick={() => handleTransportSelect(transport.id)}
                        disabled={notEnoughSeats}
                      >
                        {notEnoughSeats ? 'Not enough seats' : isSelected ? 'Selected' : 'Select'}
                      </button>
                    </article>
                  );
                })}
              </div>
            </section>

            <section className="transport-journey-section">
              <div className="section-head">
                <span className="section-kicker">The route</span>
                <h3>{selectedOrigin} <span aria-hidden="true">→</span> {selectedDestination}</h3>
              </div>
              <div className="transport-journey-layout">
                <AsyncJourneyMap
                  origin={selectedOrigin}
                  destination={selectedDestination}
                  routeData={selectedRouteDetails}
                  compact
                />
                <aside className="transport-journey-details" aria-label="Selected transport times">
                  <div><span>Origin</span><strong>{selectedOrigin || 'Not provided'}</strong></div>
                  <div><span>Destination</span><strong>{selectedDestination || 'Not provided'}</strong></div>
                  <div><span>Departure</span><strong>{selectedTransport?.departure || 'Not provided'}</strong></div>
                  <div><span>Arrival</span><strong>{selectedTransport?.arrival || 'Not provided'}</strong></div>
                  <div><span>Duration</span><strong>{selectedTransport?.duration || 'Not provided'}</strong></div>
                </aside>
              </div>
            </section>
          </div>

          {selectedTransport ? (
            <>
              <section className="adjust-seat-panel">
                <div className="section-head">
                  <span className="section-kicker">Seat Selection</span>
                  <h3>Select Your Seats</h3>
                </div>

                <div className="traveler-summary">
                  Travelers: {travelerCount} &nbsp;•&nbsp; Required Seats: {requiredSeats} &nbsp;•&nbsp; Available Seats: {selectedTransport.availableSeats}
                </div>

                <div className="seat-layout">
                  {seatLayout.map((row) => (
                    <div className="seat-row" key={row.join('-')}>
                      {row.map((seat) => {
                        const isSelected = selectedSeats.includes(seat);
                        const reachedLimit = selectedSeats.length >= requiredSeats && !isSelected;

                        return (
                          <button
                            key={seat}
                            type="button"
                            className={`seat-button ${isSelected ? 'selected' : ''}`}
                            onClick={() => handleSeatToggle(seat)}
                            disabled={reachedLimit}
                          >
                            {seat}
                          </button>
                        );
                      })}
                    </div>
                  ))}
                </div>

                <div className="seat-selection-status">
                  <span>
                    {selectedSeats.length} of {requiredSeats} seats selected
                  </span>
                  <span>{isSeatSelectionComplete ? 'Ready to continue' : 'Select more seats'}</span>
                </div>
              </section>

              <section className="booking-summary-card">
                <div className="section-head">
                  <span className="section-kicker">Booking Summary</span>
                  <h3>Trip totals</h3>
                </div>

                <div className="booking-row">
                  <span>Selected Hotel:</span>
                  <strong>{selectedHotelName}</strong>
                </div>
                <div className="booking-row">
                  <span>Room:</span>
                  <strong>{selectedRoomName}</strong>
                </div>
                <div className="booking-row">
                  <span>Rooms:</span>
                  <strong>{roomCount}</strong>
                </div>
                <div className="booking-row">
                  <span>Transport:</span>
                  <strong>{selectedTransport.name}</strong>
                </div>
                <div className="booking-row">
                  <span>Seats:</span>
                  <strong>{selectedSeats.join(', ') || 'Not selected'}</strong>
                </div>
                <div className="booking-row">
                  <span>Hotel Total:</span>
                  <strong>{formatCurrency(hotelTotal)}</strong>
                </div>
                <div className="booking-row">
                  <span>Transport Total:</span>
                  <strong>{formatCurrency(transportTotal)}</strong>
                </div>
                <div className="booking-row total">
                  <span>Current Total:</span>
                  <strong>{formatCurrency(currentTotal)}</strong>
                </div>

                <div className="transport-action-row">
                  <button
                    type="button"
                    className="primary-btn"
                    disabled={!isSeatSelectionComplete}
                    onClick={handleContinueToAvailability}
                  >
                    {isSaving ? 'Saving transport selection...' : 'Continue to Availability'}
                  </button>
                </div>
              </section>
            </>
          ) : null}
        </div>
      </div>
    </div>
  );
}

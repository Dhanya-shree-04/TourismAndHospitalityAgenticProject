import { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Header from '../components/Header';
import { mockHotels } from '../data/mockHotels';
import { mockPlans } from '../data/mockPlans';
import { mockTransport } from '../data/mockTransport';
import { getSelectedPlanObject, readGeneratedPlanResponse } from '../utils/planData';

const formatCurrency = (value) => `₹${Number(value).toLocaleString('en-IN')}`;

function readStorageJson(key, fallback) {
  try {
    const raw = localStorage.getItem(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch {
    return fallback;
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

export default function AvailabilityPage() {
  const navigate = useNavigate();
  const selectedPlan = useMemo(() => getSelectedPlanFromStorage(), []);
  const tripId = readGeneratedPlanResponse()?.trip_id;
  const hotelSelection = useMemo(
    () => readStorageJson('travelmate-hotel-selection', tripId ? {} : {
      hotelName: 'Poovar Island Resort',
      roomName: 'Standard Room',
      requiredRooms: 2,
      hotelTotal: 28800
    }),
    [tripId]
  );
  const transportSelection = useMemo(
    () => readStorageJson('travelmate-transport-selection', tripId ? {} : {
      transportId: 'intercity-express',
      transportName: 'Intercity Express',
      selectedSeats: ['A1', 'A2', 'B1', 'B2'],
      requiredSeats: 4,
      hotelTotal: 28800,
      transportTotal: 2600,
      currentTotal: 31400,
      travelers: 4
    }),
    [tripId]
  );

  const requiredRooms = Number(hotelSelection.requiredRooms) || 1;
  const fallbackHotel = mockHotels.find((hotel) => hotel.name === hotelSelection.hotelName) ?? null;
  const selectedHotel = hotelSelection.pricePerNight !== undefined
    ? { ...fallbackHotel, ...hotelSelection, name: hotelSelection.hotelName }
    : fallbackHotel;
  const roomAvailable = selectedHotel ? selectedHotel.availableRooms >= requiredRooms : false;
  const hotelAvailable = selectedHotel ? selectedHotel.availableRooms >= requiredRooms : false;

  const fallbackTransport = mockTransport.find(
    (option) => option.id === transportSelection.transportId
      || option.name === transportSelection.transportName
  ) ?? (tripId ? null : mockTransport[0]);
  const selectedTransport = transportSelection.pricePerPerson !== undefined
    ? {
        ...fallbackTransport,
        ...transportSelection,
        name: transportSelection.transportName,
        pricePerPerson: Number(transportSelection.pricePerPerson),
        availableSeats: Number(transportSelection.availableSeats)
      }
    : fallbackTransport;
  const selectedSeats = Array.isArray(transportSelection.selectedSeats)
    ? transportSelection.selectedSeats
    : [];
  const requiredSeats = Number(transportSelection.requiredSeats) || selectedSeats.length || 1;
  const transportAvailable = selectedTransport
    ? selectedTransport.availableSeats >= requiredSeats
    : false;
  const seatAvailable = selectedSeats.length === requiredSeats && selectedTransport
    ? selectedTransport.availableSeats >= requiredSeats
    : false;

  const allAvailable = Boolean(selectedHotel && selectedTransport && hotelAvailable && roomAvailable && transportAvailable && seatAvailable);
  const hotelIssue = selectedHotel
    ? `Only ${selectedHotel.availableRooms} room${selectedHotel.availableRooms === 1 ? '' : 's'} are available, but ${requiredRooms} room${requiredRooms === 1 ? '' : 's'} are required.`
    : 'Hotel availability issue.';

  const issueMessage = !hotelAvailable
    ? hotelIssue
    : !roomAvailable
      ? `Selected room "${hotelSelection.roomName}" is not available in the required quantity.`
      : !transportAvailable
      ? selectedTransport
        ? `Only ${selectedTransport.availableSeats} seats are available on ${selectedTransport.name}, but ${requiredSeats} are required.`
        : 'Select a transport option before checking availability.'
        : !seatAvailable
          ? `Only ${selectedSeats.length} seat${selectedSeats.length === 1 ? '' : 's'} are selected, but ${requiredSeats} are required.`
          : 'Your selected hotel, room, transport and seats are available.';

  const [stepIndex, setStepIndex] = useState(0);
  const steps = [
    { label: 'Checking hotel availability...', success: hotelAvailable },
    { label: 'Checking room availability...', success: roomAvailable },
    { label: 'Checking transport availability...', success: transportAvailable },
    { label: 'Checking seat availability...', success: seatAvailable }
  ];

  useEffect(() => {
    if (stepIndex >= steps.length) {
      return;
    }

    const timeoutId = window.setTimeout(() => {
      setStepIndex((previousStep) => previousStep + 1);
    }, 600);

    return () => window.clearTimeout(timeoutId);
  }, [stepIndex, steps.length]);

  const currentStatusText = stepIndex >= steps.length
    ? (allAvailable ? 'All selected services are available' : 'Availability issue')
    : steps[stepIndex].label;

  const handleContinue = () => {
    if (!allAvailable) {
      return;
    }

    const bookingPayload = {
      planName: selectedPlan.name,
      hotelName: hotelSelection.hotelName,
      roomName: hotelSelection.roomName,
      requiredRooms,
      transportName: selectedTransport.name,
      selectedSeats,
      requiredSeats,
      hotelTotal: Number(hotelSelection.hotelTotal) || 28800,
      transportTotal: Number(transportSelection.transportTotal) || 2600,
      currentTotal: Number(transportSelection.currentTotal) || 31400,
      travelers: Number(transportSelection.travelers) || selectedPlan.travelers
    };

    localStorage.setItem('travelmate-booking-summary', JSON.stringify(bookingPayload));
    navigate('/booking');
  };

  return (
    <div className="availability-page">
      <div className="plan-details-shell">
        <Header
          title="Checking Your Trip"
          subtitle="Let's make sure your selected hotel, room, transport and seats are available."
          showBack
          backLabel="← Back to Transport"
          onBack={() => navigate('/transport-selection')}
        />

        <div className="availability-progress">
          <div className="progress-step active">Trip Planning <span>✓</span></div>
          <div className="progress-step active">Plan Selected <span>✓</span></div>
          <div className="progress-step active">Hotel &amp; Room <span>✓</span></div>
          <div className="progress-step active">Transport &amp; Seats <span>✓</span></div>
          <div className="progress-step current">Availability <span>●</span></div>
          <div className="progress-step">Booking <span>○</span></div>
          <div className="progress-step">Confirmation <span>○</span></div>
        </div>

        <div className="availability-panel">
          <div className="trip-summary-card">
            <div className="summary-block">
              <span>Plan</span>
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
              <span>Duration</span>
              <strong>{selectedPlan.tripDuration}</strong>
            </div>
            <div className="summary-block">
              <span>Travelers</span>
              <strong>{transportSelection.travelers || selectedPlan.travelers}</strong>
            </div>
          </div>

          <div className="status-overview">
            {steps.map((step, index) => {
              const isDone = index < stepIndex;
              const isActive = index === stepIndex && stepIndex < steps.length;
              return (
                <div key={step.label} className={`status-check ${isDone ? 'done' : ''} ${isActive ? 'active' : ''}`}>
                  <span>{isDone ? '✓' : isActive ? '…' : '○'}</span>
                  {step.label}
                </div>
              );
            })}
          </div>

          <div className="availability-grid">
            <div className={`availability-card ${hotelAvailable ? 'success' : 'warning'}`}>
              <div className="availability-header-row">
                <span className="section-kicker">Hotel Availability</span>
                <span className={`status-pill ${hotelAvailable ? 'success' : 'warning'}`}>
                  {hotelAvailable ? 'Hotel available' : 'Hotel issue'}
                </span>
              </div>
                      <h3>{hotelSelection.hotelName || 'No hotel selected'}</h3>
              <div className="availability-detail-row">
                <span>Available Rooms:</span>
                <strong>{selectedHotel ? selectedHotel.availableRooms : 'Not available'}</strong>
              </div>
              <div className="availability-detail-row">
                <span>Required Rooms:</span>
                <strong>{requiredRooms}</strong>
              </div>
              <div className="availability-detail-row">
                <span>Status:</span>
                <strong>{hotelAvailable ? 'Available' : 'Unavailable'}</strong>
              </div>
            </div>

            <div className={`availability-card ${roomAvailable ? 'success' : 'warning'}`}>
              <div className="availability-header-row">
                <span className="section-kicker">Room Availability</span>
                <span className={`status-pill ${roomAvailable ? 'success' : 'warning'}`}>
                  {roomAvailable ? 'Room available' : 'Room issue'}
                </span>
              </div>
              <h3>{hotelSelection.roomName || 'No room selected'}</h3>
              <div className="availability-detail-row">
                <span>Required Rooms:</span>
                <strong>{requiredRooms}</strong>
              </div>
              <div className="availability-detail-row">
                <span>Available:</span>
                <strong>{selectedHotel ? selectedHotel.availableRooms : 'Not available'}</strong>
              </div>
              <div className="availability-detail-row">
                <span>Status:</span>
                <strong>{roomAvailable ? 'Available' : 'Unavailable'}</strong>
              </div>
            </div>

            <div className={`availability-card ${transportAvailable ? 'success' : 'warning'}`}>
              <div className="availability-header-row">
                <span className="section-kicker">Transport Availability</span>
                <span className={`status-pill ${transportAvailable ? 'success' : 'warning'}`}>
                  {transportAvailable ? 'Transport available' : 'Transport issue'}
                </span>
              </div>
              <h3>{selectedTransport?.name || 'No transport selected'}</h3>
              <div className="availability-detail-row">
                <span>Departure:</span>
                <strong>{selectedTransport?.departure || 'Not provided'}</strong>
              </div>
              <div className="availability-detail-row">
                <span>Arrival:</span>
                <strong>{selectedTransport?.arrival || 'Not provided'}</strong>
              </div>
              <div className="availability-detail-row">
                <span>Status:</span>
                <strong>{transportAvailable ? 'Available' : 'Unavailable'}</strong>
              </div>
            </div>

            <div className={`availability-card ${seatAvailable ? 'success' : 'warning'}`}>
              <div className="availability-header-row">
                <span className="section-kicker">Seat Availability</span>
                <span className={`status-pill ${seatAvailable ? 'success' : 'warning'}`}>
                  {seatAvailable ? 'Seats available' : 'Seats issue'}
                </span>
              </div>
              <h3>Required Seats: {requiredSeats}</h3>
              <div className="availability-detail-row">
                <span>Available Seats:</span>
                <strong>{selectedTransport?.availableSeats ?? 'Not available'}</strong>
              </div>
              <div className="availability-detail-row">
                <span>Selected Seats:</span>
                <strong>{selectedSeats.join(', ') || 'Not selected'}</strong>
              </div>
              <div className="availability-detail-row">
                <span>Status:</span>
                <strong>{seatAvailable ? 'Available' : 'Unavailable'}</strong>
              </div>
            </div>
          </div>

          <div className={`final-status-banner ${allAvailable ? 'success' : 'warning'}`}>
            {allAvailable ? 'All selected services are available' : (stepIndex >= steps.length ? issueMessage : currentStatusText)}
          </div>

          {allAvailable ? (
            <div className="success-section">
              <div className="success-title">✓ TRIP AVAILABILITY CONFIRMED</div>
              <p>Your selected hotel, room, transport and seats are available.</p>
              <button type="button" className="primary-btn" onClick={handleContinue}>
                Continue to Price &amp; Booking
              </button>
            </div>
          ) : (
            <div className="warning-section">
              <div className="warning-title">Availability issue</div>
              <p>{issueMessage}</p>
              <button type="button" className="secondary-btn" onClick={() => navigate('/transport-selection')}>
                Go Back
              </button>
            </div>
          )}

          <div className="price-preview-card">
            <div className="section-head">
              <span className="section-kicker">Estimated Total</span>
              <h3>Trip pricing preview</h3>
            </div>

            <div className="price-preview-row">
              <span>Hotel:</span>
              <strong>{formatCurrency(Number(hotelSelection.hotelTotal) || 0)}</strong>
            </div>
            <div className="price-preview-row">
              <span>Transport:</span>
              <strong>{formatCurrency(Number(transportSelection.transportTotal) || 0)}</strong>
            </div>
            <div className="price-preview-row total">
              <span>Current Total:</span>
              <strong>{formatCurrency(Number(transportSelection.currentTotal) || 0)}</strong>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

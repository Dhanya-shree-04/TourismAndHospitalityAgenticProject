import { useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import Header from '../components/Header';
import { mockHotels } from '../data/mockHotels';
import { mockPlans } from '../data/mockPlans';
import { mockTransport } from '../data/mockTransport';
import { getSelectedPlanObject } from '../utils/planData';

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

export default function BookingPage() {
  const navigate = useNavigate();
  const selectedPlan = useMemo(() => getSelectedPlanFromStorage(), []);
  const hotelSelection = useMemo(
    () =>
      readStorageJson('travelmate-hotel-selection', {
        hotelName: 'Poovar Island Resort',
        roomName: 'Standard Room',
        requiredRooms: 2,
        hotelTotal: 28800,
        tripNights: 3
      }),
    []
  );
  const transportSelection = useMemo(
    () =>
      readStorageJson('travelmate-transport-selection', {
        transportId: 'intercity-express',
        transportName: 'Intercity Express',
        selectedSeats: ['A1', 'A2', 'B1', 'B2'],
        requiredSeats: 4,
        hotelTotal: 28800,
        transportTotal: 2600,
        currentTotal: 31400,
        travelers: 4,
        tripSummary: {
          selectedPlan: 'Budget Plan',
          from: 'Chennai',
          destination: 'Kerala',
          travelDate: '20 Sep 2026',
          travelers: 4
        }
      }),
    []
  );

  const fallbackHotel = mockHotels.find((hotel) => hotel.name === hotelSelection.hotelName);
  const selectedHotel = {
    ...fallbackHotel,
    ...hotelSelection,
    name: hotelSelection.hotelName || fallbackHotel?.name || 'Selected stay'
  };
  const fallbackTransport = mockTransport.find((option) => (
    option.id === transportSelection.transportId || option.name === transportSelection.transportName
  ));
  const selectedTransport = {
    ...fallbackTransport,
    ...transportSelection,
    name: transportSelection.transportName || fallbackTransport?.name || 'Selected transport',
    type: transportSelection.type || fallbackTransport?.type || selectedPlan.transport?.type,
    pricePerPerson: Number(transportSelection.pricePerPerson ?? fallbackTransport?.pricePerPerson ?? selectedPlan.transport?.pricePerTraveler)
  };

  const tripNights = Number(hotelSelection.tripNights) || 3;
  const requiredRooms = Number(hotelSelection.requiredRooms) || 1;
  const roomName = hotelSelection.roomName || 'Standard Room';
  const hotelUnitPrice = Number(selectedHotel.pricePerNight ?? selectedPlan.hotel?.pricePerNight ?? 0);
  const hotelTotal = Number(hotelSelection.hotelTotal) || hotelUnitPrice * requiredRooms * tripNights;

  const travelerCount = Number(transportSelection.travelers ?? selectedPlan.travelers ?? 1);
  const selectedSeats = Array.isArray(transportSelection.selectedSeats)
    ? transportSelection.selectedSeats
    : [];
  const transportUnitPrice = Number(selectedTransport.pricePerPerson ?? selectedPlan.transport?.pricePerTraveler ?? 0);
  const transportTotal = Number(transportSelection.transportTotal) || transportUnitPrice * travelerCount;
  const total = hotelTotal + transportTotal;

  const userBudget = Number(selectedPlan.userBudget ?? selectedPlan.estimatedBudget ?? 60000);
  const remainingBudget = userBudget - total;
  const withinBudget = remainingBudget >= 0;

  const progressSteps = [
    { label: 'Trip Planning', complete: true },
    { label: 'Plan Selected', complete: true },
    { label: 'Hotel & Room', complete: true },
    { label: 'Transport & Seats', complete: true },
    { label: 'Availability', complete: true },
    { label: 'Booking', complete: true, active: true },
    { label: 'Confirmation', complete: false }
  ];

  return (
    <div className="booking-page">
      <div className="plan-details-shell">
        <Header
          title="Review & Book Your Trip"
          subtitle="Review your selected services and total estimated cost before continuing."
          showBack
          backLabel="← Back to Availability"
          onBack={() => navigate('/availability')}
        />

        <div className="booking-progress">
          {progressSteps.map((step) => (
            <div
              key={step.label}
              className={`progress-step ${step.complete ? 'active' : ''} ${step.active ? 'current' : ''}`}
            >
              {step.label} <span>{step.active ? '●' : step.complete ? '✓' : '○'}</span>
            </div>
          ))}
        </div>

        <div className="booking-review-layout">
          <main className="booking-main-column">
            <section className="booking-card">
              <div className="section-head">
                <span className="section-kicker">Trip Summary</span>
                <h3>Selected trip overview</h3>
              </div>

              <div className="booking-summary-grid">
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
                  <span>Duration</span>
                  <strong>{selectedPlan.tripDuration}</strong>
                </div>
                <div className="summary-block">
                  <span>Travelers</span>
                  <strong>{travelerCount}</strong>
                </div>
              </div>
            </section>

            <section className="booking-card">
              <div className="section-head">
                <span className="section-kicker">Hotel Price Breakdown</span>
                <h3>Hotel details</h3>
              </div>

              <div className="price-breakdown-list">
                <div className="price-line">
                  <span>Hotel:</span>
                  <strong>{selectedHotel.name}</strong>
                </div>
                <div className="price-line">
                  <span>Room:</span>
                  <strong>{roomName}</strong>
                </div>
                <div className="price-line">
                  <span>Rooms:</span>
                  <strong>{requiredRooms}</strong>
                </div>
                <div className="price-line">
                  <span>Price:</span>
                  <strong>{formatCurrency(hotelUnitPrice)} / night</strong>
                </div>
                <div className="price-line">
                  <span>Duration:</span>
                  <strong>{tripNights} nights</strong>
                </div>
                <div className="price-line calculation">
                  <span>Calculation:</span>
                  <strong>
                    {formatCurrency(hotelUnitPrice)} × {requiredRooms} rooms × {tripNights} nights
                  </strong>
                </div>
                <div className="price-line total">
                  <span>Hotel Total:</span>
                  <strong>{formatCurrency(hotelTotal)}</strong>
                </div>
              </div>
            </section>

            <section className="booking-card">
              <div className="section-head">
                <span className="section-kicker">Transport Price Breakdown</span>
                <h3>Transport details</h3>
              </div>

              <div className="price-breakdown-list">
                <div className="price-line">
                  <span>Transport:</span>
                  <strong>{selectedTransport.name}</strong>
                </div>
                <div className="price-line">
                  <span>Type:</span>
                  <strong>{selectedTransport.type}</strong>
                </div>
                <div className="price-line">
                  <span>Seats:</span>
                  <strong>{selectedSeats.length || travelerCount}</strong>
                </div>
                <div className="price-line">
                  <span>Price:</span>
                  <strong>{formatCurrency(transportUnitPrice)} / traveler</strong>
                </div>
                <div className="price-line calculation">
                  <span>Calculation:</span>
                  <strong>
                    {formatCurrency(transportUnitPrice)} × {travelerCount} travelers
                  </strong>
                </div>
                <div className="price-line total">
                  <span>Transport Total:</span>
                  <strong>{formatCurrency(transportTotal)}</strong>
                </div>
              </div>
            </section>
          </main>

          <aside className="booking-side-column">
            <section className="booking-card booking-total-card">
              <div className="section-head compact">
                <span className="section-kicker">Total</span>
              </div>

              <div className="booking-price-list">
                <div className="booking-price-row">
                  <span>Hotel Total:</span>
                  <strong>{formatCurrency(hotelTotal)}</strong>
                </div>
                <div className="booking-price-row">
                  <span>Transport Total:</span>
                  <strong>{formatCurrency(transportTotal)}</strong>
                </div>
                <div className="booking-price-row total-block">
                  <span>Demo Booking Total</span>
                  <strong>{formatCurrency(total)}</strong>
                </div>
              </div>

              <div className="budget-block">
                <div className="booking-price-row">
                  <span>User Budget:</span>
                  <strong>{formatCurrency(userBudget)}</strong>
                </div>
                <div className="booking-price-row">
                  <span>Remaining Budget:</span>
                  <strong>{formatCurrency(remainingBudget)}</strong>
                </div>
              </div>

              <div className={`budget-status ${withinBudget ? 'success' : 'warning'}`}>
                {withinBudget ? '✓ Within your budget' : '⚠ Budget exceeds your limit'}
              </div>
            </section>

            <section className="booking-card status-card">
              <div className="section-head compact">
                <span className="section-kicker">Booking Status</span>
              </div>

              <div className="status-line">
                <span>Payment Status:</span>
                <span className="status-badge pending">Pending</span>
              </div>

              <div className="status-line">
                <span>Booking Status:</span>
                <span className="status-badge ready">Ready for Payment</span>
              </div>
            </section>

            <section className="booking-card demo-notice-card">
              <div className="section-head compact">
                <span className="section-kicker">Demo Mode</span>
              </div>
              <p>
                This project uses simulated booking and payment. No real money will be charged and no real reservation will be created.
              </p>
            </section>

            <div className="booking-action-stack">
              <button type="button" className="primary-btn" onClick={() => navigate('/payment')}>
                Proceed to Demo Payment
              </button>
              <button type="button" className="secondary-btn" onClick={() => navigate('/availability')}>
                Back to Availability
              </button>
            </div>

            <section className="booking-card review-selection-card">
              <div className="section-head compact">
                <span className="section-kicker">Review Selection</span>
              </div>

              <ul className="read-only-list">
                <li>
                  <span>Hotel</span>
                  <strong>{selectedHotel.name}</strong>
                </li>
                <li>
                  <span>Room</span>
                  <strong>{roomName}</strong>
                </li>
                <li>
                  <span>Transport</span>
                  <strong>{selectedTransport.name}</strong>
                </li>
                <li>
                  <span>Seats</span>
                  <strong>{selectedSeats.join(', ') || travelerCount}</strong>
                </li>
              </ul>
            </section>
          </aside>
        </div>
      </div>
    </div>
  );
}

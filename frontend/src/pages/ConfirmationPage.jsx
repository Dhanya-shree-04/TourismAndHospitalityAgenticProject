import { useMemo, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Header from '../components/Header';
import { mockPlans } from '../data/mockPlans';
import { getSelectedPlanObject } from '../utils/planData';
import { getDestinationImage } from '../utils/travelImages';

const formatCurrency = (value) => `₹${Number(value).toLocaleString('en-IN')}`;

function readStorageJson(key, fallback) {
  try {
    const raw = localStorage.getItem(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch {
    return fallback;
  }
}

function generateBookingId() {
  const suffix = Math.random().toString(36).slice(2, 8).toUpperCase();
  return `TRV-${suffix}`;
}

function formatHotelLocation(value) {
  if (typeof value === 'string') return value;
  if (!value || typeof value !== 'object') return '';
  return [value.address, value.street, value.locality, value.city, value.state, value.country]
    .filter((part) => typeof part === 'string' && part.trim())
    .join(', ');
}

function addNightsToDate(value, nights) {
  if (!value) return '';
  const date = new Date(/^\d{4}-\d{2}-\d{2}$/.test(value) ? `${value}T12:00:00` : value);
  if (Number.isNaN(date.getTime())) return '';
  date.setDate(date.getDate() + nights);
  return new Intl.DateTimeFormat('en-IN', {
    day: 'numeric',
    month: 'long',
    year: 'numeric'
  }).format(date);
}

export default function ConfirmationPage() {
  const navigate = useNavigate();
  const bookingIdRef = useRef(null);
  const bookingDateRef = useRef(null);
  const [isDownloading, setIsDownloading] = useState(false);
  const [downloadError, setDownloadError] = useState('');

  const selectedPlan = useMemo(() => {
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
  }, []);

  const storedHotelSelection = useMemo(
    () => readStorageJson('travelmate-hotel-selection', null),
    []
  );
  const hotelSelection = useMemo(
    () => storedHotelSelection || readStorageJson('travelmate-hotel-selection', {
        hotelName: 'Poovar Island Resort',
        roomName: 'Standard Room',
        requiredRooms: 2,
        hotelTotal: 28800,
        tripNights: 3
      }),
    [storedHotelSelection]
  );
  const storedTransportSelection = useMemo(
    () => readStorageJson('travelmate-transport-selection', null),
    []
  );
  const transportSelection = useMemo(
    () => storedTransportSelection || readStorageJson('travelmate-transport-selection', {
        transportId: 'intercity-express',
        transportName: 'Intercity Express',
        selectedSeats: ['A1', 'A2', 'B1', 'B2'],
        requiredSeats: 4,
        hotelTotal: 28800,
        transportTotal: 2600,
        currentTotal: 31400,
        travelers: 4,
        tripSummary: {
          from: 'Chennai',
          destination: 'Kerala',
          travelDate: '20 Sep 2026',
          tripDuration: '3 Days',
          travelers: 4
        }
      }),
    [storedTransportSelection]
  );
  const storedPaymentStatus = useMemo(
    () => readStorageJson('travelmate-payment-status', null),
    []
  );
  const paymentStatus = storedPaymentStatus || {
    paymentStatus: 'PAID (DEMO)',
    bookingStatus: 'CONFIRMED (DEMO)',
    paymentReference: 'PAY-DEMO-000000'
  };

  if (!bookingIdRef.current) {
    try {
      const existingBookingId = localStorage.getItem('travelmate-booking-id');
      bookingIdRef.current = existingBookingId || generateBookingId();
      if (!existingBookingId) {
        localStorage.setItem('travelmate-booking-id', bookingIdRef.current);
      }
      const savedBookingDate = localStorage.getItem('travelmate-booking-date');
      bookingDateRef.current = savedBookingDate || new Date().toISOString();
      if (!savedBookingDate) {
        localStorage.setItem('travelmate-booking-date', bookingDateRef.current);
      }
    } catch {
      bookingIdRef.current = generateBookingId();
      bookingDateRef.current = new Date().toISOString();
    }
  }

  const planName = paymentStatus.planName || transportSelection.tripSummary?.selectedPlan || selectedPlan.name;
  const tripFrom = paymentStatus.origin || transportSelection.tripSummary?.from || selectedPlan.from || 'Chennai';
  const destination = paymentStatus.destination || transportSelection.tripSummary?.destination || selectedPlan.destination || 'Kerala';
  const travelDate = paymentStatus.travelDate || transportSelection.tripSummary?.travelDate || selectedPlan.travelDate || '20 Sep 2026';
  const tripDuration = paymentStatus.tripDuration || selectedPlan.tripDuration || transportSelection.tripSummary?.tripDuration || '3 Days';
  const travelers = Number(paymentStatus.travelers || transportSelection.travelers || selectedPlan.travelers || 4);
  const hotelName = paymentStatus.hotelName || hotelSelection.hotelName || 'Poovar Island Resort';
  const roomName = paymentStatus.roomName || hotelSelection.roomName || 'Standard Room';
  const requiredRooms = Number(paymentStatus.requiredRooms || hotelSelection.requiredRooms || 2);
  const stayNights = Number(paymentStatus.tripNights || hotelSelection.tripNights || 3);
  const hotelTotal = Number(paymentStatus.hotelTotal ?? hotelSelection.hotelTotal ?? 28800);
  const transportName = paymentStatus.transportName || transportSelection.transportName || 'Intercity Express';
  const transportType = paymentStatus.transportType || transportSelection.type || 'Train';
  const routeLabel = `${tripFrom} → ${destination}`;
  const selectedSeats = Array.isArray(paymentStatus.selectedSeats)
    ? paymentStatus.selectedSeats
    : Array.isArray(transportSelection.selectedSeats)
      ? transportSelection.selectedSeats
    : ['A1', 'A2', 'B1', 'B2'];
  const transportTotal = Number(paymentStatus.transportTotal ?? transportSelection.transportTotal ?? 2600);
  const totalCost = Number(paymentStatus.currentTotal ?? transportSelection.currentTotal ?? hotelTotal + transportTotal ?? 31400);
  const hotelLocation = formatHotelLocation(paymentStatus.hotelLocation || hotelSelection.location || hotelSelection.address);

  const handleDownloadBookingProof = async () => {
    const savedStatus = storedPaymentStatus?.paymentStatus?.toUpperCase() || '';
    if (
      !storedPaymentStatus?.paymentReference ||
      !storedHotelSelection ||
      !storedTransportSelection ||
      (!savedStatus.includes('PAID') && !savedStatus.includes('COMPLETED'))
    ) {
      setDownloadError('A completed payment record is required to create a booking proof.');
      return;
    }

    setIsDownloading(true);
    setDownloadError('');
    try {
      const { downloadBookingProof } = await import('../utils/bookingProofPdf');
      const paymentDate = paymentStatus.paymentDate || '';
      const bookingTravelDate = paymentStatus.travelDate || storedTransportSelection.tripSummary?.travelDate || '';
      const bookingNightsValue = paymentStatus.tripNights ?? storedHotelSelection.tripNights;
      const bookingNights = Number(bookingNightsValue);
      const checkIn = bookingTravelDate;
      const checkOut = Number.isFinite(bookingNights) && bookingNights >= 0
        ? addNightsToDate(checkIn, bookingNights)
        : '';
      const amount = (value) => (
        value === null || value === undefined || value === ''
          ? 'Not recorded'
          : `INR ${Number(value).toLocaleString('en-IN')}`
      );
      const proofData = {
        bookingId: bookingIdRef.current,
        bookingDate: bookingDateRef.current,
        bookingStatus: paymentStatus.bookingStatus,
        origin: paymentStatus.origin || storedTransportSelection.tripSummary?.from || 'Not recorded',
        destination: paymentStatus.destination || storedTransportSelection.tripSummary?.destination || 'Not recorded',
        travelDate: bookingTravelDate,
        duration: paymentStatus.tripDuration || storedTransportSelection.tripSummary?.tripDuration || 'Not recorded',
        travelers: paymentStatus.travelers ?? storedTransportSelection.travelers ?? 'Not recorded',
        planName: paymentStatus.planName || storedTransportSelection.tripSummary?.selectedPlan || storedTransportSelection.planName,
        preferences: paymentStatus.tripPreferences,
        transportName: paymentStatus.transportName || storedTransportSelection.transportName,
        transportType: paymentStatus.transportType || storedTransportSelection.type,
        transportOrigin: paymentStatus.transportOrigin || storedTransportSelection.from,
        transportDestination: paymentStatus.transportDestination || storedTransportSelection.to,
        departure: paymentStatus.departure || storedTransportSelection.departure,
        arrival: paymentStatus.arrival || storedTransportSelection.arrival,
        transportDuration: paymentStatus.transportDuration || storedTransportSelection.duration,
        seats: paymentStatus.selectedSeats || storedTransportSelection.selectedSeats,
        transportUnitPrice: amount(
          paymentStatus.transportPricePerPerson ?? storedTransportSelection.pricePerPerson
        ),
        transportTotal: amount(paymentStatus.transportTotal ?? storedTransportSelection.transportTotal),
        hotelName: paymentStatus.hotelName || storedHotelSelection.hotelName,
        hotelLocation: formatHotelLocation(paymentStatus.hotelLocation || storedHotelSelection.location || storedHotelSelection.address),
        checkIn,
        checkOut,
        roomName: paymentStatus.roomName || storedHotelSelection.roomName,
        rooms: paymentStatus.requiredRooms ?? storedHotelSelection.requiredRooms,
        nights: paymentStatus.tripNights ?? storedHotelSelection.tripNights,
        hotelUnitPrice: amount(paymentStatus.hotelPricePerNight ?? storedHotelSelection.pricePerNight),
        hotelTotal: amount(paymentStatus.hotelTotal ?? storedHotelSelection.hotelTotal),
        paymentStatus: paymentStatus.paymentStatus,
        paymentMethod: paymentStatus.selectedMethod,
        paymentReference: paymentStatus.paymentReference,
        paymentDate,
        total: amount(paymentStatus.currentTotal ?? paymentStatus.total ?? storedTransportSelection.currentTotal)
      };
      await downloadBookingProof(proofData);
    } catch (error) {
      setDownloadError(error instanceof Error ? error.message : 'The booking proof could not be generated.');
    } finally {
      setIsDownloading(false);
    }
  };

  const handlePlanAnotherTrip = () => {
    try {
      localStorage.removeItem('travelmate-booking-id');
      localStorage.removeItem('travelmate-booking-date');
    } catch {
      // A new reference will still be generated in this browser session.
    }
    navigate('/trip-planner');
  };

  const handleViewSummary = () => {
    navigate('/my-trip');
  };

  return (
    <div className="confirmation-page">
      <div className="plan-details-shell">
        <Header
          title="Trip confirmed"
          subtitle="Your TravelMate AI demo booking has been confirmed."
          showBack
          backLabel="← Back to Payment"
          onBack={() => navigate('/payment')}
        />

        <section className="confirmation-cover">
          <img src={getDestinationImage(destination)} alt={`${destination} landscape`} />
          <div className="confirmation-cover-copy">
            <span className="section-kicker">The next chapter starts here</span>
            <h2>{tripFrom} <span aria-hidden="true">→</span> {destination}</h2>
            <p>{travelDate} <span aria-hidden="true">·</span> {tripDuration} <span aria-hidden="true">·</span> {travelers} {travelers === 1 ? 'traveler' : 'travelers'}</p>
          </div>
          <span className="confirmation-cover-index">A TRAVELMATE JOURNEY</span>
        </section>

        <div className="confirmation-success-banner">
          <div className="success-badge large">✓ BOOKING CONFIRMED</div>
          <div className="demo-confirmation-tag">DEMO CONFIRMATION</div>
          <p>No real booking or payment was made.</p>
        </div>

        <div className="confirmation-layout">
          <section className="confirmation-card booking-id-card">
            <div className="section-head compact">
              <span className="section-kicker">Booking Details</span>
            </div>

            <div className="booking-id-box">
              <span>Booking ID:</span>
              <strong>{bookingIdRef.current}</strong>
            </div>

            <div className="confirmation-detail-grid">
              <div className="summary-block">
                <span>Booking Status</span>
                <strong>{paymentStatus.bookingStatus || 'CONFIRMED (DEMO)'}</strong>
              </div>
              <div className="summary-block">
                <span>Payment Status</span>
                <strong>{paymentStatus.paymentStatus || 'PAID (DEMO)'}</strong>
              </div>
              <div className="summary-block wide">
                <span>Payment Reference</span>
                <strong>{paymentStatus.paymentReference || 'PAY-DEMO-000000'}</strong>
              </div>
            </div>
          </section>

          <section className="confirmation-card trip-summary-card">
            <div className="section-head compact">
              <span className="section-kicker">Trip Summary</span>
            </div>

            <div className="confirmation-detail-grid trip-grid">
              <div className="summary-block">
                <span>Plan</span>
                <strong>{planName}</strong>
              </div>
              <div className="summary-block">
                <span>From</span>
                <strong>{tripFrom}</strong>
              </div>
              <div className="summary-block">
                <span>Destination</span>
                <strong>{destination}</strong>
              </div>
              <div className="summary-block">
                <span>Travel Date</span>
                <strong>{travelDate}</strong>
              </div>
              <div className="summary-block">
                <span>Duration</span>
                <strong>{tripDuration}</strong>
              </div>
              <div className="summary-block">
                <span>Travelers</span>
                <strong>{travelers}</strong>
              </div>
            </div>
          </section>

          <section className="confirmation-card hotel-card">
            <div className="section-head compact">
              <span className="section-kicker">Hotel Confirmation</span>
            </div>

            <div className="confirmation-list">
              <div className="confirmation-row"><span>Hotel:</span><strong>{hotelName}</strong></div>
              <div className="confirmation-row"><span>Room:</span><strong>{roomName}</strong></div>
              <div className="confirmation-row"><span>Rooms:</span><strong>{requiredRooms}</strong></div>
              <div className="confirmation-row"><span>Stay:</span><strong>{stayNights} nights</strong></div>
              <div className="confirmation-row"><span>Hotel Total:</span><strong>{formatCurrency(hotelTotal)}</strong></div>
            </div>

            <div className="confirmation-status success">✓ HOTEL CONFIRMED (DEMO)</div>
          </section>

          <section className="confirmation-card transport-card">
            <div className="section-head compact">
              <span className="section-kicker">Transport Confirmation</span>
            </div>

            <div className="confirmation-list">
              <div className="confirmation-row"><span>Transport:</span><strong>{transportName}</strong></div>
              <div className="confirmation-row"><span>Type:</span><strong>{transportType}</strong></div>
              <div className="confirmation-row"><span>Route:</span><strong>{routeLabel}</strong></div>
              <div className="confirmation-row"><span>Departure:</span><strong>{transportSelection.departure || selectedPlan.transport?.departure || 'Not provided'}</strong></div>
              <div className="confirmation-row"><span>Arrival:</span><strong>{transportSelection.arrival || selectedPlan.transport?.arrival || 'Not provided'}</strong></div>
              <div className="confirmation-row"><span>Seats:</span><strong>{selectedSeats.join(', ')}</strong></div>
              <div className="confirmation-row"><span>Travelers:</span><strong>{travelers}</strong></div>
              <div className="confirmation-row"><span>Transport Total:</span><strong>{formatCurrency(transportTotal)}</strong></div>
            </div>

            <div className="confirmation-status success">✓ TRANSPORT CONFIRMED (DEMO)</div>
          </section>

          <section className="confirmation-card final-price-card">
            <div className="section-head compact">
              <span className="section-kicker">Final Price</span>
            </div>

            <div className="confirmation-list final-price-list">
              <div className="confirmation-row"><span>Hotel:</span><strong>{formatCurrency(hotelTotal)}</strong></div>
              <div className="confirmation-row"><span>Transport:</span><strong>{formatCurrency(transportTotal)}</strong></div>
              <div className="confirmation-row total-row"><span>Total Trip Cost:</span><strong>{formatCurrency(totalCost)}</strong></div>
              <div className="confirmation-row"><span>Payment:</span><strong>{paymentStatus.paymentStatus || 'PAID (DEMO)'}</strong></div>
            </div>
          </section>
        </div>

        <section id="complete-travel-summary" className="confirmation-card complete-summary-card">
          <div className="section-head compact">
            <span className="section-kicker">Complete Travel Summary</span>
            <h3>Your Complete Travel Summary</h3>
          </div>

          <div className="summary-columns">
            <div className="summary-column">
              <h4>Trip</h4>
              <ul>
                <li>{tripFrom} → {destination}</li>
                <li>{travelDate}</li>
                <li>{tripDuration}</li>
                <li>{travelers} Travelers</li>
              </ul>
            </div>

            <div className="summary-column">
              <h4>Hotel</h4>
              <ul>
                <li>{hotelName}</li>
                <li>{roomName}</li>
                <li>{requiredRooms} Rooms</li>
                <li>{stayNights} Nights</li>
              </ul>
            </div>

            <div className="summary-column">
              <h4>Transport</h4>
              <ul>
                <li>{transportName}</li>
                <li>{transportType}</li>
                <li>{selectedSeats.length} Seats</li>
                <li>{selectedSeats.join(', ')}</li>
              </ul>
            </div>

            <div className="summary-column">
              <h4>Cost</h4>
              <ul>
                <li>Hotel {formatCurrency(hotelTotal)}</li>
                <li>Transport {formatCurrency(transportTotal)}</li>
                <li>Total {formatCurrency(totalCost)}</li>
              </ul>
            </div>
          </div>
        </section>

        <div className="demo-project-banner">
          <strong>DEMO PROJECT</strong>
          <p>This confirmation represents a simulated travel booking. No real hotel, transport or payment reservation has been created.</p>
        </div>

        <div className="confirmation-actions">
          <button type="button" className="primary-btn booking-proof-button" onClick={handleDownloadBookingProof} disabled={isDownloading}>
            {isDownloading ? 'Preparing booking proof…' : 'Download Booking Proof'}
          </button>
          <button type="button" className="secondary-btn" onClick={() => navigate('/')}>
            Back to Home
          </button>
          <button type="button" className="secondary-btn" onClick={handlePlanAnotherTrip}>
            Plan Another Trip
          </button>
          <button type="button" className="primary-btn" onClick={handleViewSummary}>
            View My Trip
          </button>
        </div>
        {downloadError ? <p className="booking-proof-error" role="alert">{downloadError}</p> : null}
      </div>
    </div>
  );
}

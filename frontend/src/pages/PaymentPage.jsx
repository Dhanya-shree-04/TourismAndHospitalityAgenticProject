import { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Header from '../components/Header';
import { mockPlans } from '../data/mockPlans';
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

export default function PaymentPage() {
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
          destination: 'Kerala',
          travelers: 4
        }
      }),
    []
  );
  const bookingSummary = useMemo(
    () =>
      readStorageJson('travelmate-booking-summary', {
        hotelName: 'Poovar Island Resort',
        roomName: 'Standard Room',
        requiredRooms: 2,
        transportName: 'Intercity Express',
        selectedSeats: ['A1', 'A2', 'B1', 'B2'],
        hotelTotal: 28800,
        transportTotal: 2600,
        currentTotal: 31400,
        travelers: 4,
        planName: 'Budget Plan'
      }),
    []
  );

  const paymentMethodOptions = ['UPI Demo', 'Card Demo', 'Net Banking Demo'];
  const [selectedMethod, setSelectedMethod] = useState(paymentMethodOptions[0]);
  const [paymentState, setPaymentState] = useState('pending');
  const [paymentReference, setPaymentReference] = useState('');

  const hotelName = hotelSelection.hotelName || bookingSummary.hotelName || 'Poovar Island Resort';
  const roomName = hotelSelection.roomName || bookingSummary.roomName || 'Standard Room';
  const requiredRooms = Number(hotelSelection.requiredRooms || bookingSummary.requiredRooms || 2);
  const transportName = transportSelection.transportName || bookingSummary.transportName || 'Intercity Express';
  const selectedSeats = Array.isArray(transportSelection.selectedSeats)
    ? transportSelection.selectedSeats
    : Array.isArray(bookingSummary.selectedSeats)
      ? bookingSummary.selectedSeats
      : ['A1', 'A2', 'B1', 'B2'];
  const travelers = Number(transportSelection.travelers || bookingSummary.travelers || selectedPlan.travelers || 4);
  const hotelTotal = Number(hotelSelection.hotelTotal || bookingSummary.hotelTotal || 28800);
  const transportTotal = Number(transportSelection.transportTotal || bookingSummary.transportTotal || 2600);
  const total = Number(transportSelection.currentTotal || bookingSummary.currentTotal || hotelTotal + transportTotal || 31400);

  const paymentStatus = paymentState === 'success' ? 'PAID (DEMO)' : paymentState === 'processing' ? 'PROCESSING' : 'PENDING';
  const bookingStatus = paymentState === 'success' ? 'CONFIRMED (DEMO)' : 'READY FOR PAYMENT';

  const handlePay = () => {
    if (paymentState === 'success') {
      return;
    }

    const generatedReference = `PAY-DEMO-${Math.floor(100000 + Math.random() * 900000)}`;
    setPaymentReference(generatedReference);
    setPaymentState('processing');

    window.setTimeout(() => {
      setPaymentState('success');
      localStorage.setItem(
        'travelmate-payment-status',
        JSON.stringify({
          paymentStatus: 'PAID (DEMO)',
          bookingStatus: 'CONFIRMED (DEMO)',
          paymentReference: generatedReference,
          selectedMethod,
          paymentDate: new Date().toISOString(),
          planName: transportSelection.tripSummary?.selectedPlan || selectedPlan.name,
          origin: transportSelection.tripSummary?.from || selectedPlan.from,
          destination: transportSelection.tripSummary?.destination || selectedPlan.destination,
          travelDate: transportSelection.tripSummary?.travelDate || selectedPlan.travelDate,
          tripDuration: selectedPlan.tripDuration,
          tripPreferences: [
            selectedPlan.tripType && `Trip type: ${selectedPlan.tripType}`,
            selectedPlan.travelStyle && `Travel style: ${selectedPlan.travelStyle}`,
            selectedPlan.transportPreference && `Transport preference: ${selectedPlan.transportPreference}`,
            selectedPlan.hotelPreference && `Hotel preference: ${selectedPlan.hotelPreference}`,
            selectedPlan.specialRequirements && `Special requirements: ${selectedPlan.specialRequirements}`,
            selectedPlan.preferences && `Preferences: ${Array.isArray(selectedPlan.preferences) ? selectedPlan.preferences.join(', ') : selectedPlan.preferences}`,
            selectedPlan.userBudget !== undefined && `Budget: INR ${Number(selectedPlan.userBudget).toLocaleString('en-IN')}`
          ].filter(Boolean).join(' / '),
          total,
          hotelTotal,
          transportTotal,
          currentTotal: total,
          hotelName,
          hotelLocation: hotelSelection.location || hotelSelection.address || '',
          roomName,
          requiredRooms,
          tripNights: hotelSelection.tripNights,
          hotelPricePerNight: hotelSelection.pricePerNight,
          transportName,
          transportType: transportSelection.type || selectedPlan.transport?.type,
          transportOrigin: transportSelection.from || selectedPlan.transport?.from,
          transportDestination: transportSelection.to || selectedPlan.transport?.to,
          departure: transportSelection.departure || selectedPlan.transport?.departure,
          arrival: transportSelection.arrival || selectedPlan.transport?.arrival,
          transportDuration: transportSelection.duration || selectedPlan.transport?.duration,
          transportPricePerPerson: transportSelection.pricePerPerson || selectedPlan.transport?.pricePerTraveler,
          selectedSeats,
          travelers
        })
      );
    }, 1800);
  };

  const showProcessing = paymentState === 'processing';
  const showSuccess = paymentState === 'success';

  return (
    <div className="payment-page">
      <div className="plan-details-shell">
        <Header
          title="Demo Payment"
          subtitle="Complete the simulated payment to confirm your travel plan."
          showBack={!showSuccess}
          backLabel="← Back to Booking"
          onBack={() => navigate('/booking')}
        />

        <div className="payment-demo-badge">DEMO MODE</div>

        <div className="payment-notice">
          <strong>DEMO PAYMENT — NO REAL MONEY</strong>
          <p>This is a simulated payment for project demonstration. No real money will be charged.</p>
        </div>

        <div className="payment-layout">
          <section className="payment-card order-summary-card">
            <div className="section-head compact">
              <span className="section-kicker">Order Summary</span>
            </div>

            <div className="summary-grid small-grid">
              <div className="summary-block">
                <span>Plan</span>
                <strong>{selectedPlan.name}</strong>
              </div>
              <div className="summary-block">
                <span>Destination</span>
                <strong>{selectedPlan.destination}</strong>
              </div>
              <div className="summary-block">
                <span>Travelers</span>
                <strong>{travelers}</strong>
              </div>
              <div className="summary-block">
                <span>Hotel</span>
                <strong>{hotelName}</strong>
              </div>
              <div className="summary-block">
                <span>Room</span>
                <strong>{roomName}</strong>
              </div>
              <div className="summary-block">
                <span>Rooms</span>
                <strong>{requiredRooms}</strong>
              </div>
              <div className="summary-block">
                <span>Transport</span>
                <strong>{transportName}</strong>
              </div>
              <div className="summary-block">
                <span>Seats</span>
                <strong>{selectedSeats.join(', ')}</strong>
              </div>
            </div>
          </section>

          <section className="payment-card price-summary-card">
            <div className="section-head compact">
              <span className="section-kicker">Price Summary</span>
            </div>

            <div className="summary-price-list">
              <div className="summary-price-row">
                <span>Hotel:</span>
                <strong>{formatCurrency(hotelTotal)}</strong>
              </div>
              <div className="summary-price-row">
                <span>Transport:</span>
                <strong>{formatCurrency(transportTotal)}</strong>
              </div>
              <div className="summary-price-row divider">
                <span>Total:</span>
                <strong>{formatCurrency(total)}</strong>
              </div>
              <div className="summary-price-row">
                <span>Payment Status:</span>
                <strong>{paymentState === 'success' ? 'PAID (DEMO)' : 'Pending'}</strong>
              </div>
              <div className="summary-price-row">
                <span>Booking Status:</span>
                <strong>{paymentState === 'success' ? 'CONFIRMED (DEMO)' : 'Ready for Payment'}</strong>
              </div>
            </div>
          </section>

          <section className="payment-card payment-method-card">
            <div className="section-head compact">
              <span className="section-kicker">Demo Payment</span>
            </div>

            {!showSuccess ? (
              <>
                <div className="payment-method-list">
                  {paymentMethodOptions.map((method) => (
                    <label key={method} className={`payment-method-option ${selectedMethod === method ? 'selected' : ''}`}>
                      <input
                        type="radio"
                        name="payment-method"
                        checked={selectedMethod === method}
                        onChange={() => setSelectedMethod(method)}
                      />
                      <span>{method}</span>
                    </label>
                  ))}
                </div>

                <div className="demo-amount-row">
                  <span>Demo payment amount:</span>
                  <strong>{formatCurrency(total)}</strong>
                </div>

                <button type="button" className="primary-btn payment-button" onClick={handlePay}>
                  {showProcessing ? 'Processing Demo Payment...' : `Pay ${formatCurrency(total)} (Demo)`}
                </button>
              </>
            ) : (
              <div className="payment-success-panel">
                <div className="success-badge">✓ PAYMENT SUCCESSFUL</div>
                <p className="success-message">Your demo payment has been completed successfully.</p>

                <div className="payment-status-row">
                  <span>Payment Status:</span>
                  <strong>{paymentStatus}</strong>
                </div>
                <div className="payment-status-row">
                  <span>Booking Status:</span>
                  <strong>{bookingStatus}</strong>
                </div>
                <div className="payment-status-row">
                  <span>Reference:</span>
                  <strong>{paymentReference}</strong>
                </div>

                <button type="button" className="primary-btn" onClick={() => navigate('/confirmation')}>
                  View Confirmation
                </button>
              </div>
            )}

            {showProcessing ? (
              <div className="processing-box">
                <div className="spinner" aria-label="Processing demo payment" />
                <span>Processing Demo Payment...</span>
              </div>
            ) : null}
          </section>
        </div>
      </div>
    </div>
  );
}

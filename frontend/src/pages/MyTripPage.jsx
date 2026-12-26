import { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';

import AsyncJourneyMap from '../components/AsyncJourneyMap';
import Header from '../components/Header';

import { mockPlans } from '../data/mockPlans';

import {
  getSelectedPlanObject,
  readGeneratedPlanResponse,
} from '../utils/planData';

import {
  extractTrafficRoute,
  getItineraryLocations,
  routeMatchesLocations,
} from '../utils/journeyMapData';

import { getDestinationImage } from '../utils/travelImages';

import {
  createEmergency,
  translateText,
} from '../services/api';

const formatCurrency = (value) =>
  `₹${Number(value).toLocaleString('en-IN')}`;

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

    const savedPlanId = localStorage.getItem(
      'travelmate-selected-plan'
    );

    if (savedPlanId) {
      return (
        mockPlans.find(
          (plan) => plan.id === savedPlanId
        ) ?? mockPlans[0]
      );
    }
  } catch {
    // no-op in restricted browser contexts
  }

  return mockPlans[0];
}

const defaultItinerary = [
  {
    day: 'DAY 1',
    title: 'Arrival in Kerala',
    bullets: [
      'Travel from Chennai to Kerala',
      'Check-in at Poovar Island Resort',
      'Free time / local exploration',
    ],
  },
  {
    day: 'DAY 2',
    title: 'Kerala Exploration',
    bullets: [
      'Visit selected tourist attractions',
      'Local sightseeing',
      'Return to hotel',
    ],
  },
  {
    day: 'DAY 3',
    title: 'Departure',
    bullets: [
      'Check-out',
      'Final sightseeing',
      'Return journey',
    ],
  },
];

export default function MyTripPage() {
  const navigate = useNavigate();

  // =========================================================
  // EMERGENCY / SOS STATE
  // =========================================================

  const [emergencyType, setEmergencyType] = useState(
    'Medical Emergency'
  );

  const [emergencyLoading, setEmergencyLoading] =
    useState(false);

  const [emergencyResult, setEmergencyResult] =
    useState(null);

  const [emergencyError, setEmergencyError] =
    useState('');

  // =========================================================
  // VOICE TRANSLATOR STATE
  // =========================================================

  const [voiceText, setVoiceText] = useState('');
  const [targetLanguage, setTargetLanguage] = useState('ta');
  const [translatedText, setTranslatedText] = useState('');
  const [voiceLoading, setVoiceLoading] = useState(false);
  const [voiceError, setVoiceError] = useState('');
  const [voiceListening, setVoiceListening] = useState(false);
  const [voiceAudioUrl, setVoiceAudioUrl] = useState('');

  // =========================================================
  // EXISTING TRIP DATA
  // =========================================================

  const selectedPlan = useMemo(
    () => getSelectedPlanFromStorage(),
    []
  );

  const hotelSelection = useMemo(
    () =>
      readStorageJson(
        'travelmate-hotel-selection',
        {
          hotelName: 'Poovar Island Resort',
          roomName: 'Standard Room',
          requiredRooms: 2,
          hotelTotal: 28800,
          tripNights: 3,
          pricePerNight: 4800,
        }
      ),
    []
  );

  const transportSelection = useMemo(
    () =>
      readStorageJson(
        'travelmate-transport-selection',
        {
          transportId: 'intercity-express',
          transportName: 'Intercity Express',
          type: 'Train',
          selectedSeats: [
            'A1',
            'A2',
            'B1',
            'B2',
          ],
          requiredSeats: 4,
          transportTotal: 2600,
          currentTotal: 31400,
          travelers: 4,
          tripSummary: {
            from: 'Chennai',
            destination: 'Kerala',
            travelDate: '20 Sep 2026',
            tripDuration: '3 Days',
            travelers: 4,
            selectedPlan: 'Budget Plan',
          },
        }
      ),
    []
  );

  const paymentStatus = useMemo(
    () =>
      readStorageJson(
        'travelmate-payment-status',
        {
          paymentStatus: 'PAID (DEMO)',
          bookingStatus: 'CONFIRMED (DEMO)',
          paymentReference: 'PAY-DEMO-000000',
        }
      ),
    []
  );

  const bookingId = useMemo(() => {
    try {
      return (
        localStorage.getItem(
          'travelmate-booking-id'
        ) || 'TRV-XXXXXX'
      );
    } catch {
      return 'TRV-XXXXXX';
    }
  }, []);

  // =========================================================
  // TRIP SUMMARY VALUES
  // =========================================================

  const tripFrom =
    selectedPlan.from ||
    transportSelection.tripSummary?.from ||
    'Chennai';

  const destination =
    selectedPlan.destination ||
    transportSelection.tripSummary?.destination ||
    'Kerala';

  const travelDate =
    selectedPlan.travelDate ||
    transportSelection.tripSummary?.travelDate ||
    '20 Sep 2026';

  const tripDuration =
    selectedPlan.tripDuration ||
    transportSelection.tripSummary?.tripDuration ||
    '3 Days';

  const travelers = Number(
    transportSelection.travelers ||
    selectedPlan.travelers ||
    4
  );

  const planName =
    selectedPlan.name ||
    transportSelection.tripSummary?.selectedPlan ||
    'Budget Plan';  // =========================================================
  // HOTEL DETAILS
  // =========================================================

  const hotelName =
    hotelSelection.hotelName ||
    selectedPlan.hotel?.name ||
    'Poovar Island Resort';

  const roomName =
    hotelSelection.roomName ||
    'Standard Room';

  const requiredRooms = Number(
    hotelSelection.requiredRooms || 2
  );

  const tripNights = Number(
    hotelSelection.tripNights || 3
  );

  const hotelNightPrice = Number(
    hotelSelection.pricePerNight ||
    selectedPlan.hotel?.pricePerNight ||
    4800
  );

  const hotelTotal = Number(
    hotelSelection.hotelTotal ||
    selectedPlan.priceSummary?.hotel ||
    28800
  );

  // =========================================================
  // TRANSPORT DETAILS
  // =========================================================

  const transportName =
    transportSelection.transportName ||
    selectedPlan.transport?.name ||
    'Intercity Express';

  const transportType =
    transportSelection.type ||
    selectedPlan.transport?.type ||
    'Train';

  const transportDeparture =
    selectedPlan.transport?.departure ||
    '06:00';

  const transportArrival =
    selectedPlan.transport?.arrival ||
    '13:00';

  const transportDuration =
    selectedPlan.transport?.duration ||
    '7 hours';

  const selectedSeats = Array.isArray(
    transportSelection.selectedSeats
  )
    ? transportSelection.selectedSeats
    : ['A1', 'A2', 'B1', 'B2'];

  const transportTotal = Number(
    transportSelection.transportTotal ||
    selectedPlan.priceSummary?.transport ||
    2600
  );

  // =========================================================
  // TOTAL COST
  // =========================================================

  const totalTripCost = Number(
    transportSelection.currentTotal ||
    hotelTotal + transportTotal ||
    31400
  );

  const totalBudget = Number(
    selectedPlan.userBudget ||
    selectedPlan.estimatedBudget ||
    60000
  );

  const remainingBudget =
    totalBudget - totalTripCost;

  // =========================================================
  // ITINERARY
  // =========================================================

  const itineraryItems =
    Array.isArray(selectedPlan.itinerary) &&
    selectedPlan.itinerary.length > 0
      ? selectedPlan.itinerary.map((item, index) => {
          const label =
            typeof item === 'string'
              ? item
              : item.label;

          const cleanText = String(label).replace(
            /^DAY\s+\d+\s*[-–:]?\s*/i,
            ''
          );

          return {
            day: `DAY ${index + 1}`,
            title:
              cleanText.split(/[-–:]/)[0] ||
              `Day ${index + 1}`,
            bullets: [
              cleanText.length > 0
                ? cleanText
                : 'Travel details',
            ],
          };
        })
      : defaultItinerary;

  // =========================================================
  // JOURNEY MAP
  // =========================================================

  const generatedResponse =
    readGeneratedPlanResponse();

  const hasJourneyData = Boolean(
    generatedResponse?.trip_id ||
    selectedPlan.source === 'backend'
  );

  const routeDetails =
    extractTrafficRoute(generatedResponse);

  const mapRoute =
    routeMatchesLocations(
      routeDetails,
      tripFrom,
      destination
    )
      ? routeDetails
      : null;

  const itineraryLocations =
    getItineraryLocations(
      selectedPlan.itinerary
    );

  // =========================================================
  // TIMELINE
  // =========================================================

  const timelineSteps = [
    'Trip Planning',
    'Plan Selected',
    'Hotel & Room',
    'Transport & Seats',
    'Availability',
    'Booking',
    'Demo Payment',
    'Confirmation',
    'My Trip',
  ];

  // =========================================================
  // VOICE TRANSLATOR HANDLERS
  // =========================================================

  const handleVoiceInput = () => {
    const SpeechRecognition =
      window.SpeechRecognition ||
      window.webkitSpeechRecognition;

    if (!SpeechRecognition) {
      setVoiceError(
        'Voice input is not supported in this browser. Please type your text instead.'
      );
      return;
    }

    const recognition =
      new SpeechRecognition();

    recognition.lang = 'en-IN';
    recognition.interimResults = false;
    recognition.continuous = false;

    recognition.onstart = () => {
      setVoiceListening(true);
      setVoiceError('');
    };

    recognition.onresult = (event) => {
      const transcript =
        event.results?.[0]?.[0]?.transcript || '';

      setVoiceText(transcript);
    };

    recognition.onerror = () => {
      setVoiceError(
        'Voice input could not start. Please try again or type instead.'
      );
      setVoiceListening(false);
    };

    recognition.onend = () => {
      setVoiceListening(false);
    };

    try {
      recognition.start();
    } catch (error) {
      console.error(
        'Voice input start failed:',
        error
      );

      setVoiceListening(false);

      setVoiceError(
        'Voice input could not start. Please try again or type instead.'
      );
    }
  };

  const handleVoiceTranslate = async () => {
    if (!voiceText.trim()) {
      setVoiceError(
        'Please enter or speak some text.'
      );
      return;
    }

    setVoiceLoading(true);
    setVoiceError('');
    setTranslatedText('');

    if (voiceAudioUrl) {
      URL.revokeObjectURL(voiceAudioUrl);
      setVoiceAudioUrl('');
    }

    try {
      const response = await translateText({
        text: voiceText.trim(),
        target_language: targetLanguage,
        generate_audio: true,
      });

      setTranslatedText(
        response?.translated_text || ''
      );

      if (response?.audio_base64) {
        const byteCharacters = atob(
          response.audio_base64
        );

        const byteNumbers = new Array(
          byteCharacters.length
        );

        for (
          let index = 0;
          index < byteCharacters.length;
          index += 1
        ) {
          byteNumbers[index] =
            byteCharacters.charCodeAt(index);
        }

        const byteArray = new Uint8Array(
          byteNumbers
        );

        const audioBlob = new Blob(
          [byteArray],
          {
            type:
              response.audio_content_type ||
              'audio/mpeg',
          }
        );

        const audioUrl =
          URL.createObjectURL(audioBlob);

        setVoiceAudioUrl(audioUrl);

        const audio = new Audio(audioUrl);

        audio.play().catch((error) => {
          console.error(
            'Audio playback failed:',
            error
          );
        });
      }
    } catch (error) {
      console.error(
        'Voice translation failed:',
        error
      );

      setVoiceError(
        error?.message ||
        'Voice translation service could not be reached.'
      );
    } finally {
      setVoiceLoading(false);
    }
  };

  // =========================================================
  // EMERGENCY HANDLER
  // =========================================================

  const handleEmergency = async () => {
    setEmergencyLoading(true);
    setEmergencyError('');
    setEmergencyResult(null);

    try {
      const response = await createEmergency({
        destination,
        travelers,
        emergency_type: emergencyType,
      });

      setEmergencyResult(
        response?.emergency || null
      );

      if (!response?.emergency) {
        setEmergencyError(
          'Emergency service returned an unexpected response.'
        );
      }
    } catch (error) {
      console.error(
        'Emergency request failed:',
        error
      );

      setEmergencyError(
        error?.message ||
        'Emergency service could not be reached.'
      );
    } finally {
      setEmergencyLoading(false);
    }
  };

  // =========================================================
  // PAGE
  // =========================================================

  return (
    <div className="my-trip-page">
      <div className="plan-details-shell my-trip-shell">
        <Header
          title="My Trip"
          subtitle="Your complete TravelMate AI trip summary"
        />

        {/* =====================================================
            TRIP COVER
        ====================================================== */}

        <section className="my-trip-cover">
          <img
            src={getDestinationImage(destination)}
            alt={`${destination} landscape`}
          />

          <div className="my-trip-cover-copy">
            <span className="section-kicker">
              Your journey, gathered in one place
            </span>

            <h2>
              {tripFrom}
              <span aria-hidden="true">
                {' '}→{' '}
              </span>
              {destination}
            </h2>

            <p>
              {travelDate}
              <span aria-hidden="true">
                {' '}·{' '}
              </span>
              {tripDuration}
              <span aria-hidden="true">
                {' '}·{' '}
              </span>
              {travelers}{' '}
              {travelers === 1
                ? 'traveler'
                : 'travelers'}
            </p>
          </div>

          <span className="my-trip-cover-index">
            TRAVELMATE JOURNAL · 01
          </span>
        </section>

        {/* =====================================================
            CONFIRMATION BANNER
        ====================================================== */}

        <div className="my-trip-banner">
          <div className="success-badge large">
            ✓ TRIP CONFIRMED
          </div>

          <div className="demo-trip-badge">
            DEMO TRIP
          </div>

          <p>
            This is a simulated project booking.
            No real reservation or payment was created.
          </p>
        </div>

        {/* =====================================================
            QUICK SUMMARY
        ====================================================== */}

        <div className="quick-summary-grid">
          <div className="summary-stat-card">
            <span
              className="stat-icon"
              aria-hidden="true"
            >
              STAY
            </span>

            <div>
              <small>HOTEL</small>
              <strong>{hotelName}</strong>
              <span>
                {requiredRooms} Rooms
              </span>
            </div>
          </div>

          <div className="summary-stat-card">
            <span
              className="stat-icon"
              aria-hidden="true"
            >
              RIDE
            </span>

            <div>
              <small>TRANSPORT</small>
              <strong>{transportName}</strong>
              <span>
                {selectedSeats.length} Seats
              </span>
            </div>
          </div>

          <div className="summary-stat-card">
            <span
              className="stat-icon"
              aria-hidden="true"
            >
              COST
            </span>

            <div>
              <small>TOTAL</small>
              <strong>
                {formatCurrency(totalTripCost)}
              </strong>
            </div>
          </div>

          <div className="summary-stat-card">
            <span
              className="stat-icon"
              aria-hidden="true"
            >
              WITH
            </span>

            <div>
              <small>TRAVELERS</small>
              <strong>
                {travelers} Travelers
              </strong>
            </div>
          </div>
        </div>        {/* =====================================================
            TRIP OVERVIEW
        ====================================================== */}

        <section className="my-trip-section">
          <div className="section-heading-row">
            <div>
              <span className="section-kicker">
                THE ESSENTIALS
              </span>

              <h2>Trip Overview</h2>
            </div>

            <span className="section-number">
              02
            </span>
          </div>

          <div className="overview-grid">
            <div className="overview-card">
              <span className="overview-label">
                FROM
              </span>

              <strong>{tripFrom}</strong>
            </div>

            <div className="overview-card">
              <span className="overview-label">
                DESTINATION
              </span>

              <strong>{destination}</strong>
            </div>

            <div className="overview-card">
              <span className="overview-label">
                TRAVEL DATE
              </span>

              <strong>{travelDate}</strong>
            </div>

            <div className="overview-card">
              <span className="overview-label">
                DURATION
              </span>

              <strong>{tripDuration}</strong>
            </div>

            <div className="overview-card">
              <span className="overview-label">
                TRAVELERS
              </span>

              <strong>
                {travelers}{' '}
                {travelers === 1
                  ? 'Person'
                  : 'People'}
              </strong>
            </div>

            <div className="overview-card">
              <span className="overview-label">
                SELECTED PLAN
              </span>

              <strong>{planName}</strong>
            </div>
          </div>
        </section>

        {/* =====================================================
            BOOKING INFORMATION
        ====================================================== */}

        <section className="my-trip-section booking-overview-section">
          <div className="section-heading-row">
            <div>
              <span className="section-kicker">
                CONFIRMED ARRANGEMENTS
              </span>

              <h2>Booking Information</h2>
            </div>

            <span className="booking-id-label">
              {bookingId}
            </span>
          </div>

          <div className="booking-overview-grid">
            {/* HOTEL */}

            <article className="booking-detail-card">
              <div className="booking-card-top">
                <div>
                  <span className="booking-card-kicker">
                    STAY
                  </span>

                  <h3>{hotelName}</h3>
                </div>

                <span className="booking-status">
                  CONFIRMED
                </span>
              </div>

              <div className="booking-detail-list">
                <div>
                  <span>Room</span>
                  <strong>{roomName}</strong>
                </div>

                <div>
                  <span>Rooms</span>
                  <strong>
                    {requiredRooms}
                  </strong>
                </div>

                <div>
                  <span>Nights</span>
                  <strong>
                    {tripNights}
                  </strong>
                </div>

                <div>
                  <span>Price / Night</span>
                  <strong>
                    {formatCurrency(
                      hotelNightPrice
                    )}
                  </strong>
                </div>

                <div className="booking-detail-total">
                  <span>Hotel Total</span>

                  <strong>
                    {formatCurrency(
                      hotelTotal
                    )}
                  </strong>
                </div>
              </div>
            </article>

            {/* TRANSPORT */}

            <article className="booking-detail-card">
              <div className="booking-card-top">
                <div>
                  <span className="booking-card-kicker">
                    JOURNEY
                  </span>

                  <h3>{transportName}</h3>
                </div>

                <span className="booking-status">
                  CONFIRMED
                </span>
              </div>

              <div className="booking-route-mini">
                <div>
                  <span>{tripFrom}</span>
                  <strong>
                    {transportDeparture}
                  </strong>
                </div>

                <span
                  className="route-arrow"
                  aria-hidden="true"
                >
                  →
                </span>

                <div>
                  <span>{destination}</span>
                  <strong>
                    {transportArrival}
                  </strong>
                </div>
              </div>

              <div className="booking-detail-list">
                <div>
                  <span>Type</span>
                  <strong>
                    {transportType}
                  </strong>
                </div>

                <div>
                  <span>Duration</span>
                  <strong>
                    {transportDuration}
                  </strong>
                </div>

                <div>
                  <span>Seats</span>
                  <strong>
                    {selectedSeats.join(', ')}
                  </strong>
                </div>

                <div className="booking-detail-total">
                  <span>Transport Total</span>

                  <strong>
                    {formatCurrency(
                      transportTotal
                    )}
                  </strong>
                </div>
              </div>
            </article>
          </div>
        </section>

        {/* =====================================================
            PAYMENT SUMMARY
        ====================================================== */}

        <section className="payment-summary-panel">
          <div className="payment-summary-heading">
            <div>
              <span className="section-kicker">
                PAYMENT
              </span>

              <h2>Payment Summary</h2>
            </div>

            <span className="payment-paid-badge">
              {paymentStatus.paymentStatus ||
                'PAID (DEMO)'}
            </span>
          </div>

          <div className="payment-summary-content">
            <div className="payment-line">
              <span>Hotel</span>

              <strong>
                {formatCurrency(hotelTotal)}
              </strong>
            </div>

            <div className="payment-line">
              <span>Transport</span>

              <strong>
                {formatCurrency(
                  transportTotal
                )}
              </strong>
            </div>

            <div className="payment-line payment-total-line">
              <span>Total Amount</span>

              <strong>
                {formatCurrency(
                  totalTripCost
                )}
              </strong>
            </div>

            <div className="payment-meta">
              <div>
                <span>
                  Payment Reference
                </span>

                <strong>
                  {paymentStatus.paymentReference ||
                    'PAY-DEMO-000000'}
                </strong>
              </div>

              <div>
                <span>Booking Status</span>

                <strong>
                  {paymentStatus.bookingStatus ||
                    'CONFIRMED (DEMO)'}
                </strong>
              </div>
            </div>
          </div>
        </section>

        {/* =====================================================
            JOURNEY MAP
        ====================================================== */}

        <section className="my-trip-section journey-map-section">
          <div className="section-heading-row">
            <div>
              <span className="section-kicker">
                THE ROUTE
              </span>

              <h2>Journey Map</h2>

              <p>
                Follow your route from{' '}
                <strong>{tripFrom}</strong> to{' '}
                <strong>{destination}</strong>.
              </p>
            </div>

            <span className="section-number">
              03
            </span>
          </div>

          <div className="journey-map-wrapper">
            {hasJourneyData || mapRoute ? (
              <AsyncJourneyMap
                origin={tripFrom}
                destination={destination}
                routeData={mapRoute}
                stops={itineraryLocations}
              />
            ) : (
              <div className="journey-map-placeholder">
                <div className="journey-map-placeholder-content">
                  <span className="map-placeholder-icon">
                    MAP
                  </span>

                  <h3>
                    Your journey route
                  </h3>

                  <p>
                    Route information will appear
                    here once your trip data is
                    available.
                  </p>

                  <div className="journey-map-route-preview">
                    <span>{tripFrom}</span>

                    <span
                      className="journey-map-line"
                      aria-hidden="true"
                    />

                    <span>
                      {destination}
                    </span>
                  </div>
                </div>
              </div>
            )}
          </div>
        </section>

        {/* =====================================================
            ITINERARY
        ====================================================== */}

        <section className="my-trip-section itinerary-section">
          <div className="section-heading-row">
            <div>
              <span className="section-kicker">
                DAY BY DAY
              </span>

              <h2>Your Itinerary</h2>

              <p>
                A simple timeline for the journey.
              </p>
            </div>

            <span className="section-number">
              04
            </span>
          </div>

          <div className="itinerary-timeline">
            {itineraryItems.map(
              (item, index) => (
                <article
                  className="itinerary-day"
                  key={`${item.day}-${index}`}
                >
                  <div className="itinerary-marker">
                    <span>
                      {String(index + 1).padStart(
                        2,
                        '0'
                      )}
                    </span>
                  </div>

                  <div className="itinerary-content">
                    <div className="itinerary-day-heading">
                      <span className="itinerary-day-label">
                        {item.day}
                      </span>

                      <h3>
                        {item.title}
                      </h3>
                    </div>

                    <ul>
                      {item.bullets?.map(
                        (bullet, bulletIndex) => (
                          <li
                            key={`${index}-${bulletIndex}`}
                          >
                            {bullet}
                          </li>
                        )
                      )}
                    </ul>
                  </div>
                </article>
              )
            )}
          </div>
        </section>

        {/* =====================================================
            HOTEL & TRANSPORT SUMMARY
        ====================================================== */}

        <section className="my-trip-section">
          <div className="section-heading-row">
            <div>
              <span className="section-kicker">
                YOUR ARRANGEMENTS
              </span>

              <h2>Stay & Travel</h2>
            </div>

            <span className="section-number">
              05
            </span>
          </div>

          <div className="stay-travel-grid">
            <article className="stay-card">
              <div className="stay-card-image">
                <img
                  src={getDestinationImage(
                    destination
                  )}
                  alt={hotelName}
                />

                <span className="image-label">
                  HOTEL
                </span>
              </div>

              <div className="stay-card-content">
                <span className="section-kicker">
                  YOUR STAY
                </span>

                <h3>{hotelName}</h3>

                <p>
                  {roomName}
                </p>

                <div className="stay-card-details">
                  <span>
                    {requiredRooms} rooms
                  </span>

                  <span>
                    {tripNights} nights
                  </span>

                  <strong>
                    {formatCurrency(
                      hotelTotal
                    )}
                  </strong>
                </div>
              </div>
            </article>

            <article className="travel-card">
              <div className="travel-card-content">
                <span className="section-kicker">
                  YOUR RIDE
                </span>

                <h3>{transportName}</h3>

                <p>
                  {transportType}
                </p>

                <div className="travel-route-display">
                  <div>
                    <span>
                      {tripFrom}
                    </span>

                    <strong>
                      {transportDeparture}
                    </strong>
                  </div>

                  <div className="travel-route-arrow">
                    →
                  </div>

                  <div>
                    <span>
                      {destination}
                    </span>

                    <strong>
                      {transportArrival}
                    </strong>
                  </div>
                </div>

                <div className="travel-card-footer">
                  <span>
                    Seats:{' '}
                    {selectedSeats.join(', ')}
                  </span>

                  <strong>
                    {formatCurrency(
                      transportTotal
                    )}
                  </strong>
                </div>
              </div>
            </article>
          </div>
        </section>        {/* =====================================================
            BUDGET
        ====================================================== */}

        <section className="my-trip-section budget-section">
          <div className="section-heading-row">
            <div>
              <span className="section-kicker">
                THE NUMBERS
              </span>

              <h2>Budget Overview</h2>

              <p>
                Keep track of what your journey is
                costing.
              </p>
            </div>

            <span className="section-number">
              06
            </span>
          </div>

          <div className="budget-overview">
            <div className="budget-main-card">
              <div className="budget-main-top">
                <div>
                  <span className="budget-label">
                    TOTAL TRIP COST
                  </span>

                  <strong className="budget-total">
                    {formatCurrency(
                      totalTripCost
                    )}
                  </strong>
                </div>

                <div className="budget-plan-tag">
                  {planName}
                </div>
              </div>

              <div className="budget-progress">
                <div className="budget-progress-labels">
                  <span>
                    Spent
                  </span>

                  <span>
                    Budget:{' '}
                    {formatCurrency(
                      totalBudget
                    )}
                  </span>
                </div>

                <div className="budget-progress-track">
                  <div
                    className="budget-progress-fill"
                    style={{
                      width: `${Math.min(
                        100,
                        Math.max(
                          0,
                          totalBudget > 0
                            ? (totalTripCost /
                                totalBudget) *
                                100
                            : 0
                        )
                      )}%`,
                    }}
                  />
                </div>
              </div>

              <div className="budget-bottom-row">
                <span>
                  {remainingBudget >= 0
                    ? 'Remaining budget'
                    : 'Over budget'}
                </span>

                <strong>
                  {formatCurrency(
                    Math.abs(
                      remainingBudget
                    )
                  )}
                </strong>
              </div>
            </div>

            <div className="budget-breakdown-card">
              <span className="section-kicker">
                COST BREAKDOWN
              </span>

              <div className="budget-breakdown-list">
                <div className="budget-breakdown-item">
                  <div>
                    <span>Hotel</span>
                    <small>
                      {requiredRooms} rooms ·{' '}
                      {tripNights} nights
                    </small>
                  </div>

                  <strong>
                    {formatCurrency(
                      hotelTotal
                    )}
                  </strong>
                </div>

                <div className="budget-breakdown-item">
                  <div>
                    <span>Transport</span>
                    <small>
                      {selectedSeats.length}{' '}
                      seats
                    </small>
                  </div>

                  <strong>
                    {formatCurrency(
                      transportTotal
                    )}
                  </strong>
                </div>

                <div className="budget-breakdown-item total">
                  <div>
                    <span>Total</span>
                  </div>

                  <strong>
                    {formatCurrency(
                      totalTripCost
                    )}
                  </strong>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* =====================================================
            TRIP TIMELINE
        ====================================================== */}

        <section className="my-trip-section timeline-section">
          <div className="section-heading-row">
            <div>
              <span className="section-kicker">
                YOUR PROGRESS
              </span>

              <h2>Trip Timeline</h2>

              <p>
                From planning to confirmation,
                everything in one journey.
              </p>
            </div>

            <span className="section-number">
              07
            </span>
          </div>

          <div className="trip-progress-timeline">
            {timelineSteps.map(
              (step, index) => (
                <div
                  className="trip-progress-step"
                  key={step}
                >
                  <div className="timeline-step-marker">
                    <span>
                      {index < timelineSteps.length - 1
                        ? '✓'
                        : '●'}
                    </span>
                  </div>

                  <div className="timeline-step-content">
                    <span>
                      STEP{' '}
                      {String(index + 1).padStart(
                        2,
                        '0'
                      )}
                    </span>

                    <strong>{step}</strong>
                  </div>

                  {index <
                    timelineSteps.length - 1 && (
                    <div className="timeline-connector" />
                  )}
                </div>
              )
            )}
          </div>
        </section>

        {/* =====================================================
            VOICE TRANSLATOR
        ====================================================== */}

        <section className="voice-translator-section">
          <div className="voice-translator-heading">
            <div>
              <span className="section-kicker">
                TRAVEL ASSISTANT
              </span>

              <h2>Voice Translator</h2>

              <p>
                Speak naturally and translate useful
                travel phrases on the go.
              </p>
            </div>

            <span className="section-number">
              08
            </span>
          </div>

          <div className="voice-translator-grid">
            <div className="voice-input-panel">
              <label htmlFor="voice-text">
                Your message
              </label>

              <textarea
                id="voice-text"
                value={voiceText}
                onChange={(event) =>
                  setVoiceText(
                    event.target.value
                  )
                }
                placeholder="Type something or use the microphone..."
                rows={6}
              />

              <div className="voice-controls">
                <button
                  type="button"
                  className={`voice-record-button ${
                    voiceListening
                      ? 'listening'
                      : ''
                  }`}
                  onClick={handleVoiceInput}
                  disabled={voiceLoading}
                >
                  <span
                    className="voice-mic-icon"
                    aria-hidden="true"
                  >
                    {voiceListening
                      ? '■'
                      : '●'}
                  </span>

                  {voiceListening
                    ? 'Listening...'
                    : 'Speak'}
                </button>

                <select
                  value={targetLanguage}
                  onChange={(event) =>
                    setTargetLanguage(
                      event.target.value
                    )
                  }
                  aria-label="Target language"
                >
                  <option value="ta">
                    Tamil
                  </option>

                  <option value="hi">
                    Hindi
                  </option>

                  <option value="ml">
                    Malayalam
                  </option>

                  <option value="te">
                    Telugu
                  </option>

                  <option value="kn">
                    Kannada
                  </option>

                  <option value="fr">
                    French
                  </option>

                  <option value="de">
                    German
                  </option>

                  <option value="es">
                    Spanish
                  </option>
                </select>

                <button
                  type="button"
                  className="voice-translate-button"
                  onClick={
                    handleVoiceTranslate
                  }
                  disabled={
                    voiceLoading ||
                    !voiceText.trim()
                  }
                >
                  {voiceLoading
                    ? 'Translating...'
                    : 'Translate'}
                </button>
              </div>

              {voiceError && (
                <div className="voice-error">
                  {voiceError}
                </div>
              )}
            </div>

            <div className="voice-output-panel">
              <span className="section-kicker">
                TRANSLATED RESULT
              </span>

              {translatedText ? (
                <>
                  <div className="translated-text">
                    {translatedText}
                  </div>

                  {voiceAudioUrl && (
                    <div className="voice-audio-player">
                      <span>
                        Audio ready
                      </span>

                      <audio
                        controls
                        src={voiceAudioUrl}
                      />
                    </div>
                  )}
                </>
              ) : (
                <div className="voice-empty-state">
                  <span
                    className="voice-empty-icon"
                    aria-hidden="true"
                  >
                    TXT
                  </span>

                  <h3>
                    Translation appears here
                  </h3>

                  <p>
                    Enter a phrase, choose a
                    language, and translate it.
                  </p>
                </div>
              )}
            </div>
          </div>
        </section>

        {/* =====================================================
            EMERGENCY / SOS
        ====================================================== */}

        <section className="emergency-section">
          <div className="emergency-header">
            <div>
              <span className="section-kicker">
                SAFETY
              </span>

              <h2>Emergency Assistance</h2>

              <p>
                Get location-aware emergency
                assistance for your current trip.
              </p>
            </div>

            <span className="emergency-icon">
              SOS
            </span>
          </div>

          <div className="emergency-controls">
            <div className="emergency-select-group">
              <label htmlFor="emergency-type">
                Emergency type
              </label>

              <select
                id="emergency-type"
                value={emergencyType}
                onChange={(event) =>
                  setEmergencyType(
                    event.target.value
                  )
                }
                disabled={emergencyLoading}
              >
                <option value="Medical Emergency">
                  Medical Emergency
                </option>

                <option value="Police Emergency">
                  Police Emergency
                </option>

                <option value="Fire Emergency">
                  Fire Emergency
                </option>

                <option value="Accident">
                  Accident
                </option>

                <option value="Lost Traveler">
                  Lost Traveler
                </option>

                <option value="Other">
                  Other
                </option>
              </select>
            </div>

            <button
              type="button"
              className="emergency-btn"
              onClick={handleEmergency}
              disabled={emergencyLoading}
            >
              {emergencyLoading
                ? 'Finding Help...'
                : 'Get Emergency Help'}
            </button>
          </div>

          {emergencyError && (
            <div className="emergency-error">
              {emergencyError}
            </div>
          )}

          {emergencyResult && (
            <div className="emergency-result">
              <div className="emergency-result-header">
                <div>
                  <span className="section-kicker">
                    ASSISTANCE FOUND
                  </span>

                  <h3>
                    Emergency Support
                  </h3>
                </div>

                <span className="emergency-status">
                  ACTIVE
                </span>
              </div>

              <div className="emergency-result-content">
                {emergencyResult.message && (
                  <p className="emergency-message">
                    {emergencyResult.message}
                  </p>
                )}

                {emergencyResult.emergency_id && (
                  <div className="emergency-detail">
                    <span>
                      Emergency ID
                    </span>

                    <strong>
                      {
                        emergencyResult.emergency_id
                      }
                    </strong>
                  </div>
                )}

                {emergencyResult.destination && (
                  <div className="emergency-detail">
                    <span>
                      Destination
                    </span>

                    <strong>
                      {
                        emergencyResult.destination
                      }
                    </strong>
                  </div>
                )}

                {emergencyResult.emergency_type && (
                  <div className="emergency-detail">
                    <span>
                      Emergency Type
                    </span>

                    <strong>
                      {
                        emergencyResult.emergency_type
                      }
                    </strong>
                  </div>
                )}

                {emergencyResult.contacts &&
                  Array.isArray(
                    emergencyResult.contacts
                  ) && (
                    <div className="emergency-contacts">
                      <span className="section-kicker">
                        IMPORTANT CONTACTS
                      </span>

                      <div className="emergency-contact-grid">
                        {emergencyResult.contacts.map(
                          (
                            contact,
                            index
                          ) => (
                            <div
                              className="emergency-card-link"
                              key={`${contact.name || 'contact'}-${index}`}
                            >
                              <strong>
                                {contact.name ||
                                  contact.service ||
                                  'Emergency Service'}
                              </strong>

                              {contact.phone && (
                                <a
                                  href={`tel:${contact.phone}`}
                                >
                                  {contact.phone}
                                </a>
                              )}

                              {contact.description && (
                                <span>
                                  {
                                    contact.description
                                  }
                                </span>
                              )}
                            </div>
                          )
                        )}
                      </div>
                    </div>
                  )}

                {emergencyResult.card_url && (
                  <a
                    className="emergency-card-link"
                    href={
                      emergencyResult.card_url.startsWith(
                        'http'
                      )
                        ? emergencyResult.card_url
                        : `http://127.0.0.1:8000${emergencyResult.card_url}`
                    }
                    target="_blank"
                    rel="noreferrer"
                  >
                    Open Emergency Card
                  </a>
                )}
              </div>
            </div>
          )}
        </section>        {/* =====================================================
            DEMO NOTICE
        ====================================================== */}

        <section className="demo-notice">
          <div className="demo-notice-icon">
            DEMO
          </div>

          <div className="demo-notice-content">
            <span className="section-kicker">
              PROJECT DEMONSTRATION
            </span>

            <h3>
              This booking is a demonstration
            </h3>

            <p>
              TravelMate AI currently uses demo
              payment and booking confirmation.
              No real money was charged and no
              real-world reservation was created.
            </p>
          </div>
        </section>

        {/* =====================================================
            ACTIONS
        ====================================================== */}

        <section className="my-trip-actions">
          <button
            type="button"
            className="secondary-action-button"
            onClick={() =>
              navigate('/plans')
            }
          >
            ← Back to Plans
          </button>

          <button
            type="button"
            className="primary-action-button"
            onClick={() =>
              navigate('/trip-planner')
            }
          >
            Plan Another Trip →
          </button>
        </section>

        {/* =====================================================
            FOOTER
        ====================================================== */}

        <footer className="my-trip-footer">
          <div>
            <strong>
              TRAVELMATE AI
            </strong>

            <span>
              AI-powered travel planning
            </span>
          </div>

          <span>
            {bookingId}
          </span>
        </footer>
      </div>
    </div>
  );
}
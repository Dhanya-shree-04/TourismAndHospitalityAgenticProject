import { useMemo, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import AsyncJourneyMap from '../components/AsyncJourneyMap';
import Header from '../components/Header';
import { selectTripPlan } from '../services/api';
import { getBackendPlanForSelection, getDashboardPlans, readGeneratedPlanResponse, setSelectedPlanObject } from '../utils/planData';
import { extractTrafficRoute, getItineraryLocations, routeMatchesLocations } from '../utils/journeyMapData';
import { getDestinationImage } from '../utils/travelImages';

const formatCurrency = (value) => {
  if (value === null || value === undefined || value === '') {
    return 'Not provided';
  }

  const numeric = Number(value);
  if (!Number.isFinite(numeric)) {
    return 'Not provided';
  }

  return `₹${numeric.toLocaleString('en-IN')}`;
};

export default function PlanDetailsPage() {
  const navigate = useNavigate();
  const { planId } = useParams();
  const { plans: dashboardPlans, source } = getDashboardPlans();
  const [selectedPlanId, setSelectedPlanId] = useState(() => {
    try {
      return localStorage.getItem('travelmate-selected-plan');
    } catch {
      return null;
    }
  });
  const [selectionError, setSelectionError] = useState('');
  const [isSelecting, setIsSelecting] = useState(false);

  const effectivePlans = source === 'backend' ? dashboardPlans : dashboardPlans;

  const plan = useMemo(
    () => effectivePlans.find((item) => item.id === planId) ?? effectivePlans[0],
    [effectivePlans, planId]
  );

  if (!plan) {
    return (
      <div className="plan-details-page">
        <div className="plan-details-shell">
          <Header
            title="Your Selected Travel Plan"
            showBack
            backLabel="← Back to Plans"
            onBack={() => navigate('/plans')}
          />

          <div className="not-found-card">
            <h2>Plan not found</h2>
            <button type="button" className="primary-btn" onClick={() => navigate('/plans')}>
              Back to Plans
            </button>
          </div>
        </div>
      </div>
    );
  }

  const saveSelection = async () => {
    if (!plan?.isValid) {
      setSelectionError('This plan is currently unavailable.');
      return;
    }

    if (isSelecting) {
      return;
    }

    try {
      setIsSelecting(true);
      setSelectionError('');

      const liveResponse = getDashboardPlans().response;
      const payload = {
        trip_id: liveResponse?.trip_id,
        plan_id: plan.id,
        plan: getBackendPlanForSelection(plan, liveResponse),
        planner_result: liveResponse?.planner_result || {
          plans: effectivePlans.map((item) => ({
            ...item,
            plan_name: item.name || item.plan_name
          }))
        },
        validation_result: liveResponse?.validation_result || {
          validation_results: effectivePlans.map((item) => ({
            plan_name: item.name || item.plan_name,
            valid: item.isValid,
            errors: item.isValid ? [] : [item.invalidReason || 'Plan validation failed']
          }))
        }
      };

      const result = await selectTripPlan(payload);
      const selectedPlan = plan;

      if (result?.status !== 'success' && result?.selection_result?.status !== 'selected') {
        throw new Error('Unable to select this travel plan. Please try again.');
      }

      setSelectedPlanId(plan.id);
      setSelectedPlanObject(selectedPlan);

      try {
        localStorage.setItem('travelmate-selected-plan', plan.id);
      } catch {
        // no-op for privacy-restricted environments
      }

      navigate('/hotel-selection');
    } catch (error) {
      const message = error?.message || 'Unable to select this travel plan. Please try again.';
      setSelectionError(message.includes('unavailable') || message.includes('invalid') ? 'This plan is currently unavailable.' : 'Unable to select this travel plan. Please try again.');
    } finally {
      setIsSelecting(false);
    }
  };

  const isSelected = selectedPlanId === plan.id;
  const routeDetails = extractTrafficRoute(readGeneratedPlanResponse());
  const mapRoute = routeMatchesLocations(routeDetails, plan.from, plan.destination)
    ? routeDetails
    : null;
  const itineraryLocations = getItineraryLocations(plan.itinerary);

  return (
    <div className="plan-details-page">
      <div className="plan-details-shell">
        <Header
          title="Your Selected Travel Plan"
          showBack
          backLabel="← Back to Plans"
          onBack={() => navigate('/plans')}
        />

        <div className="plan-story-banner">
          <img src={getDestinationImage(plan.destination)} alt={`${plan.destination} landscape`} />
          <div>
            <span className="section-kicker">{plan.name} journey</span>
            <h1>{plan.from} <span aria-hidden="true">→</span> {plan.destination}</h1>
            <p>{plan.tripDuration} <span aria-hidden="true">·</span> {plan.travelers} {Number(plan.travelers) === 1 ? 'traveler' : 'travelers'} <span aria-hidden="true">·</span> {plan.travelDate}</p>
          </div>
          {!plan.isValid ? <div className="warning-banner">Plan needs attention</div> : null}
        </div>

        <section className="plan-journey-grid">
          <div className="plan-itinerary-column">
            <div className="section-head">
              <span className="section-kicker">Overview · Itinerary</span>
              <h3>Days made for the journey</h3>
            </div>
            <div className="timeline plan-story-timeline">
              {plan.itinerary.map((item, index) => {
                const label = typeof item === 'string'
                  ? item
                  : item?.label || item?.title || item?.name || `Day ${index + 1}`;
                const pieces = String(label).split(/\s*[—–-]\s*/);
                const dayLabel = pieces.length > 1 ? pieces.shift() : `DAY ${index + 1}`;
                return (
                  <article className="timeline-item" key={`${dayLabel}-${label}`}>
                    <div className="timeline-dot" />
                    <div className="timeline-content">
                      <span className="section-kicker">{dayLabel}</span>
                      <h4>{pieces.join(' — ') || label}</h4>
                      {typeof item === 'object' && item?.description ? <p>{item.description}</p> : null}
                      {typeof item === 'object' && item?.time ? <small>{item.time}</small> : null}
                    </div>
                  </article>
                );
              })}
            </div>
          </div>
          <div className="plan-map-column">
            <div className="section-head">
              <span className="section-kicker">The way there</span>
              <h3>{plan.from} to {plan.destination}</h3>
            </div>
            <AsyncJourneyMap
              origin={plan.from}
              destination={plan.destination}
              routeData={mapRoute}
              stops={itineraryLocations}
            />
          </div>
        </section>

        <div className="details-layout">
          <section className="detail-panel">
            <div className="section-row">
              <div>
                <span className="section-kicker">Plan Overview</span>
                <h2>{plan.name}</h2>
              </div>
            </div>

            <p className="plan-description-full">{plan.description}</p>

            <div className="trip-overview-grid">
              <div className="mini-stat">
                <span>From</span>
                <strong>{plan.from}</strong>
              </div>
              <div className="mini-stat">
                <span>Destination</span>
                <strong>{plan.destination}</strong>
              </div>
              <div className="mini-stat">
                <span>Travel Date</span>
                <strong>{plan.travelDate}</strong>
              </div>
              <div className="mini-stat">
                <span>Duration</span>
                <strong>{plan.tripDuration}</strong>
              </div>
              <div className="mini-stat">
                <span>Travelers</span>
                <strong>{plan.travelers}</strong>
              </div>
              <div className="mini-stat budget">
                <span>Estimated Budget</span>
                <strong>{formatCurrency(plan.estimatedBudget)}</strong>
              </div>
            </div>
          </section>

          <section className="detail-panel transport-panel">
            <div className="section-head">
              <span className="section-kicker">Transport</span>
              <h3>{plan.transport.type}</h3>
            </div>

            <div className="transport-hero">
              <div>
                <h4>{plan.transport.name}</h4>
                <p>
                  {(plan.transport.from ?? 'Not provided')} → {(plan.transport.to ?? 'Not provided')}
                </p>
              </div>
            </div>

            <div className="info-grid">
              <div className="info-item">
                <span>Departure</span>
                <strong>{plan.transport.departure ?? 'Not provided'}</strong>
              </div>
              <div className="info-item">
                <span>Arrival</span>
                <strong>{plan.transport.arrival ?? 'Not provided'}</strong>
              </div>
              <div className="info-item">
                <span>Duration</span>
                <strong>{plan.transport.duration ?? 'Not provided'}</strong>
              </div>
              <div className="info-item price">
                <span>Price per traveler</span>
                <strong>{formatCurrency(plan.transport.pricePerTraveler)}</strong>
              </div>
            </div>

            <p className="seat-note">{plan.transport.seatLabel}</p>
          </section>

          <section className="detail-panel hotel-panel">
            <div className="section-head">
              <span className="section-kicker">Hotel</span>
              <h3>{plan.hotel.name}</h3>
            </div>

            <p className="hotel-description">{plan.hotel.description}</p>
            <div className="hotel-meta">
              <span>{plan.hotel.rating === null || plan.hotel.rating === undefined ? 'Rating: Not provided' : `Rating: ${plan.hotel.rating}`}</span>
              <span>{formatCurrency(plan.hotel.pricePerNight)} / night</span>
            </div>

            <p className="seat-note">{plan.hotel.availableRooms === null || plan.hotel.availableRooms === undefined ? 'Room availability not provided by backend' : `${plan.hotel.availableRooms} rooms available`}</p>

            <div className="room-types">
              <span className="section-kicker">Room types</span>
              <ul>
                {plan.hotel.roomTypes.length > 0 ? (
                  plan.hotel.roomTypes.map((room) => <li key={room}>{room}</li>)
                ) : (
                  <li>Not provided</li>
                )}
              </ul>
            </div>
          </section>

          <section className="detail-panel validation-panel">
            <div className="section-head">
              <span className="section-kicker">Validation</span>
              <h3>Plan Validation</h3>
            </div>

            <div className="validation-list detail-validation-list">
              {plan.validation.map((status) => (
                <span
                  key={status}
                  className={`validation-item ${status.includes('⚠') ? 'warning' : 'valid'}`}
                >
                  {status.replace(/^⚠️?\s*/, '')}
                </span>
              ))}
            </div>

            {!plan.isValid && plan.invalidReason ? (
              <p className="invalid-warning">{plan.invalidReason}</p>
            ) : null}
          </section>

          <section className="detail-panel price-panel">
            <div className="section-head">
              <span className="section-kicker">Price Summary</span>
              <h3>Travel budget</h3>
            </div>

            <div className="price-summary-list">
              <div className="price-row">
                <span>Hotel</span>
                <strong>{formatCurrency(plan.priceSummary.hotel)}</strong>
              </div>
              <div className="price-row">
                <span>Transport</span>
                <strong>{formatCurrency(plan.priceSummary.transport)}</strong>
              </div>
              <div className="price-row total">
                <span>Estimated Total</span>
                <strong>{formatCurrency(plan.priceSummary.estimatedTotal)}</strong>
              </div>
              <div className="price-row">
                <span>User Budget</span>
                <strong>{formatCurrency(plan.priceSummary.userBudget)}</strong>
              </div>
              <div className="price-row remaining">
                <span>Remaining Budget</span>
                <strong>{formatCurrency(plan.priceSummary.remainingBudget)}</strong>
              </div>
            </div>
          </section>
        </div>

        <div className="action-bar">
          {!plan.isValid ? (
            <div className="warning-banner">This plan is currently unavailable.</div>
          ) : (
            <button type="button" className="primary-btn" onClick={saveSelection} disabled={isSelecting}>
              {isSelecting ? 'Selecting your travel plan...' : 'Select This Plan'}
            </button>
          )}

          {selectionError ? <div className="warning-banner">{selectionError}</div> : null}

          {isSelected ? (
            <div className="selection-success large">
              <span>Plan selected successfully ✓</span>
              <button type="button" className="secondary-btn" onClick={() => navigate('/hotel-selection')}>
                Continue to Hotel Selection
              </button>
            </div>
          ) : null}
        </div>
      </div>
    </div>
  );
}

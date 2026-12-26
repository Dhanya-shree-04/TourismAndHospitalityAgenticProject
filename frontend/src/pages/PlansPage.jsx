import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Header from '../components/Header';
import { selectTripPlan } from '../services/api';
import { getBackendPlanForSelection, getDashboardPlans, setSelectedPlanObject } from '../utils/planData';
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

export default function PlansPage() {
  const navigate = useNavigate();
  const { plans, source } = getDashboardPlans();
  const [activePlanId, setActivePlanId] = useState(plans[0]?.id ?? '');
  const [selectedPlanId, setSelectedPlanId] = useState(null);
  const [selectionError, setSelectionError] = useState('');
  const [isSelecting, setIsSelecting] = useState(false);

  useEffect(() => {
    if (plans.length > 0) {
      setActivePlanId((currentValue) => currentValue || plans[0].id);
    }
  }, [plans]);

  const activePlan = plans.find((plan) => plan.id === activePlanId) ?? plans[0];

  const handleSelectPlan = async (plan) => {
    if (!plan.isValid) {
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
          plans: plans.map((item) => ({
            ...item,
            plan_name: item.name || item.plan_name
          }))
        },
        validation_result: liveResponse?.validation_result || {
          validation_results: plans.map((item) => ({
            plan_name: item.name || item.plan_name,
            valid: item.isValid,
            errors: item.isValid ? [] : [item.invalidReason || 'Plan validation failed']
          }))
        }
      };

      await selectTripPlan(payload);
      const selectedPlan = plan;

      setSelectedPlanId(plan.id);
      setSelectedPlanObject(selectedPlan);

      try {
        localStorage.setItem('travelmate-selected-plan', plan.id);
      } catch {
        // no-op for privacy-restricted environments
      }

      navigate('/hotel-selection');
    } catch (error) {
      setSelectionError(error?.message || 'Unable to select this travel plan. Please try again.');
    } finally {
      setIsSelecting(false);
    }
  };

  const handleContinue = () => {
    setSelectedPlanId(null);
    setActivePlanId(plans[0]?.id ?? '');
  };

  return (
    <div className="plans-page">
      <div className="page-shell">
        <Header
          title="Your Travel Plans"
          subtitle="Choose the plan that best matches your travel needs."
          showBack
          onBack={() => navigate('/trip-planner')}
        />

        {source === 'mock' ? <div className="demo-banner">Demo Data</div> : <div className="demo-banner">Live Backend Data</div>}
        {selectionError ? <div className="warning-banner" role="alert">{selectionError}</div> : null}

        <div className="plans-story-heading">
          <div>
            <h2>{plans[0]?.from} <span aria-hidden="true">→</span> {plans[0]?.destination}</h2>
          </div>
          <p>Three ways to make the same journey your own.</p>
        </div>

        <div className="plans-grid journey-options-grid">
          {plans.map((plan, index) => {
            const highlights = Array.isArray(plan.itinerary)
              ? plan.itinerary.slice(0, 2).map((item) => (
                  typeof item === 'string' ? item.replace(/^DAY\s*\d+\s*[-–—:]?\s*/i, '') : item?.label || item?.title
                )).filter(Boolean)
              : [];
            return (
              <article
                key={plan.id}
                className={`plan-card journey-option ${plan.id === activePlanId ? 'active' : ''} ${plan.isValid ? '' : 'invalid'}`}
              >
                <div className="plan-option-image">
                  <img
                    src={getDestinationImage(plan.destination, index)}
                    alt={`${plan.destination} scenery for ${plan.name}`}
                    loading="lazy"
                  />
                  <span className={`plan-number plan-number-${index}`}>{String(index + 1).padStart(2, '0')}</span>
                  <span className={`plan-status ${plan.isValid ? 'valid' : 'warning'}`}>
                    {plan.isValid ? 'Ready to explore' : 'Needs review'}
                  </span>
                </div>
                <div className="journey-option-content">
                  <span className="section-kicker">{plan.name} journey</span>
                  <h2>{plan.from} <span aria-hidden="true">→</span> {plan.destination}</h2>
                  <p className="plan-description">{plan.description}</p>
                  <div className="journey-option-facts">
                    <span>{plan.tripDuration}</span>
                    <span>{plan.travelers} {Number(plan.travelers) === 1 ? 'traveler' : 'travelers'}</span>
                    <span>{plan.transport.type}</span>
                  </div>
                  {highlights.length ? (
                    <ul className="journey-option-highlights">
                      {highlights.map((highlight) => <li key={highlight}>{highlight}</li>)}
                    </ul>
                  ) : null}
                  <div className="journey-option-footer">
                    <div>
                      <small>Estimated trip</small>
                      <strong>{formatCurrency(plan.estimatedBudget)}</strong>
                    </div>
                    <div className="journey-option-actions">
                      <button
                        type="button"
                        className="secondary-btn"
                        disabled={isSelecting}
                        onClick={() => {
                          setActivePlanId(plan.id);
                          setSelectedPlanObject(plan);
                          navigate(`/plans/${plan.id}`);
                        }}
                      >
                        Explore journey <span aria-hidden="true">↗</span>
                      </button>
                      {plan.isValid ? (
                        <button
                          type="button"
                          className="plan-select-link"
                          disabled={isSelecting}
                          onClick={() => handleSelectPlan(plan)}
                        >
                          {isSelecting && selectedPlanId === plan.id ? 'Selecting…' : 'Choose this plan'}
                        </button>
                      ) : null}
                    </div>
                  </div>
                  {!plan.isValid && plan.invalidReason ? (
                    <p className="invalid-warning">{plan.invalidReason}</p>
                  ) : null}
                </div>
              </article>
            );
          })}
        </div>
      </div>
    </div>
  );
}

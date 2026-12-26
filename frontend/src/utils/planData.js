import { mockPlans } from '../data/mockPlans';

export const GENERATED_PLAN_RESPONSE_KEY = 'travelmate-generated-plan-response';

export const SELECTED_PLAN_OBJECT_KEY = 'travelmate-selected-plan-object';


const normalizeNumber = (value) => {
  if (value === null || value === undefined || value === '') {
    return 0;
  }

  const parsed = Number(String(value).replace(/[^\d.-]/g, ''));

  return Number.isFinite(parsed) ? parsed : 0;
};


const capitalize = (value) => {
  if (!value) {
    return 'Plan';
  }

  return String(value)
    .trim()
    .toLowerCase()
    .replace(/(^\w|\s\w)/g, (match) => match.toUpperCase());
};


const slugify = (value, index) => {
  const base = String(value || `plan-${index + 1}`)
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');

  return base || `plan-${index + 1}`;
};


const extractTransportName = (transportText, fallback) => {
  if (!transportText) {
    return fallback || 'Transport';
  }

  const cleaned = String(transportText).split(',')[0].trim();

  return cleaned || fallback || 'Transport';
};


const extractHotelName = (hotelText, fallback) => {
  if (!hotelText) {
    return fallback || 'Hotel';
  }

  const cleaned = String(hotelText).split(',')[0].trim();

  return cleaned || fallback || 'Hotel';
};


export function readGeneratedPlanResponse() {
  try {
    const raw = window.sessionStorage.getItem(GENERATED_PLAN_RESPONSE_KEY);

    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}


export function saveGeneratedPlanResponse(response) {
  try {
    window.sessionStorage.setItem(
      GENERATED_PLAN_RESPONSE_KEY,
      JSON.stringify(response)
    );
  } catch {
    // no-op for restricted storage
  }
}


const parseCurrencyValue = (value) => {
  if (value === null || value === undefined || value === '') {
    return null;
  }

  const clean = String(value).replace(/[^\d.-]/g, '');

  const parsed = Number(clean);

  return Number.isFinite(parsed) ? parsed : null;
};


const normalizeTextValue = (value, fallback = 'Not provided') => {
  const text = String(value ?? '').trim();

  return text || fallback;
};


const normalizeBackendTransport = (
  value,
  preference,
  options = []
) => {
  const text = String(value ?? '').trim();

  const mode = String(preference || text)
    .trim()
    .toLowerCase();

  const option = options.find((item) => {
    const name = String(item?.name || '')
      .trim()
      .toLowerCase();

    return name && text.toLowerCase().includes(name);
  });

  const type =
    option?.transport_type ||
    (mode.includes('bus')
      ? 'Bus'
      : mode.includes('train') || mode.includes('rail')
        ? 'Train'
        : mode.includes('flight') || mode.includes('air')
          ? 'Flight'
          : mode.includes('car') || mode.includes('drive')
            ? 'Car'
            : preference
              ? capitalize(preference)
              : 'Transport');

  const icon =
    type === 'Bus'
      ? '🚌'
      : type === 'Train'
        ? '🚆'
        : type === 'Flight'
          ? '✈️'
          : type === 'Car'
            ? '🚗'
            : '🚏';

  return {
    type,
    icon,

    name:
      option?.name ||
      text ||
      'Transport details not provided by backend',

    from: option?.from || null,

    to: option?.to || null,

    departure: option?.departure || null,

    arrival: option?.arrival || null,

    duration: option?.duration || null,

    pricePerTraveler: option?.price ?? null,

    availableSeats: option?.seats ?? null,

    seatLabel: option
      ? `${option.seats ?? 0} seats listed by the transport provider.`
      : 'Transport details are summarized in the backend response as text.'
  };
};


const normalizeBackendHotel = (
  value,
  details,
  hotels = []
) => {
  const text = String(value ?? '').trim();

  const hotel =
    details ||
    hotels.find((item) => {
      const name = String(item?.name || '')
        .trim()
        .toLowerCase();

      return name && text.toLowerCase().includes(name);
    });

  const roomTypes = Array.isArray(hotel?.room_types)
    ? hotel.room_types
    : [];

  return {
    name:
      hotel?.name ||
      text ||
      'Hotel details not provided by backend',

    description:
      hotel?.description ||
      text ||
      'No hotel information was returned by the backend.',

    type: 'Hotel',

    pricePerNight:
      hotel?.price_per_night ?? null,

    rating:
      hotel?.rating ?? null,

    availableRooms:
      hotel?.available_rooms ?? null,

    roomTypes: roomTypes
      .map((room) =>
        typeof room === 'string'
          ? room
          : room?.name
      )
      .filter(Boolean)
  };
};


export function normalizeBackendPlans(response) {
  const tripData = response?.trip_data || {};

  const plannerResult =
    response?.planner_result || {};

  const validationResult =
    response?.validation_result || {};

  const backendPlans =
    Array.isArray(plannerResult.plans)
      ? plannerResult.plans
      : [];

  const specialistResults =
    response?.coordinator_result ||
    response?.specialist_results ||
    {};

  const hotelOptions =
    specialistResults?.hotel?.hotels || [];

  const transportOptions =
    specialistResults?.transport?.options || [];

  const planValidations =
    validationResult?.validation_results || [];


  if (!backendPlans.length) {
    return [];
  }


  const validationMessages = [];

  if (validationResult?.message) {
    validationMessages.push(
      validationResult.message
    );
  }

  if (
    Array.isArray(validationResult?.errors) &&
    validationResult.errors.length > 0
  ) {
    validationMessages.push(
      ...validationResult.errors.map(
        (error) => `⚠️ ${String(error)}`
      )
    );
  }

  if (validationMessages.length === 0) {
    validationMessages.push(
      '✓ Plan generated successfully'
    );
  }


  const planOrder = [
    'Budget',
    'Comfort',
    'Premium'
  ];


  return backendPlans
    .map((plan, index) => {
      const planName =
        plan.plan_name ||
        plan.name ||
        `Plan ${index + 1}`;

      const normalizedName =
        String(planName)
          .replace(/\s*Plan$/i, '')
          .trim() ||
        `Plan ${index + 1}`;

      const description =
        String(plan.description || '').trim() ||
        'Travel plan generated from the backend API.';

      const estimatedBudget =
        normalizeNumber(
          plan.estimated_budget ||
          plan.estimatedBudget ||
          plan.total_cost ||
          plan.totalCost ||
          0
        );

      const travelers =
        Number(
          tripData.number_of_travelers ||
          tripData.travelers ||
          1
        );

      const userBudget =
        normalizeNumber(
          tripData.budget || 0
        );


      const transportInfo =
        normalizeBackendTransport(
          plan.transport,
          tripData.transport_preference ||
            tripData.transport,
          transportOptions
        );


      const hotelInfo =
        normalizeBackendHotel(
          plan.hotel,
          plan.hotel_details,
          hotelOptions
        );


      const validation =
        planValidations.find(
          (item) =>
            String(
              item?.plan_name ||
              item?.name ||
              ''
            ).toLowerCase() ===
            String(planName).toLowerCase()
        );


      const planIsValid =
        validation?.valid ??
        validation?.is_valid ??
        validation?.status === 'valid';


      const planValidationMessages =
        Array.isArray(validation?.checks)
          ? validation.checks.map(
              (check) =>
                `${
                  check.status === 'WARNING'
                    ? '⚠️'
                    : check.status === 'PASS'
                      ? '✓'
                      : '✕'
                } ${check.check_name}: ${check.message}`
            )
          : validation?.errors?.map(
              (error) => `⚠️ ${error}`
            ) || validationMessages;


      const itinerary =
        Array.isArray(plan.itinerary) &&
        plan.itinerary.length > 0
          ? plan.itinerary
          : [description];


      return {
        id: slugify(
          normalizedName,
          index
        ),

        name: normalizedName,

        shortName:
          normalizedName.toUpperCase(),

        description,

        from:
          tripData.from_location ||
          tripData.from ||
          'N/A',

        destination:
          tripData.destination ||
          'N/A',

        travelDate:
          tripData.travel_date ||
          tripData.travelDate ||
          'N/A',

        tripDuration:
          `${tripData.duration || itinerary.length || 1} Days`,

        travelers,

        estimatedBudget,

        userBudget,


        // ==============================
        // TRANSPORT DETAILS
        // ==============================

        transport: {
          type: transportInfo.type,

          icon: transportInfo.icon,

          name:
            normalizeTextValue(
              transportInfo.name
            ),

          from:
            transportInfo.from ||
            tripData.from_location ||
            tripData.from ||
            null,

          to:
            transportInfo.to ||
            tripData.destination ||
            null,

          departure:
            transportInfo.departure ||
            null,

          arrival:
            transportInfo.arrival ||
            null,

          duration:
            transportInfo.duration ||
            null,

          pricePerTraveler:
            transportInfo.pricePerTraveler ??
            null,

          availableSeats:
            transportInfo.availableSeats ??
            null,

          seatLabel:
            transportInfo.seatLabel
        },


        // ==============================
        // HOTEL DETAILS
        // ==============================

        hotel: {
          name:
            normalizeTextValue(
              hotelInfo.name
            ),

          description:
            normalizeTextValue(
              hotelInfo.description
            ),

          type:
            hotelInfo.type,

          pricePerNight:
            hotelInfo.pricePerNight ??
            null,

          rating:
            hotelInfo.rating ??
            null,

          availableRooms:
            hotelInfo.availableRooms ??
            null,

          roomTypes:
            hotelInfo.roomTypes ||
            []
        },


        itinerary,

        validation:
          planValidationMessages,

        priceSummary: {
          hotel:
            hotelInfo.pricePerNight,

          transport:
            transportInfo.pricePerTraveler,

          estimatedTotal:
            estimatedBudget,

          userBudget,

          remainingBudget:
            Math.max(
              userBudget -
                estimatedBudget,
              0
            )
        },

        isValid:
          planIsValid === true,

        invalidReason:
          validation?.errors?.join(', ') ||
          (
            planIsValid === false
              ? 'Plan validation failed.'
              : ''
          ),

        source: 'backend'
      };
    })


    .sort((left, right) => {
      const leftIndex =
        planOrder.indexOf(
          left.name
        );

      const rightIndex =
        planOrder.indexOf(
          right.name
        );

      const fallback =
        leftIndex === -1
          ? Number.MAX_SAFE_INTEGER
          : leftIndex;

      const rightFallback =
        rightIndex === -1
          ? Number.MAX_SAFE_INTEGER
          : rightIndex;

      return (
        fallback -
          rightFallback ||
        left.name.localeCompare(
          right.name
        )
      );
    });
}


export function getDashboardPlans() {
  const liveResponse =
    readGeneratedPlanResponse();

  const dashboardPlans =
    normalizeBackendPlans(
      liveResponse
    );


  if (dashboardPlans.length > 0) {
    return {
      plans: dashboardPlans,

      source: 'backend',

      response: liveResponse,

      label: 'Live Backend Data'
    };
  }


  return {
    plans: mockPlans,

    source: 'mock',

    response: null,

    label: 'Demo Data'
  };
}


export function getBackendPlanForSelection(
  plan,
  response
) {
  const backendPlans =
    response?.planner_result?.plans;

  const normalizedName =
    String(plan?.name || '')
      .trim()
      .toLowerCase();

  const backendPlan =
    Array.isArray(backendPlans)
      ? backendPlans.find(
          (item) =>
            String(
              item?.plan_name ||
              item?.name ||
              ''
            )
              .replace(
                /\s*Plan$/i,
                ''
              )
              .trim()
              .toLowerCase() ===
            normalizedName
        )
      : null;


  return (
    backendPlan || {
      ...plan,
      plan_name: plan?.name
    }
  );
}


export function setSelectedPlanObject(plan) {
  try {
    window.localStorage.setItem(
      SELECTED_PLAN_OBJECT_KEY,
      JSON.stringify(plan)
    );
  } catch {
    // no-op for privacy-restricted environments
  }
}


export function getSelectedPlanObject() {
  try {
    const raw =
      window.localStorage.getItem(
        SELECTED_PLAN_OBJECT_KEY
      );

    return raw
      ? JSON.parse(raw)
      : null;
  } catch {
    return null;
  }
}
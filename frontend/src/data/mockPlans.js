export const mockPlans = [
  {
    id: 'budget',
    name: 'Budget Plan',
    shortName: 'BUDGET PLAN',
    description: 'Value-focused travel plan with practical accommodation and transport.',
    from: 'Chennai',
    destination: 'Kerala',
    travelDate: '20 Sep 2026',
    tripDuration: '3 Days',
    travelers: 4,
    estimatedBudget: 45000,
    userBudget: 60000,
    transport: {
      type: 'Bus',
      icon: '🚌',
      name: 'TNSTC Express',
      from: 'Chennai',
      to: 'Kerala',
      departure: '06:00 AM',
      arrival: '01:00 PM',
      duration: '7 hours',
      pricePerTraveler: 450,
      availableSeats: 45,
      seatLabel: '45 seats available'
    },
    hotel: {
      name: 'KTDC Water Scapes Kumarakom',
      description: 'A serene lakeside stay with family-friendly rooms and a calm Kerala atmosphere.',
      type: 'Resort',
      pricePerNight: 3500,
      rating: 4.2,
      availableRooms: 5,
      roomTypes: ['Lake View Cottage', 'Standard Room']
    },
    itinerary: [
      'DAY 1 — Arrival and local exploration',
      'DAY 2 — Sightseeing and food experience',
      'DAY 3 — Relaxation and departure planning'
    ],
    validation: [
      '✓ Budget within limit',
      '✓ Hotel available',
      '✓ Room availability',
      '✓ Transport available',
      '✓ Seat availability',
      '✓ Route feasible',
      '✓ Weather compatible',
      '✓ Itinerary duration valid'
    ],
    priceSummary: {
      hotel: 10500,
      transport: 1800,
      estimatedTotal: 45000,
      userBudget: 60000,
      remainingBudget: 15000
    },
    isValid: true
  },
  {
    id: 'comfort',
    name: 'Comfort Plan',
    shortName: 'COMFORT PLAN',
    description: 'Balanced travel plan combining comfort and reasonable cost.',
    from: 'Chennai',
    destination: 'Kerala',
    travelDate: '20 Sep 2026',
    tripDuration: '3 Days',
    travelers: 4,
    estimatedBudget: 54000,
    userBudget: 60000,
    transport: {
      type: 'Train',
      icon: '🚆',
      name: 'Intercity Express',
      from: 'Chennai',
      to: 'Kerala',
      departure: '06:15 AM',
      arrival: '01:30 PM',
      duration: '7 hours 15 minutes',
      pricePerTraveler: 520,
      availableSeats: 32,
      seatLabel: '32 seats available'
    },
    hotel: {
      name: 'The Fern Kochi',
      description: 'A polished city stay ideal for a comfortable, well-connected short getaway.',
      type: 'Boutique Hotel',
      pricePerNight: 4200,
      rating: 4.3,
      availableRooms: 8,
      roomTypes: ['Deluxe Room', 'Family Suite']
    },
    itinerary: [
      'DAY 1 — Arrival and city exploration',
      'DAY 2 — Heritage walk and local dining',
      'DAY 3 — Relaxed return journey'
    ],
    validation: [
      '✓ Budget within limit',
      '✓ Hotel available',
      '✓ Room availability',
      '✓ Transport available',
      '✓ Seat availability',
      '✓ Route feasible',
      '✓ Weather compatible',
      '✓ Itinerary duration valid'
    ],
    priceSummary: {
      hotel: 12600,
      transport: 2080,
      estimatedTotal: 54000,
      userBudget: 60000,
      remainingBudget: 6000
    },
    isValid: true
  },
  {
    id: 'premium',
    name: 'Premium Plan',
    shortName: 'PREMIUM PLAN',
    description: 'Premium travel experience with higher-comfort accommodation.',
    from: 'Chennai',
    destination: 'Kerala',
    travelDate: '20 Sep 2026',
    tripDuration: '3 Days',
    travelers: 4,
    estimatedBudget: 66000,
    userBudget: 60000,
    transport: {
      type: 'Train',
      icon: '🚆',
      name: 'Tourist Express',
      from: 'Chennai',
      to: 'Kerala',
      departure: '05:30 AM',
      arrival: '12:30 PM',
      duration: '7 hours',
      pricePerTraveler: 600,
      availableSeats: 18,
      seatLabel: '18 seats available'
    },
    hotel: {
      name: 'Kumarakom Lake Resort',
      description: 'Luxury lakefront escape with premium rooms, scenic views, and relaxed hospitality.',
      type: 'Luxury Resort',
      pricePerNight: 12500,
      rating: 4.8,
      availableRooms: 3,
      roomTypes: ['Lake View Suite', 'Luxury Villa']
    },
    itinerary: [
      'DAY 1 — Luxury arrival and lakeside evening',
      'DAY 2 — Scenic sightseeing and spa retreat',
      'DAY 3 — Premium farewell experience'
    ],
    validation: [
      '✓ Hotel available',
      '✓ Room availability',
      '✓ Transport available',
      '✓ Seat availability',
      '✓ Route feasible',
      '✓ Weather compatible',
      '✓ Itinerary duration valid',
      '⚠️ Budget exceeds your selected budget.'
    ],
    priceSummary: {
      hotel: 37500,
      transport: 2400,
      estimatedTotal: 66000,
      userBudget: 60000,
      remainingBudget: -6000
    },
    invalidReason: 'Budget exceeds your selected budget.',
    isValid: false
  }
];

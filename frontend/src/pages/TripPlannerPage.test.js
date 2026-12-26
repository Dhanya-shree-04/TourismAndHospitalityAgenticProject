import test from 'node:test';
import assert from 'node:assert/strict';
import { extractTripDataFromMessage } from './TripPlannerPage.jsx';

test('extractTripDataFromMessage keeps only explicit trip details from a full travel message', () => {
  const data = extractTripDataFromMessage(
    'I want to go to Paris from Delhi on 20 July 2025 for 5 days with 2 people and a budget of ₹30000. We prefer a family trip.'
  );

  assert.deepEqual(data, {
    destination: 'Paris',
    from: 'Delhi',
    travelDate: '20 July 2025',
    duration: '5',
    travelers: '2',
    budget: '30000',
    preferences: 'Family'
  });
});

test('extractTripDataFromMessage does not treat a generic intro as a destination', () => {
  const data = extractTripDataFromMessage('Tell me about your travel plan.');

  assert.deepEqual(data, {});
});

test('extractTripDataFromMessage accepts a standalone numeric budget value', () => {
  const data = extractTripDataFromMessage('15000');

  assert.deepEqual(data, {
    budget: '15000'
  });
});

test('extractTripDataFromMessage recognizes direct hotel preference labels', () => {
  const data = extractTripDataFromMessage('Premium');

  assert.deepEqual(data, {
    hotel: 'Premium'
  });
});

test('extractTripDataFromMessage accepts no special requirements as a valid answer', () => {
  const data = extractTripDataFromMessage('No');

  assert.deepEqual(data, {
    specialRequirements: 'none'
  });
});

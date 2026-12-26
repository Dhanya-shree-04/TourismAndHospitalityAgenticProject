import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import AvailabilityPage from './pages/AvailabilityPage';
import BookingPage from './pages/BookingPage';
import ConfirmationPage from './pages/ConfirmationPage';
import HotelSelectionPage from './pages/HotelSelectionPage';
import LandingPage from './pages/LandingPage';
import MyTripPage from './pages/MyTripPage';
import PaymentPage from './pages/PaymentPage';
import PlanDetailsPage from './pages/PlanDetailsPage';
import PlansPage from './pages/PlansPage';
import TransportSelectionPage from './pages/TransportSelectionPage';
import TripPlannerPage from './pages/TripPlannerPage';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/trip-planner" element={<TripPlannerPage />} />
        <Route path="/plans" element={<PlansPage />} />
        <Route path="/plans/:planId" element={<PlanDetailsPage />} />
        <Route path="/hotel-selection" element={<HotelSelectionPage />} />
        <Route path="/transport-selection" element={<TransportSelectionPage />} />
        <Route path="/availability" element={<AvailabilityPage />} />
        <Route path="/booking" element={<BookingPage />} />
        <Route path="/payment" element={<PaymentPage />} />
        <Route path="/confirmation" element={<ConfirmationPage />} />
        <Route path="/my-trip" element={<MyTripPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}

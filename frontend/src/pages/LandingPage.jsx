import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';

const features = [
  'Smart Trip Planning',
  'Weather & Route Intelligence',
  'Hotel & Transport Selection',
  'Budget Validation',
  'Easy Booking & Confirmation'
];

const destinations = [
  {
    name: 'Ooty',
    note: 'Hill station',
    image: 'photo-1464822759023-fed622ff2c3b'
  },
  {
    name: 'Kodaikanal',
    note: 'Lakeside trails',
    image: 'photo-1470770841072-f978cf4d019e'
  },
  {
    name: 'Munnar',
    note: 'Tea country',
    image: 'photo-1500530855697-b586d89ba3ee'
  },
  {
    name: 'Coimbatore',
    note: 'Gateway to the hills',
    image: 'photo-1519681393784-d120267933ba'
  }
];

export default function LandingPage() {
  const navigate = useNavigate();
  const [destinationQuery, setDestinationQuery] = useState('');

  return (
    <div className="landing-page">
      <header className="topbar">
        <Link to="/" className="brand-wrap" aria-label="TravelMate AI home">
          <div className="brand-mark" aria-hidden="true">T</div>
          <span>TravelMate AI</span>
        </Link>
        <nav className="nav" aria-label="Main navigation">
          <Link to="/" aria-current="page">Home</Link>
          <Link to="/trip-planner">Trip planner</Link>
          <Link to="/my-trip">My trip</Link>
        </nav>
      </header>

      <main>
        <section className="landing-cover">
          <div className="landing-cover-copy">
            <span className="eyebrow">Journeys with room to breathe</span>
            <h1>Discover<br />your next journey.</h1>
            <p>Plan with care. Travel a little lighter. Let the best parts of the journey unfold.</p>
          </div>
          <form
            className="landing-search"
            onSubmit={(event) => {
              event.preventDefault();
              const query = destinationQuery.trim();
              navigate(query ? `/trip-planner?destination=${encodeURIComponent(query)}` : '/trip-planner');
            }}
          >
            <label htmlFor="destination-search">Where are you going?</label>
            <input
              id="destination-search"
              type="search"
              value={destinationQuery}
              onChange={(event) => setDestinationQuery(event.target.value)}
              placeholder="A city, coast or mountain town"
            />
            <button type="submit" className="primary-btn">
              Plan a journey <span aria-hidden="true">↗</span>
            </button>
          </form>
          <div className="landing-cover-caption">
            <span>Western Ghats, South India</span>
            <span>01 / FIND YOUR WAY</span>
          </div>
        </section>

        <section className="landing-shortcuts" aria-label="Start exploring">
          <Link to="/trip-planner"><span className="shortcut-index">01</span><strong>Plan a journey</strong><span>Start with a place in mind</span></Link>
          <Link to="/plans"><span className="shortcut-index">02</span><strong>Compare plans</strong><span>Find a pace that feels right</span></Link>
          <Link to="/hotel-selection"><span className="shortcut-index">03</span><strong>Find a stay</strong><span>Make room for a good night</span></Link>
          <Link to="/transport-selection"><span className="shortcut-index">04</span><strong>Choose your route</strong><span>See the way there</span></Link>
        </section>
      </main>

      <section id="features" className="features-section">
        <div className="section-heading">
          <div>
            <span className="eyebrow">Places worth the detour</span>
            <h2>Find your kind of elsewhere.</h2>
          </div>
          <Link to="/trip-planner" className="text-link">Plan your own route <span aria-hidden="true">↗</span></Link>
        </div>

        <div className="destination-grid">
          {destinations.map((destination, index) => (
            <Link
              className="destination-tile"
              to={`/trip-planner?destination=${encodeURIComponent(destination.name)}`}
              key={destination.name}
            >
              <img
                src={`https://images.unsplash.com/${destination.image}?auto=format&fit=crop&w=900&q=82`}
                alt={`${destination.name} landscape`}
                loading="lazy"
              />
              <span className="destination-number">{String(index + 1).padStart(2, '0')}</span>
              <span className="destination-copy"><strong>{destination.name}</strong><small>{destination.note}</small></span>
            </Link>
          ))}
        </div>
      </section>

      <section className="features-section travel-features">
        <div className="section-heading">
          <div>
            <span className="eyebrow">Considered from every side</span>
            <h2>A little less searching. A lot more being there.</h2>
          </div>
        </div>
        <div className="feature-grid">
          {features.map((feature, index) => (
            <div className="feature-card" key={feature}>
              <div className="feature-icon">{String(index + 1).padStart(2, '0')}</div>
              <h3>{feature}</h3>
            </div>
          ))}
        </div>
      </section>

      <section id="about" className="approach-section">
        <div>
          <span className="eyebrow">Made for the way you travel</span>
          <h2>Less searching.<br /><em>More being there.</em></h2>
        </div>
        <p>
          Your preferences guide the plan. Compare real options, make each choice
          yourself, and keep the whole journey close at hand—from the first idea to
          your trip summary.
        </p>
        <Link to="/trip-planner" className="text-link">Find your way there <span aria-hidden="true">↗</span></Link>
      </section>
    </div>
  );
}

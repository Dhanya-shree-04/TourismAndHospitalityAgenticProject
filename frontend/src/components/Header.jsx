import { Link, useLocation } from 'react-router-dom';

export default function Header({ title, subtitle, showBack, onBack, backLabel = '← Back' }) {
  const { pathname } = useLocation();

  return (
    <header className="planner-header">
      <Link to="/" className="header-brand" aria-label="TravelMate AI home">
        <div className="brand-mark" aria-hidden="true">T</div>
        <div className="brand-text-block">
          <span className="brand-name">TravelMate AI</span>
          {subtitle ? <span className="header-subtitle">{subtitle}</span> : null}
        </div>
      </Link>

      <nav className="journey-nav" aria-label="Main navigation">
        <Link to="/" aria-current={pathname === '/' ? 'page' : undefined}>Home</Link>
        <Link to="/trip-planner" aria-current={pathname === '/trip-planner' ? 'page' : undefined}>Trip planner</Link>
        <Link to="/my-trip" aria-current={pathname === '/my-trip' ? 'page' : undefined}>My trip</Link>
      </nav>

      {showBack ? (
        <button type="button" className="back-button" onClick={onBack} aria-label={backLabel.replace(/^←\s*/, '')}>
          {backLabel}
        </button>
      ) : null}

      {title ? <h1 className="header-title">{title}</h1> : null}
    </header>
  );
}

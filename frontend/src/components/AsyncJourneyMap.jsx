import { lazy, Suspense } from 'react';

const JourneyMap = lazy(() => import('./JourneyMap'));

export default function AsyncJourneyMap(props) {
  return (
    <Suspense
      fallback={
        <div className="journey-map-loading" role="status">
          Preparing your journey map…
        </div>
      }
    >
      <JourneyMap {...props} />
    </Suspense>
  );
}

import { useCallback, useState } from 'react';
import { planTrip } from './api';
import { RouteComparison } from './components/RouteComparison';
import { RouteMap } from './components/RouteMap';
import { TripForm } from './components/TripForm';
import type { PlanResponse, TripFormValues } from './types';
import './App.css';

function App() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [plan, setPlan] = useState<PlanResponse | null>(null);
  const [visibleRoutes, setVisibleRoutes] = useState<Set<string>>(new Set());
  const [forecastHour, setForecastHour] = useState(0);

  const handleSubmit = useCallback(async (values: TripFormValues) => {
    setLoading(true);
    setError(null);
    try {
      const result = await planTrip(values);
      setPlan(result);
      setVisibleRoutes(new Set(result.routes.map((r) => r.id)));
      setForecastHour(0);
    } catch (e) {
      setPlan(null);
      setError(e instanceof Error ? e.message : 'Something went wrong');
    } finally {
      setLoading(false);
    }
  }, []);

  const toggleRoute = (id: string) => {
    setVisibleRoutes((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        if (next.size > 1) next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  };

  return (
    <div className="app">
      <header>
        <h1>Spotter Weather-Aware Truck Routing</h1>
        <p>Compare up to three routes by weather risk, load weight, and drive time.</p>
      </header>
      <main className="layout">
        <aside className="sidebar">
          <TripForm loading={loading} onSubmit={handleSubmit} />
          {error && <p className="error" role="alert">{error}</p>}
          {plan && (
            <RouteComparison
              plan={plan}
              visibleRoutes={visibleRoutes}
              onToggleRoute={toggleRoute}
            />
          )}
        </aside>
        <RouteMap
          plan={plan}
          visibleRoutes={visibleRoutes}
          forecastHour={forecastHour}
          onForecastHourChange={setForecastHour}
        />
      </main>
    </div>
  );
}

export default App;
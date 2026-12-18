import type { PlanResponse } from '../types';

interface Props {
  plan: PlanResponse;
  visibleRoutes: Set<string>;
  onToggleRoute: (id: string) => void;
}

function formatDuration(seconds: number): string {
  const h = Math.floor(seconds / 3600);
  const m = Math.round((seconds % 3600) / 60);
  return h > 0 ? `${h}h ${m}m` : `${m}m`;
}

export function RouteComparison({ plan, visibleRoutes, onToggleRoute }: Props) {
  return (
    <section className="route-panel">
      <h2>Routes</h2>
      <p className="recommendation">
        Recommended: <strong>{plan.recommended_route_id}</strong>
      </p>
      <table>
        <thead>
          <tr>
            <th>Show</th>
            <th>Route</th>
            <th>Distance</th>
            <th>Duration</th>
            <th>Severe mi</th>
            <th>High mi</th>
            <th>Avg risk</th>
          </tr>
        </thead>
        <tbody>
          {plan.routes.map((route) => {
            const rec = route.id === plan.recommended_route_id;
            return (
              <tr key={route.id} className={rec ? 'recommended' : ''}>
                <td>
                  <input
                    type="checkbox"
                    checked={visibleRoutes.has(route.id)}
                    onChange={() => onToggleRoute(route.id)}
                    aria-label={`Toggle ${route.id}`}
                  />
                </td>
                <td>{route.id}{rec ? ' ★' : ''}</td>
                <td>{route.summary.distance_miles} mi</td>
                <td>{formatDuration(route.summary.duration_seconds)}</td>
                <td>{route.summary.severe_miles}</td>
                <td>{route.summary.high_miles}</td>
                <td>{route.summary.avg_risk}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </section>
  );
}
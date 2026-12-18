import mapboxgl from 'mapbox-gl';
import { useEffect, useRef, useState } from 'react';
import type { PlanResponse, RoutePlan } from '../types';
import { RISK_COLORS } from '../riskColors';
import 'mapbox-gl/dist/mapbox-gl.css';

const ROUTE_COLORS = ['#3b82f6', '#8b5cf6', '#06b6d4'];

interface Props {
  plan: PlanResponse | null;
  visibleRoutes: Set<string>;
  forecastHour: number;
  onForecastHourChange: (h: number) => void;
}

function boundsFromRoutes(routes: RoutePlan[]): mapboxgl.LngLatBoundsLike {
  const bounds = new mapboxgl.LngLatBounds();
  routes.forEach((r) => {
    r.geometry.coordinates.forEach(([lng, lat]) => bounds.extend([lng, lat]));
  });
  return bounds;
}

export function RouteMap({ plan, visibleRoutes, forecastHour, onForecastHourChange }: Props) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<mapboxgl.Map | null>(null);
  const [mapReady, setMapReady] = useState(false);
  const token = import.meta.env.VITE_MAPBOX_TOKEN;

  useEffect(() => {
    if (!containerRef.current || mapRef.current || !token) return;
    mapboxgl.accessToken = token;
    const map = new mapboxgl.Map({
      container: containerRef.current,
      style: 'mapbox://styles/mapbox/dark-v11',
      center: [-104.9, 39.8],
      zoom: 5,
    });
    map.addControl(new mapboxgl.NavigationControl(), 'top-right');
    map.on('load', () => setMapReady(true));
    mapRef.current = map;
    return () => {
      map.remove();
      mapRef.current = null;
      setMapReady(false);
    };
  }, [token]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady || !plan) return;

    plan.routes.forEach((_, idx) => {
      const id = `route-line-${idx}`;
      if (map.getLayer(id)) map.removeLayer(id);
      if (map.getSource(id)) map.removeSource(id);
    });
    for (let i = 0; i < 20; i++) {
      const cid = `route-checkpoints-${i}`;
      if (map.getLayer(cid)) map.removeLayer(cid);
      if (map.getSource(cid)) map.removeSource(cid);
    }
    if (map.getLayer('heatmap-points')) map.removeLayer('heatmap-points');
    if (map.getSource('heatmap-points')) map.removeSource('heatmap-points');

    const visible = plan.routes.filter((r) => visibleRoutes.has(r.id));
    visible.forEach((route, idx) => {
      const sourceId = `route-line-${idx}`;
      const isRec = route.id === plan.recommended_route_id;
      map.addSource(sourceId, {
        type: 'geojson',
        data: route.geometry,
      });
      map.addLayer({
        id: sourceId,
        type: 'line',
        source: sourceId,
        paint: {
          'line-color': ROUTE_COLORS[idx % ROUTE_COLORS.length],
          'line-width': isRec ? 6 : 3,
          'line-opacity': isRec ? 1 : 0.7,
        },
      });

      const features = route.checkpoints.map((cp) => ({
        type: 'Feature' as const,
        geometry: { type: 'Point' as const, coordinates: [cp.lng, cp.lat] },
        properties: {
          risk: cp.risk,
          eta: new Date(cp.eta).toLocaleString(),
          wind: cp.wind_mph,
          rain: cp.rain_in_hr,
          snow: cp.snow_in_hr,
          miles: cp.distance_miles,
        },
      }));
      const ckId = `route-checkpoints-${idx}`;
      map.addSource(ckId, {
        type: 'geojson',
        data: { type: 'FeatureCollection', features },
      });
      map.addLayer({
        id: ckId,
        type: 'circle',
        source: ckId,
        paint: {
          'circle-radius': 6,
          'circle-color': [
            'match',
            ['get', 'risk'],
            'Low',
            RISK_COLORS.Low,
            'Moderate',
            RISK_COLORS.Moderate,
            'High',
            RISK_COLORS.High,
            'Severe',
            RISK_COLORS.Severe,
            RISK_COLORS['No Travel'],
          ],
          'circle-stroke-width': 1,
          'circle-stroke-color': '#fff',
        },
      });

      map.on('click', ckId, (e) => {
        const p = (e.features?.[0] as { properties?: Record<string, string | number> })
          ?.properties;
        if (!p) return;
        new mapboxgl.Popup()
          .setLngLat(e.lngLat)
          .setHTML(
            `<strong>${p.risk}</strong><br/>ETA: ${p.eta}<br/>Wind: ${p.wind} mph<br/>Rain: ${p.rain} in/hr<br/>Snow: ${p.snow} in/hr<br/>Mile ${p.miles}`,
          )
          .addTo(map);
      });
      map.on('mouseenter', ckId, () => {
        map.getCanvas().style.cursor = 'pointer';
      });
      map.on('mouseleave', ckId, () => {
        map.getCanvas().style.cursor = '';
      });
    });

    if (visible.length) {
      map.fitBounds(boundsFromRoutes(visible), { padding: 60, duration: 800 });
    }
  }, [plan, visibleRoutes, mapReady]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady || !plan?.heatmap) return;

    const features = plan.heatmap.grid
      .map((cell) => {
        const hourVal = cell.values.find((v) => v.hour_offset === forecastHour);
        if (!hourVal) return null;
        return {
          type: 'Feature' as const,
          geometry: { type: 'Point' as const, coordinates: [cell.lng, cell.lat] },
          properties: {
            risk_score: hourVal.risk_score,
            risk: hourVal.risk,
          },
        };
      })
      .filter(Boolean);

    const data = { type: 'FeatureCollection' as const, features };
    if (map.getSource('heatmap-points')) {
      (map.getSource('heatmap-points') as mapboxgl.GeoJSONSource).setData(data);
    } else {
      map.addSource('heatmap-points', { type: 'geojson', data });
      map.addLayer(
        {
          id: 'heatmap-points',
          type: 'heatmap',
          source: 'heatmap-points',
          paint: {
            'heatmap-weight': ['+', 0.2, ['*', 0.2, ['get', 'risk_score']]],
            'heatmap-intensity': 1.2,
            'heatmap-radius': 35,
            'heatmap-opacity': 0.55,
            'heatmap-color': [
              'interpolate',
              ['linear'],
              ['heatmap-density'],
              0,
              'rgba(34,197,94,0)',
              0.25,
              'rgba(234,179,8,0.6)',
              0.5,
              'rgba(249,115,22,0.75)',
              0.75,
              'rgba(239,68,68,0.85)',
              1,
              'rgba(127,29,29,1)',
            ],
          },
        },
        plan.routes.length ? 'route-line-0' : undefined,
      );
    }
  }, [plan, mapReady, forecastHour]);

  if (!token) {
    return (
      <div className="map-missing">
        Set <code>VITE_MAPBOX_TOKEN</code> in <code>frontend/.env.local</code>.
      </div>
    );
  }

  return (
    <div className="map-wrap">
      <div ref={containerRef} className="map-container" />
      {plan && (
        <div className="forecast-control">
          <label htmlFor="forecast-hour">
            Forecast hour after departure: <strong>{forecastHour}h</strong>
          </label>
          <input
            id="forecast-hour"
            type="range"
            min={0}
            max={48}
            value={forecastHour}
            onChange={(e) => onForecastHourChange(Number(e.target.value))}
          />
          <div className="legend">
            {(Object.keys(RISK_COLORS) as (keyof typeof RISK_COLORS)[]).map((k) => (
              <span key={k}>
                <i style={{ background: RISK_COLORS[k] }} /> {k}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
export type RiskLabel = 'Low' | 'Moderate' | 'High' | 'Severe' | 'No Travel';

export interface Checkpoint {
  lng: number;
  lat: number;
  distance_miles: number;
  eta: string;
  wind_mph: number;
  rain_in_hr: number;
  snow_in_hr: number;
  risk: RiskLabel;
}

export interface RouteSummary {
  distance_miles: number;
  duration_seconds: number;
  severe_miles: number;
  high_miles: number;
  avg_risk: number;
  has_no_travel: boolean;
}

export interface LineStringGeometry {
  type: 'LineString';
  coordinates: [number, number][];
}

export interface RoutePlan {
  id: string;
  summary: RouteSummary;
  geometry: LineStringGeometry;
  checkpoints: Checkpoint[];
}

export interface HeatmapCell {
  lng: number;
  lat: number;
  values: { hour_offset: number; risk_score: number; risk: RiskLabel }[];
}

export interface PlanResponse {
  recommended_route_id: string;
  routes: RoutePlan[];
  heatmap: { hours: number[]; grid: HeatmapCell[] };
}

export interface TripFormValues {
  origin: string;
  destination: string;
  departureTime: string;
  loadWeightLb: number;
}
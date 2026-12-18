import type { PlanResponse, TripFormValues } from './types';

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000';

function toIsoDeparture(localValue: string): string {
  const d = new Date(localValue);
  if (Number.isNaN(d.getTime())) {
    throw new Error('Invalid departure date/time');
  }
  return d.toISOString();
}

export async function planTrip(values: TripFormValues): Promise<PlanResponse> {
  const res = await fetch(`${API_BASE}/api/routes/plan/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      origin: values.origin.trim(),
      destination: values.destination.trim(),
      departure_time: toIsoDeparture(values.departureTime),
      load_weight_lb: values.loadWeightLb,
    }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail ?? `Request failed (${res.status})`);
  }
  return data as PlanResponse;
}
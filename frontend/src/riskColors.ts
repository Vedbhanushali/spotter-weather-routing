import type { RiskLabel } from './types';

export const RISK_COLORS: Record<RiskLabel, string> = {
  Low: '#22c55e',
  Moderate: '#eab308',
  High: '#f97316',
  Severe: '#ef4444',
  'No Travel': '#7f1d1d',
};

export function riskFromScore(score: number): RiskLabel {
  const map: RiskLabel[] = ['Low', 'Moderate', 'High', 'Severe', 'No Travel'];
  return map[Math.min(Math.max(score, 0), 4)] ?? 'Low';
}
import type { FormEvent } from 'react';
import type { TripFormValues } from '../types';

interface Props {
  loading: boolean;
  onSubmit: (values: TripFormValues) => void;
}

const defaults = (): TripFormValues => {
  const d = new Date();
  d.setMinutes(d.getMinutes() - d.getTimezoneOffset());
  return {
    origin: 'Denver, CO',
    destination: 'Cheyenne, WY',
    departureTime: d.toISOString().slice(0, 16),
    loadWeightLb: 35000,
  };
};

export function TripForm({ loading, onSubmit }: Props) {
  const handleSubmit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    const load = Number(fd.get('loadWeightLb'));
    if (!fd.get('origin') || !fd.get('destination') || !fd.get('departureTime')) {
      return;
    }
    if (Number.isNaN(load) || load < 0) {
      return;
    }
    onSubmit({
      origin: String(fd.get('origin')),
      destination: String(fd.get('destination')),
      departureTime: String(fd.get('departureTime')),
      loadWeightLb: load,
    });
  };

  const init = defaults();
  return (
    <form className="trip-form" onSubmit={handleSubmit}>
      <h2>Plan your trip</h2>
      <label>
        Origin
        <input name="origin" defaultValue={init.origin} required disabled={loading} />
      </label>
      <label>
        Destination
        <input name="destination" defaultValue={init.destination} required disabled={loading} />
      </label>
      <label>
        Departure
        <input
          name="departureTime"
          type="datetime-local"
          defaultValue={init.departureTime}
          required
          disabled={loading}
        />
      </label>
      <label>
        Load weight (lb)
        <input
          name="loadWeightLb"
          type="number"
          min={0}
          step={500}
          defaultValue={init.loadWeightLb}
          required
          disabled={loading}
        />
      </label>
      <button type="submit" disabled={loading}>
        {loading ? 'Planning routes…' : 'Find safest routes'}
      </button>
    </form>
  );
}
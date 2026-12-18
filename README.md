# Weather-Aware Truck Routing

Web app for comparing up to three truck routes by weather risk, load weight, and drive time. The UI is React (Mapbox GL JS); routing, ETA-aligned weather sampling, risk scoring, and recommendation run on a Django REST API.

## Demo

| | |
|---|---|
| **Live app** | _Add your Vercel URL after deploy_ |
| **API** | `GET /api/health/` on the deployed backend |

## Features

- Origin, destination, departure time, and load weight
- Up to three route alternatives (Mapbox Directions)
- Weather sampled along each route at estimated arrival time per checkpoint (Open-Meteo)
- Risk levels from the assessment wind / rain / snow tables and load rules
- Recommended route with tie-breakers: fewest Severe miles → fewest High miles → lowest average risk → shortest duration
- Map with routes, risk-colored checkpoints, and a 0–48 hour forecast heatmap along the recommended corridor

## Tech stack

| Layer | Stack |
|-------|--------|
| Frontend | Vite, React, TypeScript, Mapbox GL JS |
| Backend | Django, Django REST Framework |
| Routing / geocoding | Mapbox APIs |
| Weather | Open-Meteo (hourly forecast) |

Key modules: [`backend/routing/risk.py`](backend/routing/risk.py), [`backend/routing/recommend.py`](backend/routing/recommend.py), [`backend/routing/services.py`](backend/routing/services.py).

## Design notes

**Checkpoint spacing** (route distance): under 150 mi → every 10 mi; 150–800 mi → every 25 mi; over 800 mi → every 50 mi. ETA at each point is departure plus drive time interpolated by distance along the polyline.

**Recommendation:** Routes with any **No Travel** checkpoint are excluded unless all routes have No Travel.

**Weather:** Rain from Open-Meteo `rain` (mm/h → in/hr). Snow from snowfall (cm) with a documented rate heuristic for in/hr thresholds (see code comments in [`backend/routing/weather.py`](backend/routing/weather.py)).

## Run locally

Configure env files first: `backend/.env` and `frontend/.env.local` (see [`.env.example`](.env.example)). Mapbox `pk` token can be used for both `VITE_MAPBOX_TOKEN` and `MAPBOX_ACCESS_TOKEN` for light testing.

### Docker (recommended)

Requires [Docker Desktop](https://www.docker.com/products/docker-desktop/) (or Docker Engine + Compose). Dependencies install inside containers; nothing extra on the host except Docker.

```bash
docker compose up --build
```

- App: http://localhost:5173  
- API health: http://localhost:8000/api/health/

Stop with `Ctrl+C` or `docker compose down`.

### Without Docker

Python 3.11+ and Node 20+ on the host:

```bash
# API
cd backend && python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt && python manage.py runserver 8000

# Web (separate terminal)
cd frontend && npm install && npm run dev
```

## API

`POST /api/routes/plan/`

```json
{
  "origin": "Denver, CO",
  "destination": "Cheyenne, WY",
  "departure_time": "2026-06-15T08:00:00Z",
  "load_weight_lb": 35000
}
```

Response includes `recommended_route_id`, `routes` (GeoJSON geometry, checkpoints with weather and risk, summaries), and `heatmap` (corridor grid for hours 0–48).

## Tests

```bash
cd backend && source .venv/bin/activate && pytest
# or: docker compose run --rm api pytest
```

## Deployment

- **API:** Render — root `backend`, `gunicorn config.wsgi:application` ([`backend/render.yaml`](backend/render.yaml))
- **UI:** Vercel — root `frontend` ([`frontend/vercel.json`](frontend/vercel.json))

Set `MAPBOX_ACCESS_TOKEN`, `CORS_ALLOWED_ORIGINS`, `VITE_API_BASE_URL`, and `VITE_MAPBOX_TOKEN` in each environment.
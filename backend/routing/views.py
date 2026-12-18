from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.request import Request
from rest_framework.response import Response

from routing.mapbox_client import MapboxError
from routing.serializers import PlanTripSerializer
from routing.services import plan_trip


@api_view(["GET"])
def health(request: Request) -> Response:
    return Response({"status": "ok"})


@api_view(["POST"])
def plan_routes(request: Request) -> Response:
    serializer = PlanTripSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    try:
        result = plan_trip(
            origin=data["origin"],
            destination=data["destination"],
            departure_time=data["departure_time"].isoformat(),
            load_weight_lb=data["load_weight_lb"],
        )
    except MapboxError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
    except Exception as exc:  # noqa: BLE001
        return Response({"detail": str(exc)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    return Response(result)
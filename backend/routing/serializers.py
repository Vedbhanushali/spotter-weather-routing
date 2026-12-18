from rest_framework import serializers


class PlanTripSerializer(serializers.Serializer):
    origin = serializers.CharField(max_length=500)
    destination = serializers.CharField(max_length=500)
    departure_time = serializers.DateTimeField()
    load_weight_lb = serializers.FloatField(min_value=0)

    def validate_load_weight_lb(self, value: float) -> float:
        if value > 200_000:
            raise serializers.ValidationError("Load weight exceeds plausible limit.")
        return value
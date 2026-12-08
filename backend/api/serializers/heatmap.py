"""Shapes of the heatmap endpoints."""

from rest_framework import serializers

from api.serializers.common import PointField
from api.serializers.plan import MAX_WEATHER_ENTRIES, WeatherRequestSerializer


class HeatmapPrepareRequest(serializers.Serializer):
    prepare_id = serializers.CharField(max_length=64)


class HeatmapEvaluateRequest(serializers.Serializer):
    prepare_id = serializers.CharField(max_length=64)
    weather = serializers.ListField(child=serializers.DictField(), max_length=MAX_WEATHER_ENTRIES)


class HeatmapSerializer(serializers.Serializer):
    start = serializers.DateTimeField(help_text="Hour 0 of the slider (the departure hour).")
    hours = serializers.IntegerField()
    points = serializers.ListField(child=PointField())
    levels = serializers.ListField(
        child=serializers.IntegerField(),
        help_text="Hour-major: index hour * len(points) + point. -1 is Unknown.",
    )
    wind_mph = serializers.ListField(child=serializers.IntegerField())
    rain_hundredths_in = serializers.ListField(child=serializers.IntegerField())
    snow_tenths_in = serializers.ListField(child=serializers.IntegerField())


class HeatmapReadyResponse(serializers.Serializer):
    prepare_id = serializers.CharField()
    weather_request = WeatherRequestSerializer(allow_null=True)
    heatmap = HeatmapSerializer(allow_null=True)

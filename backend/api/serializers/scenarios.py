from rest_framework import serializers

from api.serializers.places import PlaceSerializer


class ScenarioSerializer(serializers.Serializer):
    id = serializers.CharField()
    title = serializers.CharField()
    description = serializers.CharField()
    origin = PlaceSerializer()
    destination = PlaceSerializer()
    departure = serializers.DateTimeField(help_text="06:00 tomorrow at the origin.")
    cargo_lb = serializers.FloatField()
    interval_mi = serializers.IntegerField()

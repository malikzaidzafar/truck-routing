from rest_framework import serializers


class SuggestQuery(serializers.Serializer):
    q = serializers.CharField(max_length=100, trim_whitespace=False)


class PlaceSerializer(serializers.Serializer):
    label = serializers.CharField()
    lat = serializers.FloatField()
    lon = serializers.FloatField()
    timezone = serializers.CharField()

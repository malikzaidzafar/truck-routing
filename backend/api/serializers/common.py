"""Shared fields and the request-parsing helper."""

from enum import Enum
from typing import Any

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers


class PointField(serializers.ListField):
    """A (lat, lon) pair."""

    child = serializers.FloatField()
    min_length = 2
    max_length = 2


@extend_schema_field(OpenApiTypes.STR)
class EnumNameField(serializers.Field):
    """An enum as its lower-case name, e.g. Group.INSUFFICIENT_DATA → "insufficient_data"."""

    def to_representation(self, value: Enum) -> str:
        return value.name.lower()


class EndpointSerializer(serializers.Serializer):
    label = serializers.CharField(max_length=120)
    lat = serializers.FloatField()
    lon = serializers.FloatField()


def validated(serializer_class: type[serializers.Serializer], data: Any) -> dict[str, Any]:
    """The request body's shape checked; business rules are the services' job."""
    serializer = serializer_class(data=data)
    serializer.is_valid(raise_exception=True)
    return dict(serializer.validated_data)

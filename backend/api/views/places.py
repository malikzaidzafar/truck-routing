from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.request import Request
from rest_framework.response import Response

from api.serializers.common import validated
from api.serializers.places import PlaceSerializer, SuggestQuery
from api.throttles import SuggestThrottle
from services.places.search import suggest_places


@extend_schema(parameters=[SuggestQuery], responses=PlaceSerializer(many=True))
@api_view(["GET"])
@throttle_classes([SuggestThrottle])
def suggest(request: Request) -> Response:
    places = suggest_places(validated(SuggestQuery, request.query_params)["q"])
    return Response(PlaceSerializer(places, many=True).data)

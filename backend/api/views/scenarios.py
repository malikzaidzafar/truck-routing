from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view
from rest_framework.request import Request
from rest_framework.response import Response

from api.serializers.scenarios import ScenarioSerializer
from services.planning.scenarios import list_scenarios


@extend_schema(responses=ScenarioSerializer(many=True))
@api_view(["GET"])
def scenarios(request: Request) -> Response:
    return Response(ScenarioSerializer(list_scenarios(), many=True).data)

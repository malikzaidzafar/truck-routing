from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.request import Request
from rest_framework.response import Response

from api.serializers.common import validated
from api.serializers.plan import EvaluateRequest, PlanSerializer, PrepareRequest, PrepareResponse
from api.throttles import EvaluateThrottle, PrepareThrottle
from services.planning.evaluate import evaluate_plan
from services.planning.prepare import prepare_plan


@extend_schema(request=PrepareRequest, responses=PrepareResponse)
@api_view(["POST"])
@throttle_classes([PrepareThrottle])
def prepare(request: Request) -> Response:
    return Response(PrepareResponse(prepare_plan(**validated(PrepareRequest, request.data))).data)


@extend_schema(request=EvaluateRequest, responses=PlanSerializer)
@api_view(["POST"])
@throttle_classes([EvaluateThrottle])
def evaluate(request: Request) -> Response:
    return Response(PlanSerializer(evaluate_plan(**validated(EvaluateRequest, request.data))).data)

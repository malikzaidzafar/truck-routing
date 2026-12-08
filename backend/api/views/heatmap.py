from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.request import Request
from rest_framework.response import Response

from api.serializers.common import validated
from api.serializers.heatmap import (
    HeatmapEvaluateRequest,
    HeatmapPrepareRequest,
    HeatmapReadyResponse,
    HeatmapSerializer,
)
from api.throttles import HeatmapThrottle
from services.planning.heatmap import evaluate_heatmap, prepare_heatmap


@extend_schema(request=HeatmapPrepareRequest, responses=HeatmapReadyResponse)
@api_view(["POST"])
@throttle_classes([HeatmapThrottle])
def heatmap_prepare(request: Request) -> Response:
    ready = prepare_heatmap(**validated(HeatmapPrepareRequest, request.data))
    return Response(HeatmapReadyResponse(ready).data)


@extend_schema(request=HeatmapEvaluateRequest, responses=HeatmapSerializer)
@api_view(["POST"])
@throttle_classes([HeatmapThrottle])
def heatmap_evaluate(request: Request) -> Response:
    heatmap = evaluate_heatmap(**validated(HeatmapEvaluateRequest, request.data))
    return Response(HeatmapSerializer(heatmap).data)

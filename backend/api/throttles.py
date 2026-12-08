from rest_framework.throttling import AnonRateThrottle


class PrepareThrottle(AnonRateThrottle):
    scope = "prepare"


class EvaluateThrottle(AnonRateThrottle):
    scope = "evaluate"


class SuggestThrottle(AnonRateThrottle):
    scope = "suggest"


class HeatmapThrottle(AnonRateThrottle):
    scope = "heatmap"

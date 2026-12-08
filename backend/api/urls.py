from django.urls import path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from api.views.health import health
from api.views.heatmap import heatmap_evaluate, heatmap_prepare
from api.views.places import suggest
from api.views.plan import evaluate, prepare
from api.views.scenarios import scenarios

urlpatterns = [
    path("health", health, name="health"),
    path("plan/prepare", prepare, name="plan-prepare"),
    path("plan/evaluate", evaluate, name="plan-evaluate"),
    path("heatmap/prepare", heatmap_prepare, name="heatmap-prepare"),
    path("heatmap/evaluate", heatmap_evaluate, name="heatmap-evaluate"),
    path("places/suggest", suggest, name="places-suggest"),
    path("scenarios", scenarios, name="scenarios"),
    path("schema", SpectacularAPIView.as_view(), name="schema"),
    path("docs", SpectacularSwaggerView.as_view(url_name="schema"), name="docs"),
]

"""Shapes of the plan endpoints. Shape only: every rule lives in services/."""

from rest_framework import serializers

from api.serializers.common import EndpointSerializer, EnumNameField, PointField

MAX_WEATHER_ENTRIES = 2000


class DriverSerializer(serializers.Serializer):
    driven_h = serializers.FloatField(help_text="Hours driven since the last 10-hour rest.")
    on_duty_h = serializers.FloatField(help_text="Hours since the 14-hour window opened.")
    cycle_h = serializers.FloatField(help_text="On-duty hours used in the 70-hour cycle.")


class PrepareRequest(serializers.Serializer):
    origin = EndpointSerializer()
    destination = EndpointSerializer()
    departure = serializers.DateTimeField(help_text="ISO 8601 with a UTC offset.")
    cargo_lb = serializers.FloatField()
    interval_mi = serializers.IntegerField()
    driver = DriverSerializer(
        required=False, allow_null=True, help_text="Omit for a driver starting fresh."
    )
    scenario = serializers.CharField(
        required=False,
        allow_null=True,
        max_length=64,
        help_text="A demo scenario id: recorded routes and simulated weather.",
    )


class EvaluateRequest(serializers.Serializer):
    prepare_id = serializers.CharField(max_length=64)
    weather = serializers.ListField(
        child=serializers.DictField(),
        allow_null=True,
        max_length=MAX_WEATHER_ENTRIES,
        help_text="Open-Meteo's answers in request order, or null if they couldn't be fetched.",
    )


class WeatherRequestSerializer(serializers.Serializer):
    url = serializers.CharField()
    params = serializers.DictField(child=serializers.CharField())
    points = serializers.ListField(child=PointField())
    batch_size = serializers.IntegerField()


class SiteSerializer(serializers.Serializer):
    mile = serializers.FloatField()
    point = PointField()
    bearing_deg = serializers.FloatField()
    timezone = serializers.CharField()
    covered_mi = serializers.FloatField()


class PreparedRouteSerializer(serializers.Serializer):
    id = serializers.CharField()
    provider = serializers.CharField(source="route.provider")
    geometry = serializers.ListField(child=PointField())
    length_mi = serializers.FloatField(source="route.length_mi")
    total_seconds = serializers.FloatField(source="route.total_seconds")
    checkpoints = SiteSerializer(many=True, source="sites")


class ConditionsSerializer(serializers.Serializer):
    wind_mph = serializers.FloatField(allow_null=True)
    gust_mph = serializers.FloatField(allow_null=True)
    wind_direction_deg = serializers.FloatField(allow_null=True)
    rain_in_hr = serializers.FloatField(allow_null=True)
    snow_in_hr = serializers.FloatField(allow_null=True)
    temperature_f = serializers.FloatField(allow_null=True)


class LoadRuleSerializer(serializers.Serializer):
    wind_from_mph = serializers.FloatField()
    wind_below_mph = serializers.FloatField()
    load_over_lb = serializers.FloatField()
    level = serializers.IntegerField()


class CauseSerializer(serializers.Serializer):
    condition = serializers.CharField()
    value = serializers.FloatField()
    level = serializers.IntegerField(help_text="0 Low, 1 Moderate, 2 High, 3 Severe, 4 No Travel.")
    load_rule = LoadRuleSerializer(allow_null=True)


class CheckpointSerializer(SiteSerializer):
    eta = serializers.DateTimeField()
    lead_hours = serializers.FloatField()
    conditions = ConditionsSerializer()
    level = serializers.IntegerField(allow_null=True, help_text="null means Unknown.")
    causes = CauseSerializer(many=True)
    advisories = serializers.ListField(child=serializers.CharField())


class MilesByLevelSerializer(serializers.Serializer):
    low = serializers.FloatField()
    moderate = serializers.FloatField()
    high = serializers.FloatField()
    severe = serializers.FloatField()
    no_travel = serializers.FloatField()
    unknown = serializers.FloatField()


class StopSerializer(serializers.Serializer):
    activity = serializers.CharField(help_text="break_30, fuel, rest_10 or restart_34.")
    start = serializers.DateTimeField()
    end = serializers.DateTimeField()
    mile = serializers.FloatField()
    point = PointField()
    timezone = serializers.CharField()
    level = serializers.IntegerField(
        allow_null=True, help_text="Worst level where the truck is parked; rests only."
    )
    advisories = serializers.ListField(child=serializers.CharField())
    earlier_s = serializers.FloatField(help_text="Rest planning moved this rest earlier.")
    extra_s = serializers.FloatField(help_text="Rest planning made this rest longer.")


class ScheduleSummarySerializer(serializers.Serializer):
    kind = serializers.CharField(help_text="planned, drive_to_limit or continuous.")
    arrival = serializers.DateTimeField()
    total_seconds = serializers.FloatField()
    miles_by_level = MilesByLevelSerializer()
    average_risk = serializers.FloatField(allow_null=True)
    group = EnumNameField()


class RouteSerializer(serializers.Serializer):
    id = serializers.CharField()
    provider = serializers.CharField()
    geometry = serializers.ListField(child=PointField())
    length_mi = serializers.FloatField()
    total_seconds = serializers.FloatField()
    arrival = serializers.DateTimeField()
    miles_by_level = MilesByLevelSerializer()
    average_risk = serializers.FloatField(allow_null=True)
    group = EnumNameField()
    checkpoints = CheckpointSerializer(many=True)
    driving_seconds = serializers.FloatField()
    stops = StopSerializer(many=True)
    alternatives = ScheduleSummarySerializer(many=True)


class ComparisonSerializer(serializers.Serializer):
    route_id = serializers.CharField()
    criterion = serializers.CharField()
    leader_value = serializers.FloatField(allow_null=True)
    other_value = serializers.FloatField(allow_null=True)


class RankingSerializer(serializers.Serializer):
    order = serializers.ListField(child=serializers.CharField())
    outcome = serializers.CharField()
    recommended = serializers.CharField(allow_null=True)
    why = ComparisonSerializer(many=True)


class TripSerializer(serializers.Serializer):
    origin = EndpointSerializer()
    destination = EndpointSerializer()
    departure = serializers.DateTimeField()
    cargo_lb = serializers.FloatField()
    gross_weight_lb = serializers.FloatField()
    interval_mi = serializers.IntegerField()


class LaterDepartureSerializer(serializers.Serializer):
    departure = serializers.DateTimeField()
    delay_seconds = serializers.FloatField()
    route_id = serializers.CharField()


class PlanSerializer(serializers.Serializer):
    prepare_id = serializers.CharField()
    trip = TripSerializer()
    routes = RouteSerializer(many=True)
    ranking = RankingSerializer()
    notices = serializers.ListField(child=serializers.CharField())
    routing_provider = serializers.CharField()
    weather_source = serializers.CharField()
    timings_ms = serializers.DictField(child=serializers.IntegerField())
    later_departure = LaterDepartureSerializer(
        allow_null=True, help_text="Set only when every route is blocked."
    )


class PrepareResponse(serializers.Serializer):
    prepare_id = serializers.CharField()
    routes = PreparedRouteSerializer(many=True)
    weather_request = WeatherRequestSerializer(allow_null=True)
    plan = PlanSerializer(allow_null=True)

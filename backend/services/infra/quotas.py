"""Daily call budgets, counted in the shared cache."""

from datetime import UTC, datetime

from django.core.cache import cache

TWO_DAYS_S = 2 * 24 * 3600


def take(name: str, amount: int, daily_limit: int) -> bool:
    """Spend ``amount`` from today's budget (UTC); False once the budget is used up."""
    key = f"quota:{name}:{datetime.now(UTC).date().isoformat()}"
    cache.add(key, 0, TWO_DAYS_S)
    if cache.incr(key, amount) > daily_limit:
        cache.decr(key, amount)
        return False
    return True

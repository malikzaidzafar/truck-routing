"""Hours-of-service limits for property-carrying drivers (49 CFR §395.3), in seconds.

The fuel stop is this app's planning convention, not an FMCSA rule.
"""

HOUR_S = 3600.0

# "may not drive more than 11 hours" after 10 consecutive hours off duty
DRIVING_LIMIT_S = 11 * HOUR_S
# "may not drive beyond the 14th hour after coming on duty"; breaks do not pause it
WINDOW_LIMIT_S = 14 * HOUR_S
# "after 8 cumulative hours of driving" a 30-minute non-driving interruption
BREAK_AFTER_S = 8 * HOUR_S
BREAK_S = 0.5 * HOUR_S
# "10 consecutive hours off duty" resets the 11- and 14-hour limits
REST_S = 10 * HOUR_S
# "70 hours on duty in any period of 8 consecutive days"; 34 hours off restarts it
CYCLE_LIMIT_S = 70 * HOUR_S
RESTART_S = 34 * HOUR_S

FUEL_EVERY_MI = 1000.0
FUEL_S = 0.5 * HOUR_S
# No fuel stop this close to the destination: the truck arrives on what it has.
FUEL_SKIP_NEAR_END_MI = 100.0

# Rest planning (ARCHITECTURE.md §5.5): how far the search may move a 10-hour rest.
REST_EARLIEST_S = 6 * HOUR_S
REST_EARLIER_STEP_S = 0.5 * HOUR_S
REST_EXTRA_S = tuple(h * HOUR_S for h in (0, 1, 2, 3, 4, 6))
# Departure delays tried, only when every route is blocked.
DELAY_STEP_S = 1 * HOUR_S
DELAY_MAX_S = 12 * HOUR_S

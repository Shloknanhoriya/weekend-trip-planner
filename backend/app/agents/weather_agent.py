from datetime import date, timedelta
from app.services.weather_service import (
    get_weather, is_date_within_forecast_range,
    FORECAST_HORIZON_DAYS, last_forecast_date
)
from app.utils.weather import format_weather_for_display, get_rain_warning_message


def analyze_weather(destinations, profile):
    """
    Analyze weather for destinations. Handles unavailable forecasts gracefully.
    Uses shared weather utility for consistent representation.
    """
    start = date.fromisoformat(profile["start_date"])
    end = start + timedelta(days=profile["days"] - 1)
    start_str = start.isoformat()
    # Keep in-range days of a trip that extends past the 16-day horizon.
    end_str = min(end, last_forecast_date()).isoformat()

    # Check if dates are within forecast range
    in_range, days_until_start = is_date_within_forecast_range(start_str, end_str)

    for d in destinations:
        if not in_range:
            # Don't even request - dates are outside forecast horizon
            if days_until_start < 0:
                reason = f"trip start date {start_str} is in the past"
            else:
                reason = (f"trip starts in {days_until_start} days, "
                          f"outside the {FORECAST_HORIZON_DAYS}-day forecast horizon")
            d["weather"] = {
                "available": False,
                "error": "forecast_unavailable",
                "message": f"Weather forecast unavailable ({reason})",
                "daily": None
            }
            d["weather_warning"] = "Weather forecast not available for these dates."
        else:
            weather = get_weather(
                d["latitude"],
                d["longitude"],
                start_str,
                end_str
            )

            d["weather"] = weather

            if not weather.get("available", False):
                d["weather_warning"] = "Weather forecast unavailable."
            else:
                daily = weather.get("daily", {})
                # Use shared utility for consistent warning message
                d["weather_warning"] = get_rain_warning_message(daily)
                # Add formatted weather for display
                d["weather_display"] = format_weather_for_display(daily)

    return destinations
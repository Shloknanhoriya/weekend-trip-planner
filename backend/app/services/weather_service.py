import requests
from datetime import date, timedelta

# Open-Meteo serves 16 days of daily forecast, counting today as day one.
FORECAST_HORIZON_DAYS = 16
LAST_FORECAST_OFFSET_DAYS = FORECAST_HORIZON_DAYS - 1  # today + 15


def last_forecast_date():
    """Latest date for which Open-Meteo can return a daily forecast."""
    return date.today() + timedelta(days=LAST_FORECAST_OFFSET_DAYS)


def _slice_daily_window(daily, start_date_str, end_date_str):
    """Trim daily forecast arrays to the requested date window (ISO dates)."""
    times = daily.get("time") or []
    try:
        start = date.fromisoformat(start_date_str)
        end = date.fromisoformat(end_date_str)
    except (ValueError, TypeError):
        return daily

    keep = [i for i, day in enumerate(times) if start.isoformat() <= day <= end.isoformat()]
    if len(keep) == len(times):
        return daily

    sliced = {}
    for key, values in daily.items():
        if isinstance(values, list) and len(values) == len(times):
            sliced[key] = [values[i] for i in keep]
        else:
            sliced[key] = values
    return sliced


def get_weather(latitude, longitude, start_date, end_date):
    """
    Get weather forecast from Open-Meteo API.

    Requests the full 16-day forecast and slices it to [start_date, end_date],
    so trips near the horizon never hit the API's stricter date validation.

    Args:
        latitude: Destination latitude
        longitude: Destination longitude
        start_date: Start date in ISO format (YYYY-MM-DD)
        end_date: End date in ISO format (YYYY-MM-DD)

    Returns:
        Dict with weather data and availability status
    """
    url = "https://api.open-meteo.com/v1/forecast"

    # Explicit start/end dates are validated by Open-Meteo against the last model
    # run and rejected with a 400 beyond it, even when forecast data exists.
    # Request the full horizon instead and slice to the trip window on our side.
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "forecast_days": FORECAST_HORIZON_DAYS,
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max,weather_code",
        "timezone": "auto"
    }

    try:
        response = requests.get(url, params=params, timeout=10)

        if response.status_code == 400:
            # Date outside forecast horizon
            error_data = response.json() if response.content else {}
            return {
                "available": False,
                "error": "forecast_unavailable",
                "message": error_data.get("reason", "Date outside forecast range (max 16 days ahead)"),
                "daily": None
            }

        response.raise_for_status()
        data = response.json()

        daily = _slice_daily_window(data.get("daily", {}), start_date, end_date)
        if not daily.get("time"):
            # No forecast days intersect the requested window (beyond the horizon)
            return {
                "available": False,
                "error": "forecast_unavailable",
                "message": "Trip dates are outside the 16-day forecast horizon",
                "daily": None
            }

        return {
            "available": True,
            "error": None,
            "message": None,
            "daily": daily
        }

    except requests.exceptions.Timeout:
        return {
            "available": False,
            "error": "timeout",
            "message": "Weather service timeout",
            "daily": None
        }
    except requests.exceptions.RequestException as e:
        return {
            "available": False,
            "error": "request_failed",
            "message": f"Weather service error: {str(e)}",
            "daily": None
        }


def is_date_within_forecast_range(start_date_str, end_date_str):
    """
    Check if dates are within Open-Meteo's 16-day forecast range (today is day one).

    Args:
        start_date_str: Start date in ISO format
        end_date_str: End date in ISO format (must not precede the start date;
            callers clamp trips that extend past the horizon)

    Returns:
        Tuple of (bool, int days_until_start)
    """
    try:
        start = date.fromisoformat(start_date_str)
        end = date.fromisoformat(end_date_str)
    except (ValueError, TypeError):
        return False, -1

    today = date.today()
    days_until_start = (start - today).days

    if end < start or start < today:
        return False, days_until_start

    # Open-Meteo provides up to 16 days of forecast, including today
    return days_until_start <= LAST_FORECAST_OFFSET_DAYS, days_until_start
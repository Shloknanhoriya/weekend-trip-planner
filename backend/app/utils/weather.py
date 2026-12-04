"""
Shared weather utilities for consistent weather representation across agents.
"""

from typing import Dict, Any, Optional, List


def get_weather_condition(weather_data: Optional[Dict[str, Any]]) -> str:
    """
    Determine weather condition from weather API data.

    Uses precipitation data primarily (more reliable than weather_code which may not be available).

    Returns: "clear", "cloudy", "light_rain", "heavy_rain", "snow", "unknown"
    """
    if not weather_data:
        return "unknown"

    # Check for precipitation first (most reliable)
    precip = weather_data.get("precipitation_mm")
    weather_code = weather_data.get("weather_code")

    # If we have weather_code (WMO codes), use it
    if weather_code is not None:
        # 0: clear, 1-3: cloudy, 45-48: fog, 51-57: drizzle, 61-67: rain, 71-77: snow, 80-82: showers, 95-99: thunderstorm
        if weather_code == 0:
            return "clear"
        elif weather_code in [1, 2, 3]:
            return "cloudy"
        elif weather_code in [45, 48]:
            return "cloudy"  # fog
        elif weather_code in [51, 52, 53, 56, 57, 61, 62, 80, 81]:
            return "light_rain"
        elif weather_code in [54, 55, 63, 64, 65, 66, 67, 82, 95, 96, 99]:
            return "heavy_rain"
        elif weather_code in [71, 72, 73, 74, 75, 76, 77]:
            return "snow"

    # Missing observations are not a clear-weather forecast.
    if precip is None:
        return "unknown"
    if precip > 10:
        return "heavy_rain"
    elif precip > 2:
        return "light_rain"
    elif precip > 0:
        return "light_rain"
    else:
        # No precipitation, but we don't know if cloudy or clear
        return "clear"


def has_rain_warning(daily_weather: Dict[str, Any]) -> bool:
    """
    Check if any day in the forecast has rain.

    Args:
        daily_weather: Dict with daily forecast arrays (precipitation_sum, etc.)

    Returns:
        True if any day has precipitation > 0
    """
    if not daily_weather:
        return False

    precipitation = daily_weather.get("precipitation_sum", [])
    return any((value or 0) > 0 for value in precipitation)


def get_rain_warning_message(daily_weather: Dict[str, Any]) -> str:
    """
    Get a consistent rain warning message based on daily weather data.

    Args:
        daily_weather: Dict with daily forecast arrays

    Returns:
        Warning message string
    """
    if not daily_weather:
        return "Weather forecast unavailable."

    precipitation = daily_weather.get("precipitation_sum", [])
    max_precip = max([value or 0 for value in precipitation]) if precipitation else 0

    if not precipitation and not daily_weather.get("weather_code"):
        return "Weather forecast unavailable."
    if max_precip > 10 or any(get_weather_condition(extract_day_weather(daily_weather, i)) == "heavy_rain"
                              for i in range(len(daily_weather.get("time", [])))):
        return "Heavy rain is forecast during your trip."
    elif max_precip > 2:
        return "Rain is possible during your trip."
    elif max_precip > 0:
        return "Light rain is possible during your trip."
    else:
        return "No rain is currently forecast."


def extract_day_weather(daily_weather: Dict[str, Any], day_index: int) -> Dict[str, Any]:
    """
    Extract weather for a specific day from daily forecast arrays.

    Args:
        daily_weather: Dict with daily forecast arrays
        day_index: 0-based day index

    Returns:
        Dict with weather data for that day
    """
    if not daily_weather or "time" not in daily_weather:
        return {}

    if day_index >= len(daily_weather.get("time", [])):
        return {}

    fields = {"precipitation_mm": "precipitation_sum", "temperature_max": "temperature_2m_max",
              "temperature_min": "temperature_2m_min", "wind_speed": "wind_speed_10m_max",
              "weather_code": "weather_code"}
    result = {}
    for output, key in fields.items():
        values = daily_weather.get(key) or []
        if day_index < len(values) and values[day_index] is not None:
            result[output] = values[day_index]
    return result


def format_weather_for_display(daily_weather: Dict[str, Any]) -> Dict[str, Any]:
    """
    Format weather data for consistent display across the application.

    Returns:
        Dict with formatted weather info including warning message
    """
    if not daily_weather:
        return {
            "available": False,
            "warning": "Weather forecast unavailable.",
            "has_rain_warning": False,
            "daily_conditions": []
        }

    daily_conditions = []
    for i, date_str in enumerate(daily_weather.get("time", [])):
        day = extract_day_weather(daily_weather, i)
        if day:
            daily_conditions.append({
                "date": date_str, "condition": get_weather_condition(day),
                "precipitation_mm": day.get("precipitation_mm"),
                "temp_max": day.get("temperature_max"), "temp_min": day.get("temperature_min"),
            })

    return {
        "available": True,
        "warning": get_rain_warning_message(daily_weather),
        "has_rain_warning": has_rain_warning(daily_weather),
        "daily_conditions": daily_conditions
    }
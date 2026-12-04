def create_itinerary(destinations, profile, activity_suggestions=None):
    """
    Create day-by-day itinerary.

    For short trips (1-2 days): Focus on single top destination
    For medium trips (3-4 days): Up to 2 destinations
    For longer trips (5+ days): Up to 3 destinations

    Args:
        destinations: Ranked destinations
        profile: User profile
        activity_suggestions: Dict of destination_id -> activity suggestions from activity_agent
                              Expected format: {
                                dest_id: {
                                  "selected_activities": [...],  # all activities for all days
                                  "day_plans": [                  # per-day activities (preferred)
                                    {"day": 1, "activities": [...], "weather_condition": "..."},
                                    {"day": 2, "activities": [...], "weather_condition": "..."},
                                    ...
                                  ]
                                }
                              }
    """
    if activity_suggestions is None:
        activity_suggestions = {}

    days = profile["days"]

    # Determine number of destinations based on trip length
    if days <= 2:
        # Short trips: focus on single best destination
        count = 1
    elif days <= 4:
        # Medium trips: up to 2 destinations
        count = min(2, len(destinations))
    else:
        # Longer trips: up to 3 destinations
        count = min(3, len(destinations))

    selected = destinations[:count]

    itinerary = []

    for i in range(days):
        day_num = i + 1
        # For short trips, always use the top destination
        # For longer trips, distribute across selected destinations
        if days <= 2 or count == 1:
            destination = selected[0]
        else:
            destination = selected[i % len(selected)]

        # Get activities from activity_suggestions for this destination
        dest_id = destination.get("id")
        act_suggestions = activity_suggestions.get(dest_id, {})

        day_activities = []

        # Priority 1: Use per-day plans if available (new format)
        if isinstance(act_suggestions, dict) and "day_plans" in act_suggestions:
            day_plans = act_suggestions["day_plans"]
            for day_plan in day_plans:
                if day_plan.get("day") == day_num:
                    day_activities = day_plan.get("activities", [])
                    break

        # Priority 2: Use combined selected_activities split by day (legacy format)
        if not day_activities and isinstance(act_suggestions, dict) and "selected_activities" in act_suggestions:
            all_activities = act_suggestions["selected_activities"]
            # Distribute activities across days - each day gets a unique slice
            activities_per_day = max(1, len(all_activities) // max(days, 1))
            start_idx = i * activities_per_day
            end_idx = min(start_idx + activities_per_day, len(all_activities))
            day_activities = all_activities[start_idx:end_idx]

            # If we don't have enough activities for all days, cycle through
            if len(day_activities) == 0 and all_activities:
                day_activities = [all_activities[i % len(all_activities)]]

        # Priority 3: Fallback to destination's original activities (interest tags)
        if not day_activities:
            activities = destination.get("activities", [])
            if isinstance(activities, list) and activities and isinstance(activities[0], dict):
                day_activities = activities[:3]
            elif isinstance(activities, list) and activities and isinstance(activities[0], str):
                day_activities = [{"name": act} for act in activities[:3]]
            else:
                day_activities = []

        day_plan = {
            "day": day_num,
            "destination": destination["name"],
            "activities": day_activities
        }

        itinerary.append(day_plan)

    return itinerary
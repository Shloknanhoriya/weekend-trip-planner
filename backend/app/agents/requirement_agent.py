def analyze_requirements(trip):
    from app.utils.distance import get_origin_coordinates

    if trip.budget <= 0:
        return {"error": "Budget must be greater than 0"}

    if trip.days <= 0:
        return {"error": "Days must be greater than 0"}

    if trip.people <= 0:
        return {"error": "Number of people must be greater than 0"}

    if trip.max_travel_hours <= 0:
        return {"error": "Travel hours must be greater than 0"}

    # Get origin coordinates for map display
    origin_coords = get_origin_coordinates(trip.location)
    if origin_coords:
        origin_lat, origin_lng = origin_coords
    else:
        # Default to Delhi coordinates
        origin_lat, origin_lng = 28.7041, 77.1025

    return {
        "starting_location": trip.location,
        "origin_latitude": origin_lat,
        "origin_longitude": origin_lng,
        "budget": trip.budget,
        "days": trip.days,
        "people": trip.people,
        "relationship": trip.relationship,
        "interests": trip.interests,
        "max_travel_hours": trip.max_travel_hours,
        "start_date": str(trip.start_date)
    }
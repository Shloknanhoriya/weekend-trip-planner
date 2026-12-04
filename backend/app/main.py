import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.schemas.trip_request import TripRequest
from app.agents.orchestrator import run_full_pipeline, run_simple_pipeline
from app.ml.model_service import is_model_available, load_model_metadata


app = FastAPI(title="Weekend Trip Planner")

allowed_origins = os.getenv(
    "CORS_ALLOWED_ORIGINS",
    "http://localhost:5173,http://localhost:5174"
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in allowed_origins],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {
        "message": "Weekend Trip Planner API is running!",
        "version": "2.0.0",
        "ml_model_loaded": is_model_available()
    }


@app.get("/health")
def health_check():
    """Health check endpoint with model status."""
    model_meta = load_model_metadata() if is_model_available() else {}
    return {
        "status": "healthy",
        "ml_model": {
            "loaded": is_model_available(),
            "type": model_meta.get("model_type", "none"),
            "features": model_meta.get("feature_dim", 0)
        }
    }


@app.get("/model/info")
def model_info():
    """Get ML model information."""
    from app.agents.explainability_agent import get_model_info
    return get_model_info()


@app.post("/plan-trip")
def plan_trip(trip: TripRequest):
    """
    Plan a weekend trip with full ML-enhanced pipeline.
    Includes: ML ranking, accommodation, transport, activities, explanations, and agent traces.
    """
    # Convert Pydantic model to dict
    trip_dict = trip.model_dump()

    # Run full pipeline
    result = run_full_pipeline(trip_dict)

    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])

    return result


@app.post("/plan-trip/simple")
def plan_trip_simple(trip: TripRequest):
    """
    Plan a trip using the simple (original) pipeline for backward compatibility.
    """
    trip_dict = trip.model_dump()
    result = run_simple_pipeline(trip_dict)

    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])

    return result


# For backward compatibility - keep the original endpoint behavior
@app.post("/plan-trip/legacy")
def plan_trip_legacy(trip: TripRequest):
    """
    Legacy endpoint - original simple pipeline without ML enhancements.
    """
    from app.agents.requirement_agent import analyze_requirements
    from app.agents.destination_agent import find_destinations
    from app.agents.ranking_agent import rank_destinations
    from app.agents.weather_agent import analyze_weather
    from app.agents.cost_agent import analyze_cost
    from app.agents.trip_manager import create_itinerary

    profile = analyze_requirements(trip)

    if "error" in profile:
        raise HTTPException(status_code=400, detail=profile["error"])

    destinations = find_destinations(profile)

    if not destinations:
        return {
            "message": "No destinations found matching your requirements",
            "profile": profile,
            "destinations": []
        }

    destinations = rank_destinations(destinations, profile)
    destinations = analyze_weather(destinations, profile)
    destinations = analyze_cost(destinations, profile)
    itinerary = create_itinerary(destinations, profile)

    return {
        "message": "Trip recommendations ready",
        "profile": profile,
        "destinations": destinations,
        "itinerary": itinerary
    }
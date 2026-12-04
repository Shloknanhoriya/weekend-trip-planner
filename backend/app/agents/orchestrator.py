"""
Orchestrator - Coordinates all agents with execution tracing and observability.
"""

import time
from typing import Dict, Any
from datetime import datetime

from app.agents.requirement_agent import analyze_requirements
from app.agents.destination_agent import find_destinations
from app.agents.ranking_agent import rank_destinations, rank_with_explanation
from app.agents.weather_agent import analyze_weather
from app.agents.cost_agent import analyze_cost
from app.agents.itinerary_optimizer import optimize_itinerary, infeasible_plan
from app.agents.accommodation_agent import suggest_accommodation
from app.agents.transport_agent import suggest_transport
from app.agents.explainability_agent import (
    generate_recommendation_explanation,
    generate_agent_trace,
    format_agent_traces,
    get_model_info
)
from app.schemas.trip_request import TripRequest
from app.services.travel_duration import apply_selected_duration


def run_full_pipeline(trip_request: Dict[str, Any]) -> Dict[str, Any]:
    """
    Run the complete trip planning pipeline with all agents and tracing.

    Args:
        trip_request: Raw trip request from API

    Returns:
        Complete trip plan with all agent outputs and traces
    """
    traces = []
    start_total = time.time()

    # Convert dict to TripRequest for requirement agent
    trip_obj = TripRequest(**trip_request)

    # 1. Requirement Analysis
    t0 = time.time()
    try:
        profile = analyze_requirements(trip_obj)
        traces.append(generate_agent_trace(
            "requirement_agent",
            {"request_keys": list(trip_request.keys())},
            {"profile_keys": list(profile.keys()), "has_error": "error" in profile},
            (time.time() - t0) * 1000,
            success="error" not in profile
        ))
    except Exception as e:
        traces.append(generate_agent_trace(
            "requirement_agent",
            {"request_keys": list(trip_request.keys())},
            {},
            (time.time() - t0) * 1000,
            success=False,
            error=str(e)
        ))
        return {
            "error": "Requirement analysis failed",
            "traces": format_agent_traces(traces)
        }

    if "error" in profile:
        return {
            "error": profile["error"],
            "profile": profile,
            "traces": format_agent_traces(traces)
        }

    # 2. Destination Finding
    t0 = time.time()
    try:
        destinations = find_destinations(profile)
        traces.append(generate_agent_trace(
            "destination_agent",
            {"starting_location": profile.get("starting_location"), "max_hours": profile.get("max_travel_hours"), "interests": profile.get("interests")},
            {"destinations_found": len(destinations), "destination_names": [d["name"] for d in destinations[:5]]},
            (time.time() - t0) * 1000,
            success=len(destinations) > 0
        ))
    except Exception as e:
        traces.append(generate_agent_trace(
            "destination_agent",
            {"starting_location": profile.get("starting_location")},
            {},
            (time.time() - t0) * 1000,
            success=False,
            error=str(e)
        ))
        return {
            "error": "Destination search failed",
            "profile": profile,
            "traces": format_agent_traces(traces)
        }

    if not destinations:
        return {
            "message": "No destinations found matching your requirements",
            "profile": profile,
            "destinations": [],
            **infeasible_plan("no_destinations"),
            "traces": format_agent_traces(traces)
        }

    # 3. Ranking (with ML + explanation)
    t0 = time.time()
    try:
        ranked_destinations = rank_with_explanation(destinations, profile)
        traces.append(generate_agent_trace(
            "ranking_agent",
            {"input_destinations": len(destinations), "profile_interests": len(profile.get("interests", []))},
            {"ranked_destinations": len(ranked_destinations), "top_destination": ranked_destinations[0]["name"] if ranked_destinations else None, "score_source": ranked_destinations[0].get("score_source") if ranked_destinations else None},
            (time.time() - t0) * 1000,
            success=True
        ))
    except Exception as e:
        traces.append(generate_agent_trace(
            "ranking_agent",
            {"input_destinations": len(destinations)},
            {},
            (time.time() - t0) * 1000,
            success=False,
            error=str(e)
        ))
        # Fallback to basic ranking
        from app.agents.ranking_agent import rank_destinations
        ranked_destinations = rank_destinations(destinations, profile)

    # 4. Weather Analysis
    t0 = time.time()
    try:
        destinations_with_weather = analyze_weather(ranked_destinations[:5], profile)
        traces.append(generate_agent_trace(
            "weather_agent",
            {"destinations": min(5, len(ranked_destinations))},
            {"with_weather": len(destinations_with_weather), "has_rain_warnings": any(d.get("rain_warning") for d in destinations_with_weather)},
            (time.time() - t0) * 1000,
            success=True
        ))
    except Exception as e:
        traces.append(generate_agent_trace(
            "weather_agent",
            {"destinations": len(ranked_destinations)},
            {},
            (time.time() - t0) * 1000,
            success=False,
            error=str(e)
        ))
        # Continue without weather

    # 5. Cost Analysis
    t0 = time.time()
    try:
        destinations_with_cost = analyze_cost(ranked_destinations, profile)
        traces.append(generate_agent_trace(
            "cost_agent",
            {"destinations": len(ranked_destinations), "budget": profile.get("budget")},
            {"with_cost": len(destinations_with_cost), "within_budget": sum(1 for d in destinations_with_cost if d.get("cost", {}).get("status") == "within_budget")},
            (time.time() - t0) * 1000,
            success=True
        ))
        ranked_destinations = destinations_with_cost
    except Exception as e:
        traces.append(generate_agent_trace(
            "cost_agent",
            {"destinations": len(ranked_destinations)},
            {},
            (time.time() - t0) * 1000,
            success=False,
            error=str(e)
        ))

    # 6. Estimate transport and schedule the trip before enriching recommendations.
    plan = _plan_schedule(ranked_destinations[:5], profile, traces, enrich=True)

    # 8. Accommodation Suggestions (for top destinations)
    t0 = time.time()
    accommodation_suggestions = {}
    try:
        for dest in ranked_destinations[:3]:
            acc = suggest_accommodation(dest, profile)
            accommodation_suggestions[dest["id"]] = acc
        traces.append(generate_agent_trace(
            "accommodation_agent",
            {"destinations": min(3, len(ranked_destinations))},
            {"suggestions_generated": len(accommodation_suggestions)},
            (time.time() - t0) * 1000,
            success=True
        ))
    except Exception as e:
        traces.append(generate_agent_trace(
            "accommodation_agent",
            {"destinations": min(3, len(ranked_destinations))},
            {},
            (time.time() - t0) * 1000,
            success=False,
            error=str(e)
        ))

    # 10. Explainability
    t0 = time.time()
    try:
        explanations = generate_recommendation_explanation(ranked_destinations, profile, top_n=3)
        traces.append(generate_agent_trace(
            "explainability_agent",
            {"destinations": min(3, len(ranked_destinations))},
            {"explanations_generated": len(explanations.get("explanations", []))},
            (time.time() - t0) * 1000,
            success=True
        ))
    except Exception as e:
        traces.append(generate_agent_trace(
            "explainability_agent",
            {"destinations": min(3, len(ranked_destinations))},
            {},
            (time.time() - t0) * 1000,
            success=False,
            error=str(e)
        ))
        explanations = {"explanations": []}

    # Compile final response
    total_time = (time.time() - start_total) * 1000

    # Select top destinations for response
    top_destinations = ranked_destinations[:5]

    # Enrich top destinations with additional agent outputs
    for dest in top_destinations:
        dest_id = dest["id"]
        if dest_id in accommodation_suggestions:
            dest["accommodation"] = accommodation_suggestions[dest_id]

    # Add model info
    model_info = get_model_info()

    return {
        "message": "Trip recommendations ready",
        "profile": profile,
        "destinations": top_destinations,
        **plan,
        "explanations": explanations,
        "model_info": model_info,
        "agent_traces": format_agent_traces(traces),
        "total_pipeline_time_ms": round(total_time, 2),
        "generated_at": datetime.now().isoformat()
    }


def _plan_schedule(destinations, profile, traces, *, enrich=False):
    t0 = time.time()
    transport = {
        d["id"]: suggest_transport(profile, d, d["travel_estimate"])
        for d in destinations if d.get("travel_estimate")
    }
    traces.append(generate_agent_trace("transport_agent", {}, {"destinations": len(transport)}, (time.time() - t0) * 1000))

    t0 = time.time()
    plan = optimize_itinerary(destinations, profile, transport)
    traces.append(generate_agent_trace("trip_manager", {"days": profile["days"]}, plan["feasibility"], (time.time() - t0) * 1000))

    t0 = time.time()
    selected = next((d for d in destinations if d["id"] == plan["optimization_summary"]["destination_id"]), None)
    if enrich:
        for dest in destinations:
            options = transport.get(dest["id"])
            if options is not None:
                dest["transport"] = options
    if selected is not None and plan["feasibility"]["status"] == "feasible":
        apply_selected_duration(selected, plan["selected_transport"])
        selected["cost"] = plan["cost_breakdown"]
        if enrich:
            days = plan["itinerary"]
            activities = [a for day in days for a in day["activities"]]
            selected["transport"]["selected_mode"] = plan["selected_transport"]
            selected["transport"]["recommended"] = plan["selected_transport"]
            selected["activities"] = {
                "day": days[0]["day"], "destination": selected["name"],
                "weather_condition": days[0]["weather_condition"],
                "selected_activities": activities, "day_plans": days,
                "total_days_planned": len(days), "destination_interest_tags": selected.get("activities", []),
                "notes": "Selected within the estimated schedule and group budget."
            }
    traces.append(generate_agent_trace("activity_agent", {}, {"activities_scheduled": plan["optimization_summary"]["activities_scheduled"]}, (time.time() - t0) * 1000))
    return plan


def run_simple_pipeline(trip_request: Dict[str, Any]) -> Dict[str, Any]:
    """Simplified ranking and presentation, using the same constrained scheduler."""
    traces = []
    t0 = time.time()
    profile = analyze_requirements(TripRequest(**trip_request))
    traces.append(generate_agent_trace("requirement_agent", {}, {"success": "error" not in profile}, (time.time() - t0) * 1000))
    if "error" in profile:
        return {"error": profile["error"], "profile": profile}

    t0 = time.time()
    destinations = find_destinations(profile)
    traces.append(generate_agent_trace("destination_agent", {}, {"count": len(destinations)}, (time.time() - t0) * 1000))
    if not destinations:
        return {"message": "No destinations found", "profile": profile, "destinations": [], **infeasible_plan("no_destinations")}

    t0 = time.time()
    destinations = rank_destinations(destinations, profile)[:5]
    traces.append(generate_agent_trace("ranking_agent", {}, {"top": destinations[0]["name"]}, (time.time() - t0) * 1000))
    t0 = time.time()
    destinations = analyze_weather(destinations, profile)
    traces.append(generate_agent_trace("weather_agent", {}, {"count": len(destinations)}, (time.time() - t0) * 1000))
    t0 = time.time()
    destinations = analyze_cost(destinations, profile)
    traces.append(generate_agent_trace("cost_agent", {}, {"count": len(destinations)}, (time.time() - t0) * 1000))
    plan = _plan_schedule(destinations, profile, traces)
    return {
        "message": "Trip recommendations ready", "profile": profile, "destinations": destinations,
        **plan, "agent_traces": format_agent_traces(traces),
        "note": "Simple pipeline - excludes destination-level accommodation, transport and activity panels, and ML explanations."
    }

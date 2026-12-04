"""Bounded, deterministic single-base itinerary search; all times are local."""

from dataclasses import dataclass
from datetime import date, timedelta
from math import ceil, isfinite
from typing import Optional

from app.agents.activity_agent import suggest_activities
from app.utils.weather import extract_day_weather, get_weather_condition

DAY_START, DAY_END = 7 * 60, 22 * 60 + 30
LOCAL_BUFFER = 20
BEAM_WIDTH = 48
ROAD_MODES = {"bus", "taxi", "self_drive", "shared_taxi", "bike"}
WINDOWS = {"stargazing": (20 * 60, DAY_END)}


@dataclass(frozen=True)
class Block:
    start: int
    end: int
    kind: str
    name: str
    activity: Optional[dict] = None

    def payload(self):
        return {
            **(self.activity or {}), "type": self.kind if not self.activity else self.activity["type"],
            "kind": self.kind, "name": self.name,
            "start_time": f"{self.start // 60:02d}:{self.start % 60:02d}",
            "end_time": f"{self.end // 60:02d}:{self.end % 60:02d}",
            "duration_minutes": self.end - self.start,
        }


def _base_days(days, travel, *, breaks_included=False):
    """Reserve both trip legs and meals. Long drives include a separate rest stop."""
    plans = []
    for i in range(days):
        first, last = i == 0, i == days - 1
        blocks = [Block(DAY_START, DAY_START + 30, "meal", "Breakfast")]
        lunch_start = 12 * 60 + 30
        dinner_start = 19 * 60
        if first:
            start = blocks[-1].end
            blocks.extend(_leg(start, travel, "outbound", breaks_included))
            lunch_start = max(lunch_start, blocks[-1].end)
            if lunch_start > 15 * 60:
                return None
        blocks.append(Block(lunch_start, lunch_start + 45, "meal", "Lunch"))
        lunch_end = blocks[-1].end
        blocks.append(Block(lunch_end, lunch_end + 20, "rest", "Rest break"))
        if last:
            span = travel + (30 if travel > 180 and not breaks_included else 0)
            # End at dinner time when possible, leaving time at the destination.
            start = max(blocks[-1].end, dinner_start - span)
            if start > lunch_start + 3 * 60:
                start = lunch_start + 3 * 60
            blocks.extend(_leg(start, travel, "return", breaks_included))
            dinner_start = max(dinner_start, blocks[-1].end)
        blocks.append(Block(dinner_start, dinner_start + 45, "meal", "Dinner"))
        if blocks[-1].end > DAY_END or dinner_start > 21 * 60:
            return None
        plans.append(tuple(blocks))
    return tuple(plans)


def _leg(start, minutes, kind, breaks_included=False):
    if minutes <= 180 or breaks_included:
        return [Block(start, start + minutes, kind, f"{kind.title()} travel")]
    # Break at least once within a long drive; no continuous segment exceeds 4h.
    first = minutes // 2
    stop = start + first
    return [Block(start, stop, kind, f"{kind.title()} travel (part 1)"),
            Block(stop, stop + 30, "rest", "Travel rest stop"),
            Block(stop + 30, start + minutes + 30, kind, f"{kind.title()} travel (part 2)")]


def _placements(blocks, activity, day_end):
    key = activity["key"]
    start_window, end_window = WINDOWS.get(key, (8 * 60, 19 * 60))
    minutes = ceil(activity["duration_hours"] * 60)
    # No overnight activities: the model assumes accommodation and one local-day window.
    if key == "camping" or minutes <= 0:
        return
    previous_end = DAY_START
    for block in (*blocks, Block(day_end, day_end, "end", "")):
        start = max(previous_end + LOCAL_BUFFER, start_window)
        end = start + minutes
        if end <= end_window and end + LOCAL_BUFFER <= block.start:
            yield (Block(start - LOCAL_BUFFER, start, "local_travel", "Local transfer buffer"),
                   Block(start, end, "activity", activity["name"], activity),
                   Block(end, end + LOCAL_BUFFER, "local_travel", "Local transfer buffer"))
        previous_end = block.end


def _identity(activity):
    return " ".join(activity["name"].casefold().replace("_", " ").split())


def _select(base, candidates, day_ends, budget):
    # Each unique activity is considered once, with a skip branch and placements
    # on eligible days. Keep the best bounded set of partial schedules.
    groups = {}
    for i, options in enumerate(candidates):
        for a in options:
            groups.setdefault(_identity(a), []).append((i, a))
    groups = sorted(groups.items(), key=lambda item: (-max(a["combined_score"] for _, a in item[1]), item[0]))
    states = [(0, 0, base)]  # utility in hundredths, group cost, daily blocks
    for _, options in groups:
        expanded = list(states)
        for utility, spent, plans in states:
            for i, a in options:
                total = spent + a["total_cost"]
                if total > budget:
                    continue
                for placement in _placements(plans[i], a, day_ends[i]):
                    blocks = tuple(sorted((*plans[i], *placement), key=lambda b: b.start))
                    expanded.append((utility + round(a["combined_score"] * 100), total,
                                     plans[:i] + (blocks,) + plans[i + 1:]))
        # Retain one representative of an identical schedule (different search paths).
        expanded.sort(key=lambda s: (-s[0], s[1]))
        unique = {}
        for state in expanded:
            signature = tuple(tuple((b.start, b.name) for b in day if b.activity) for day in state[2])
            unique.setdefault(signature, state)
            if len(unique) == BEAM_WIDTH:
                break
        states = list(unique.values())
    return states[0]


def _weather_for_date(destination, day):
    weather = destination.get("weather") or {}
    daily = (weather.get("daily") or {}) if weather.get("available") else {}
    dates = daily.get("time", [])
    return extract_day_weather(daily, dates.index(day)) if day in dates else {}


def _cost(destination, profile, transport, activities=0):
    # Dataset accommodation rates follow the existing per-person/night model.
    people, days = profile["people"], profile["days"]
    hotel = ceil(destination.get("estimated_hotel_per_night", 1200) * people * (days - 1))
    food = ceil(destination.get("estimated_food_per_day", 500) * people * days)
    essential = hotel + food + transport
    total = essential + activities
    budget = profile["budget"]
    return {"transport": transport, "hotel": hotel, "food": food, "activities": activities,
            "essentials": essential, "total": total, "budget": budget,
            "status": "within_budget" if total <= budget else "over_budget",
            "difference": round(abs(budget - total), 2), "cost_tier": destination.get("cost_tier", "mid"),
            "activity_cost_source": "itinerary_optimizer", "estimation_notes": "Estimated group costs in INR; no live fares or prices."}


def _transport_options(destination, profile, transport):
    route = destination.get("travel_estimate") or {}
    one_way = route.get("estimated_travel_hours", destination.get("travel_hours"))
    if one_way is None or not isfinite(one_way) or one_way <= 0:
        return
    limit = profile["max_travel_hours"] * 60
    for option in transport.get("suggestions", []):
        if option["mode"] not in ROAD_MODES:
            continue  # No rail/air route or timetable to support a feasible schedule.
        if "duration_components_minutes" in option:
            minutes = option["estimated_minutes"]
        else:  # Legacy callers supply uncalibrated driving estimates.
            minutes = max(ceil(60 * one_way), option.get("estimated_minutes", ceil(60 * option["estimated_hours"])))
        if minutes <= limit:
            yield {**option, "one_way_minutes": minutes, "round_trip_minutes": minutes * 2,
                   "round_trip_group_cost": option["estimated_total_cost"] * 2}


def infeasible_plan(reason, cost=None, destination=None):
    return {"itinerary": [], "feasibility": {"status": "infeasible", "reason": reason},
            "cost_breakdown": cost, "selected_transport": None,
            "optimization_summary": {"strategy": "single_base_bounded_beam", "destination_id": destination,
                                     "activities_scheduled": 0, "activity_utility": 0, "estimates_only": True}}


def optimize_itinerary(destinations, profile, transport_suggestions):
    """Keep destination ranking; choose the first ranked base with a feasible activity plan."""
    if not destinations:
        return infeasible_plan("no_destinations")
    # Keep the search bounded even for non-weekend input; do not fabricate a partial trip.
    if profile["days"] > 14:
        return infeasible_plan("trip_exceeds_optimizer_day_limit")
    first_feasible = cheapest_failure = None
    saw_transport = False
    start_date = date.fromisoformat(profile["start_date"])
    for dest in destinations:
        dest_id = dest["id"]
        choices = []
        for transport in _transport_options(dest, profile, transport_suggestions.get(dest_id, {})):
            saw_transport = True
            base = _base_days(profile["days"], transport["one_way_minutes"],
                              breaks_included="duration_components_minutes" in transport)
            if not base:
                continue
            cost = _cost(dest, profile, transport["round_trip_group_cost"])
            if cost["status"] == "over_budget":
                if cheapest_failure is None or cost["total"] < cheapest_failure[0]["total"]:
                    cheapest_failure = cost, dest_id
                continue
            choices.append((transport, base, cost))
        if not choices:
            continue
        dates = [(start_date + timedelta(days=i)).isoformat() for i in range(profile["days"])]
        forecast = [_weather_for_date(dest, d) for d in dates]
        conditions = [get_weather_condition(day) for day in forecast]
        candidates = [suggest_activities(dest, profile, weather, i + 1, include_all=True)["selected_activities"]
                      for i, weather in enumerate(forecast)]
        best = None
        for transport, base, cost in choices:
            # No destination activities may occur before arrival or after departure.
            day_ends = [DAY_END] * len(base)
            day_ends[-1] = next(b.start for b in base[-1] if b.kind == "return")
            search_base = tuple(tuple(b for b in blocks if b.start < day_ends[i]) for i, blocks in enumerate(base))
            utility, spent, scheduled = _select(search_base, candidates, day_ends, profile["budget"] - cost["essentials"])
            score = (utility, -(cost["essentials"] + spent), -transport["one_way_minutes"])
            if best is None or score > best[0]:
                tail = tuple(b for b in base[-1] if b.start >= day_ends[-1])
                best = score, transport, spent, scheduled[:-1] + (scheduled[-1] + tail,)
        score, transport, spent, scheduled = best
        itinerary = []
        for i, blocks in enumerate(scheduled):
            timeline = [b.payload() for b in blocks]
            activities = [b for b in timeline if b["kind"] == "activity"]
            itinerary.append({"day": i + 1, "date": dates[i], "destination": dest["name"], "destination_id": dest_id,
                              "activities": activities, "timeline": timeline, "weather": forecast[i] or None,
                              "weather_condition": conditions[i], "weather_warning": dest.get("weather_warning"),
                              "day_activity_budget": sum(a["total_cost"] for a in activities)})
        count = sum(len(day["activities"]) for day in itinerary)
        plan = {"itinerary": itinerary, "feasibility": {"status": "feasible", "reason": None if count else "no_activities_fit"},
                "cost_breakdown": _cost(dest, profile, transport["round_trip_group_cost"], spent),
                "selected_transport": transport,
                "optimization_summary": {"strategy": "single_base_bounded_beam", "destination_id": dest_id,
                                         "activities_scheduled": count, "activity_utility": score[0] / 100,
                                         "estimates_only": True}}
        if count:
            return plan
        if first_feasible is None:
            first_feasible = plan
    if first_feasible:
        return first_feasible
    if cheapest_failure:
        return infeasible_plan("essential_costs_exceed_budget", *cheapest_failure)
    return infeasible_plan("travel_does_not_fit_day" if saw_transport else "no_eligible_road_transport")

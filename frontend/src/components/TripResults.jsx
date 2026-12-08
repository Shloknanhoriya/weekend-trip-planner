import RouteMap from "./RouteMap";
import "./ResultsIntegration.css";
import { useState } from "react";
import { Sparkles, MapPin, Star, Clock, CloudSun, AlertTriangle, Calendar, BookmarkCheck, Check, Share2, ArrowRight, CarFront, Hotel, Utensils, Ticket, CircleCheck } from "lucide-react";
import { destinationImages, fallbackDestinationImage } from "../data/destinationImages";
<<<<<<< HEAD

const money = (amount) => Number.isFinite(amount) ? `₹${amount.toLocaleString("en-IN")}` : "—";
const humanize = (value) => String(value || "").replaceAll("_", " ");
const duration = (minutes) => {
  if (!Number.isFinite(minutes)) return "—";
  const total = Math.round(minutes);
  return [Math.floor(total / 60) ? `${Math.floor(total / 60)}h` : "", total % 60 || !total ? `${total % 60}m` : ""].filter(Boolean).join(" ");
};
const blockLabels = { outbound: "Outbound travel", return: "Return travel", meal: "Meal", rest: "Rest", local_travel: "Local transfer", activity: "Activity" };
=======
>>>>>>> origin/main

function TripResults({ result, onSaveTrip, savedTripIds = [] }) {
  const [copied, setCopied] = useState(false);
  const [shareNotice, setShareNotice] = useState("");

  if (!result) return null;

<<<<<<< HEAD
  const destinations = Array.isArray(result.destinations) ? result.destinations : [];
  const traces = result.agent_traces?.traces ?? result.traces?.traces ?? [];
  const feasible = result.feasibility?.status !== "infeasible";
  const plannedId = result.optimization_summary?.destination_id;
  const canSave = feasible && destinations.length > 0;

  const handleShare = async () => {
    const destination = destinations.find((d) => d.id === plannedId)?.name || destinations[0]?.name || "a weekend getaway";
=======
  const handleShare = async () => {
    const destination = result.destinations?.[0]?.name || "a weekend getaway";
>>>>>>> origin/main
    const message = `My WeekendEscapes plan: ${destination}${result.profile?.days ? ` for ${result.profile.days} days` : ""}${result.profile?.starting_location ? `, starting from ${result.profile.starting_location}` : ""}.`;
    try {
      if (navigator.share) {
        await navigator.share({ title: "My WeekendEscapes plan", text: message });
        setShareNotice("Plan shared.");
      } else if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(message);
        setCopied(true);
        setShareNotice("Plan details copied to clipboard.");
        window.setTimeout(() => setCopied(false), 2500);
      } else {
        setShareNotice("Sharing is not available in this browser.");
      }
    } catch (error) {
      if (error?.name !== "AbortError") setShareNotice("Could not share this plan. Try again.");
    }
  };

  const isAlreadySaved = result.id ? savedTripIds.includes(result.id) : false;

  return (
    <div className="results-container animate-fade-in reveal-on-scroll">
      
      {/* Banner */}
      <div className="results-header-banner">
        <div className="banner-badge">
          <Sparkles size={14} aria-hidden="true" />
          <span>{canSave ? "Trip Plan Ready" : "Trip Planning Results"}</span>
        </div>
        <h1>{result.message}</h1>
        <p>Based on your budget, timeframe, and interests, here are your recommended weekend getaways.</p>

        {result.model_info?.available && <p>ML-enhanced ranking · {result.model_info.feature_count} model features</p>}
        {canSave && <div className="results-actions">
          <button
            className={`btn-save-trip ${isAlreadySaved ? "saved" : ""}`}
            onClick={() => onSaveTrip(result)}
            aria-label={isAlreadySaved ? "Trip saved to My Trips" : "Save trip to My Trips"}
          >
            <BookmarkCheck size={17} aria-hidden="true" />
            <span>{isAlreadySaved ? "Saved to My Trips" : "Save Trip"}</span>
          </button>

          <button className="btn-share-trip" onClick={handleShare} aria-label="Share trip plan">
            {copied ? <Check size={17} aria-hidden="true" /> : <Share2 size={17} aria-hidden="true" />}
            <span>{copied ? "Details copied" : "Share plan"}</span>
          </button>
<<<<<<< HEAD
        </div>}
=======
        </div>
>>>>>>> origin/main
        {shareNotice && <p className="share-notice" role="status">{shareNotice}</p>}
      </div>

      {!feasible && destinations.length > 0 && <div className="no-results-panel" role="status">
        <h3>No feasible itinerary</h3>
        <p>{result.feasibility.reason === "essential_costs_exceed_budget"
          ? `Estimated essentials cost ${money(result.cost_breakdown?.essentials)} for the group, above your ${money(result.profile?.budget)} budget.`
          : "No schedule fits the current trip constraints."}</p>
      </div>}
      {/* Destination Grid */}
<<<<<<< HEAD
      {destinations.length ? <div className="results-section">
        <h3 className="section-title"><MapPin size={20} aria-hidden="true" /> Top recommended matches</h3>

        <div className="recommendations-grid">
          {destinations.map((d, index) => {
            const imgUrl = destinationImages[d.name] || fallbackDestinationImage;
            const route = d.travel_estimate;
            const range = route?.estimated_duration_range_minutes;
            const mode = d.transport?.selected_mode ?? d.transport?.recommended;
            const stay = d.accommodation?.recommended;
            const explanation = result.explanations?.explanations?.find((item) => item.destination_name === d.name);
            const tags = Array.isArray(d.activities) ? d.activities : d.activities?.destination_interest_tags ?? [];
            const isSelected = feasible && plannedId != null && d.id === plannedId;
            const origin = [result.profile?.origin_latitude, result.profile?.origin_longitude];
            const endpoint = [d.latitude, d.longitude];
=======
      {result.destinations?.length ? <div className="results-section">
        <h3 className="section-title"><MapPin size={20} aria-hidden="true" /> Top recommended matches</h3>

        <div className="recommendations-grid">
          {result.destinations?.map((d, index) => {
            const imgUrl = destinationImages[d.name] || fallbackDestinationImage;
>>>>>>> origin/main
            const isWithinBudget = d.cost?.status === "within_budget";

            return (
              <div key={d.id ?? d.name} className="dest-recommendation-card">
                
                {/* Image Header */}
                <div className="dest-img-box">
                    <img src={imgUrl} alt={`Landscape view of ${d.name}`} width="720" height="480" loading="lazy" onError={(event) => { event.currentTarget.onerror = null; event.currentTarget.src = fallbackDestinationImage; }} />
                  <div className="rank-badge">#{index + 1} Best Match</div>
                  {Number.isFinite(d.rating) && <div className="rating-badge">
                    <Star size={13} fill="#D97706" color="#D97706" aria-hidden="true" />
                    <span>{d.rating}</span>
                  </div>}
                </div>

                {/* Card Body */}
                <div className="dest-card-body">
                  <div className="dest-title-row">
                    <div>
                      <h4>{d.name}</h4>
                      <span className="dest-state"><MapPin size={13} aria-hidden="true" /> {d.state}</span>
                    </div>
                    <span className="travel-hrs-badge">
                      <Clock size={13} aria-hidden="true" /> {duration(route?.practical_duration_minutes ?? (Number.isFinite(d.travel_hours) ? d.travel_hours * 60 : null))} one way
                    </span>
                  </div>

                  {d.score_source === "ml_model" && Number.isFinite(d.ml_score) && <p className="result-detail">Personalized match: {(d.ml_score * 100).toFixed(0)}%</p>}
                  {!!explanation?.key_reasons?.length && <details className="result-detail"><summary>Why this match?</summary><ul>{explanation.key_reasons.map((reason) => <li key={reason}>{reason}</li>)}</ul></details>}
                  {route && <p className="result-detail">
                    {isSelected ? "Selected: " : "Estimated by: "}{route.selected_transport_name ?? mode?.name ?? "Road travel"}
                    {range && <> · {duration(range.low)}–{duration(range.high)}</>}<br />
                    {Number.isFinite(route.estimated_road_distance_km) && <>{route.estimated_road_distance_km} km by road · </>}
                    {route.routing_source === "road_network" ? "OSRM route" : "Estimated route"} · Not live traffic
                  </p>}
                  {[...origin, ...endpoint].every(Number.isFinite) && route && <details className="result-detail">
                    <summary>View route map</summary>
                    <RouteMap origin={origin} destination={endpoint} routingSource={route.routing_source} routeGeometry={route.route_geometry} />
                  </details>}
                  {stay && d.accommodation.nights > 0 && <p className="result-detail">Stay option: {stay.name ?? stay.type} · {money(stay.price_per_night)} per night (estimate)</p>}

                  {/* Weather Warning */}
                  {d.weather_warning && (
                    <div className={`weather-box ${(/rain/i.test(d.weather_warning) && !/^no rain/i.test(d.weather_warning)) ? "rain-warning" : "clear-weather"}`}>
                      {(/rain/i.test(d.weather_warning) && !/^no rain/i.test(d.weather_warning)) ? <AlertTriangle size={15} aria-hidden="true" /> : <CloudSun size={15} aria-hidden="true" />}
                      <span>{d.weather_warning}</span>
                    </div>
                  )}

                  {/* Cost Breakdown */}
                  {d.cost && (
                    <div className="cost-breakdown-box">
                      <div className="cost-header">
                        <div>
                          <span className="cost-label">{isSelected ? "Estimated group plan cost" : "Estimated group cost (not scheduled)"}</span>
                          <h4 className="total-cost-val">₹{d.cost.total?.toLocaleString()}</h4>
                        </div>
                        <span className={`budget-status-pill ${isWithinBudget ? "status-good" : "status-over"}`}>
<<<<<<< HEAD
                          {isWithinBudget ? <><CircleCheck size={14} aria-hidden="true" /> {money(d.cost.difference)} left in budget</> : <>{money(d.cost.difference)} over budget</>}
=======
                          {isWithinBudget ? <><CircleCheck size={14} aria-hidden="true" /> ₹{d.cost.difference?.toLocaleString()} within budget</> : <>₹{d.cost.difference?.toLocaleString()} over budget</>}
>>>>>>> origin/main
                        </span>
                      </div>

                      <div className="cost-grid-items">
                        <div className="cost-item">
                          <span><CarFront size={14} aria-hidden="true" /> Transport</span>
                          <strong>₹{d.cost.transport?.toLocaleString()}</strong>
                        </div>
                        <div className="cost-item">
                          <span><Hotel size={14} aria-hidden="true" /> Stay</span>
                          <strong>₹{d.cost.hotel?.toLocaleString()}</strong>
                        </div>
                        <div className="cost-item">
                          <span><Utensils size={14} aria-hidden="true" /> Food</span>
                          <strong>₹{d.cost.food?.toLocaleString()}</strong>
                        </div>
                        <div className="cost-item">
                          <span><Ticket size={14} aria-hidden="true" /> Activities</span>
                          <strong>₹{d.cost.activities?.toLocaleString()}</strong>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Activities List */}
                  {tags.length > 0 && <div className="activities-row">
                    <span className="act-label">Activities:</span>
                    {tags.map((act) => (
                      <span key={act} className="act-tag">{humanize(act)}</span>
                    ))}
                  </div>}
                </div>

              </div>
            );
          })}
        </div>
      </div> : <div className="no-results-panel" role="status"><h3>No destinations matched this trip</h3><p>Try a longer travel window or choose a different mix of activities, then generate a new plan.</p></div>}

      {/* Itinerary Timeline */}
      {Array.isArray(result.itinerary) && result.itinerary.length > 0 && (
        <div className="results-section itinerary-section">
          <h3 className="section-title"><Calendar size={18} aria-hidden="true" /> Customized Day-by-Day Itinerary</h3>

          <div className="timeline-wrapper">
            {result.itinerary.map((day) => (
              <div key={day.day} className="timeline-day-card">
                <div className="day-number-badge">Day {day.day}</div>
                <div className="day-info-box">
                  <h4><MapPin size={16} aria-hidden="true" /> {day.destination}</h4>
<<<<<<< HEAD
                  {day.date && <p className="result-detail">{day.date} · {day.weather_condition && day.weather_condition !== "unknown" ? humanize(day.weather_condition) : "Forecast unavailable"}</p>}
                  {day.weather && <p className="result-detail">
                    {Number.isFinite(day.weather.temperature_max) && <>High {day.weather.temperature_max}°C · </>}
                    {Number.isFinite(day.weather.precipitation_mm) && <>{day.weather.precipitation_mm} mm precipitation</>}
                  </p>}
                  <div className="day-activities-list optimized-blocks">
                    {(day.timeline ?? day.activities ?? []).map((item, i) => {
                      const block = typeof item === "string" ? { name: humanize(item) } : item;
                      return <div key={i} className="day-act-chip">
=======
                  <div className="day-activities-list">
                    {day.activities?.map((act, i) => (
                      <div key={i} className="day-act-chip">
>>>>>>> origin/main
                        <ArrowRight size={14} className="act-arrow" aria-hidden="true" />
                        {block.start_time && <strong>{block.start_time}–{block.end_time}</strong>}
                        <span>{block.name ?? blockLabels[block.kind]}</span>
                        {block.kind && <small>{blockLabels[block.kind] ?? humanize(block.kind)} · {duration(block.duration_minutes)}</small>}
                      </div>;
                    })}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {traces.length > 0 && <div className="results-section">
        <details className="result-detail">
          <summary>Agent execution traces ({traces.length})</summary>
          <ul>{traces.map((trace, i) => <li key={`${trace.agent}-${i}`}>
            <details><summary>{humanize(trace.agent)} · {trace.success ? "Completed" : "Not completed"} · {trace.execution_time_ms} ms</summary>
              {trace.error && <p>{trace.error}</p>}
              <pre>{JSON.stringify({ input: trace.input_summary, output: trace.output_summary }, null, 2)}</pre>
            </details>
          </li>)}</ul>
        </details>
      </div>}
    </div>
  );
}

export default TripResults;

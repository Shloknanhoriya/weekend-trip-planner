import { useState } from "react";
import {
  Search,
  MapPin,
  Clock,
  Star,
  ArrowUpRight,
  Compass,
  XCircle,
  Sparkles,
  SlidersHorizontal,
  Mountain,
  Sun,
  ShieldCheck,
  ArrowRight,
  X
} from "lucide-react";
import { destinationImages, fallbackDestinationImage } from "../data/destinationImages";
import IndiaTripMap from "./IndiaTripMap";

const SAMPLE_DESTINATIONS = [
  {
    name: "Dharamshala",
    state: "Himachal Pradesh",
    latitude: 32.219,
    longitude: 76.323,
    travel_hours: 4,
    rating: 4.5,
    highlight: "Tibetan Culture & Triund Trek",
    activities: ["mountains", "peaceful", "trekking", "nature"],
    description: "Nestled in the upper reaches of Kangra Valley, famous for serene monasteries, panoramic Dhauladhar mountain peaks, and the iconic Triund ridge trek."
  },
  {
    name: "Manali",
    state: "Himachal Pradesh",
    latitude: 32.2432,
    longitude: 77.1892,
    travel_hours: 7,
    rating: 4.6,
    highlight: "Snow Peaks & Solang Adventure",
    activities: ["mountains", "trekking", "adventure", "nature"],
    description: "A high-altitude Himalayan resort town renowned for snow-capped panoramas, Solang Valley paragliding, Beas river rafting, and cozy mountain cafes."
  },
  {
    name: "Rishikesh",
    state: "Uttarakhand",
    latitude: 30.0869,
    longitude: 78.2676,
    travel_hours: 6,
    rating: 4.4,
    highlight: "River Rafting & Ganga Aarti",
    activities: ["adventure", "trekking", "nature", "peaceful"],
    description: "The Yoga Capital of the World along the holy emerald Ganges, offering thrilling Grade-IV white-water rafting, cliff jumping, and peaceful sunset Aartis."
  },
  {
    name: "Dalhousie",
    state: "Himachal Pradesh",
    latitude: 32.5356,
    longitude: 75.528,
    travel_hours: 5,
    rating: 4.5,
    highlight: "Colonial Charm & Khajjiar Meadows",
    activities: ["mountains", "peaceful", "nature"],
    description: "A tranquil hill station built across five pine-clad hills, featuring Scottish colonial architecture, fresh mountain air, and the 'Mini Switzerland' of Khajjiar."
  },
  {
    name: "Kasol",
    state: "Himachal Pradesh",
    latitude: 32.0098,
    longitude: 77.3149,
    travel_hours: 6,
    rating: 4.4,
    highlight: "Parvati River & Kheerganga Trail",
    activities: ["mountains", "trekking", "peaceful", "nature"],
    description: "A scenic riverside hamlet in Parvati Valley, widely celebrated for pristine mountain air, bohemian riverside cafes, and trails to natural hot springs."
  },
  {
    name: "Shimla",
    state: "Himachal Pradesh",
    latitude: 31.1048,
    longitude: 77.1734,
    travel_hours: 9,
    rating: 4.5,
    highlight: "Pine Walks & The Ridge",
    activities: ["mountains", "peaceful", "nature", "trekking"],
    description: "A hillside capital of cedar lanes, colonial-era landmarks, and far-reaching Himalayan views."
  }
];

function ExploreDestinations({ onSelectDestination, onPlanForDestination, onPlanMyWeekend }) {
  const [searchTerm, setSearchTerm] = useState("");
  const [selectedActivity, setSelectedActivity] = useState("all");

  const activitiesList = ["all", "mountains", "trekking", "adventure", "peaceful", "nature"];

  const filteredDestinations = SAMPLE_DESTINATIONS.filter((dest) => {
    const matchesSearch =
      dest.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      dest.state.toLowerCase().includes(searchTerm.toLowerCase()) ||
      dest.activities.some((act) => act.toLowerCase().includes(searchTerm.toLowerCase()));
    const matchesActivity = selectedActivity === "all" || dest.activities.includes(selectedActivity);
    return matchesSearch && matchesActivity;
  });

  const scrollToFilters = () => {
    const el = document.getElementById("explore-controls-section");
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  };
  const scrollToMap = () => {
    const map = document.getElementById("explore-map-section");
    if (map) map.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  return (
    <div className="explore-container">
      {/* ── 1. TRAVEL HERO SECTION ── */}
      <section className="explore-hero animate-fade-in reveal-on-scroll" aria-label="Explore Destinations Hero">
        <div className="explore-hero-backdrop">
          <div className="hero-gradient-orb orb-1"></div>
          <div className="hero-gradient-orb orb-2"></div>
        </div>

        <div className="explore-hero-inner">
          <div className="explore-hero-text">
            <div className="explore-hero-badge">
              <Sparkles size={14} className="sparkle-icon" aria-hidden="true" />
              <span>Field notes / Northern India / 4–9 hrs away</span>
            </div>

            <h1 className="explore-hero-title">
              Find your<br /><span className="highlight-gradient">altitude.</span>
            </h1>

            <p className="explore-hero-subtitle">
              Six ways into the mountains. Choose a place on the map, find the pace that fits, and leave the logistics to your route plan.
            </p>

            {/* Clear "Plan My Weekend" Primary CTA + Filter Secondary CTA */}
            <div className="explore-hero-cta-group">
              <button
                className="btn-plan-weekend-cta"
                onClick={onPlanMyWeekend}
                aria-label="Plan My Weekend using AI Trip Planner"
              >
                <Compass size={18} aria-hidden="true" />
                <span>Build a route</span>
                <ArrowRight size={17} aria-hidden="true" />
              </button>

              <button
                className="btn-hero-filter"
                onClick={scrollToMap}
                aria-label="Jump to the interactive destination map"
              >
                <SlidersHorizontal size={17} aria-hidden="true" />
                <span>Explore the map</span>
              </button>
            </div>

            {/* Value Badges */}
            <div className="explore-hero-stats">
              <div className="hero-stat-item">
                <Mountain size={16} className="stat-icon" aria-hidden="true" />
                <span><strong>6</strong> Scenic Hill Stations</span>
              </div>
              <div className="hero-stat-item">
                <Clock size={16} className="stat-icon" aria-hidden="true" />
                <span><strong>≤ 9 hrs</strong> Travel Time</span>
              </div>
              <div className="hero-stat-item">
                <Sun size={16} className="stat-icon" aria-hidden="true" />
                <span><strong>Live</strong> Weather Data</span>
              </div>
              <div className="hero-stat-item">
                <ShieldCheck size={16} className="stat-icon" aria-hidden="true" />
                <span><strong>AI</strong> Budget Match</span>
              </div>
            </div>
          </div>

          {/* Hero Visual Preview Card */}
          <div className="explore-hero-visual" aria-hidden="true">
            <div className="hero-visual-card main-card">
              <img
                src={destinationImages.Manali}
                alt="Manali landscape"
                width="640"
                height="460"
                loading="eager"
                onError={(e) => {
                  e.currentTarget.onerror = null;
                  e.currentTarget.src = fallbackDestinationImage;
                }}
              />
              <div className="visual-card-content">
                <div className="visual-card-pill">
                  <Star size={12} fill="#F59E0B" color="#F59E0B" />
                  <span>4.6 • Top Rated</span>
                </div>
                <h3>Manali, Himachal</h3>
                <p>Snow-capped peaks, rafting & alpine pine trails</p>
              </div>
            </div>

            <div className="hero-visual-badge-floating">
              <span className="dot-pulse"></span>
              <span>Live Weather Ready</span>
            </div>
          </div>
        </div>
      </section>

      <div className="explore-atlas-layout">
        <div className="explore-catalogue">
      {/* ── SEARCH, FILTERS & DESTINATION INDEX ── */}
      <section
        id="explore-controls-section"
        className="explore-controls-section"
        aria-label="Filter destinations"
      >
        <div className="controls-header">
          <div>
            <h2 className="controls-heading">Pick a direction.</h2>
            <p className="controls-subheading">
              Filter by travel vibe or search directly by city, state, or activity tag.
            </p>
          </div>
          <div className="results-count-chip">
            Showing <strong>{filteredDestinations.length}</strong> of {SAMPLE_DESTINATIONS.length} spots
          </div>
        </div>

        <div className="explore-controls-bar">
          {/* Search Box */}
          <div className="search-box">
            <Search size={18} className="search-icon" aria-hidden="true" />
            <input
              type="text"
              name="destination-search"
              autoComplete="off"
              placeholder="Search by place, region, or activity…"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              aria-label="Search destinations by name, state, or activity"
            />
            {searchTerm && (
              <button
                className="search-clear-btn"
                onClick={() => setSearchTerm("")}
                aria-label="Clear search text"
              >
                <X size={16} />
              </button>
            )}
          </div>

          {/* Category Filter Pills */}
          <div className="activity-filters" role="group" aria-label="Filter by activity tag">
            {activitiesList.map((activity) => (
              <button
                key={activity}
                className={`activity-tag ${selectedActivity === activity ? "active" : ""}`}
                onClick={() => setSelectedActivity(activity)}
                aria-pressed={selectedActivity === activity}
              >
                {activity === "all" ? "All Vibe" : `#${activity}`}
              </button>
            ))}
          </div>
        </div>
      </section>

      {/* Destination index and empty state */}
      {filteredDestinations.length === 0 ? (
        <div className="explore-empty-state animate-fade-in" role="status">
          <div className="empty-icon-wrap">
            <XCircle size={44} className="empty-icon" />
          </div>
          <h3>No Destinations Found</h3>
          <p>
            No weekend spots match &quot;<strong>{searchTerm}</strong>&quot; with the selected filters.
            Try searching for another activity or reset all filters.
          </p>
          <button
            className="btn-reset-filters"
            onClick={() => {
              setSearchTerm("");
              setSelectedActivity("all");
            }}
          >
            Reset All Filters
          </button>
        </div>
      ) : (
        <div className="explore-grid" role="list">
          {filteredDestinations.map((dest) => {
            const imgUrl = destinationImages[dest.name] || fallbackDestinationImage;

            return (
              <article
                key={dest.name}
              className="destination-card animate-fade-in reveal-on-scroll"
                role="listitem"
              >
                {/* Image Container with Consistent 16:10 Aspect Ratio & Graceful Fallback */}
                <div className="card-image-box">
                  <img
                    src={imgUrl}
                    alt={`Scenic landscape view of ${dest.name}, ${dest.state}`}
                    width="720"
                    height="540"
                    loading="lazy"
                    onError={(e) => {
                      e.currentTarget.onerror = null;
                      e.currentTarget.src = fallbackDestinationImage;
                    }}
                  />
                  {/* Top Badges */}
                  <div className="card-overlay-badge rating-badge">
                    <Star size={13} fill="#F59E0B" color="#F59E0B" aria-hidden="true" />
                    <span>{dest.rating}</span>
                  </div>

                  <div className="card-overlay-badge travel-time-badge">
                    <Clock size={13} aria-hidden="true" />
                    <span>{dest.travel_hours} hrs</span>
                  </div>
                </div>

                {/* Card Body */}
                <div className="card-content">
                  <div className="card-top-row">
                    <div>
                      <h3 className="card-title">{dest.name}</h3>
                      <span className="state-subtitle">
                        <MapPin size={13} aria-hidden="true" /> {dest.state}
                      </span>
                    </div>
                    {dest.highlight && (
                      <span className="dest-highlight-pill">{dest.highlight}</span>
                    )}
                  </div>

                  <p className="card-desc">{dest.description}</p>

                  {/* Activity Tags */}
                  <div className="activities-tags" aria-label="Destination activities">
                    {dest.activities.map((act) => (
                      <span key={act} className="act-chip">
                        #{act}
                      </span>
                    ))}
                  </div>

                  {/* Card Actions */}
                  <div className="card-footer-actions">
                    <button
                      className="btn-view-details"
                      onClick={() => onSelectDestination(dest)}
                      aria-label={`View full details for ${dest.name}`}
                    >
                      View Details
                    </button>

                    <button
                      className="btn-quick-plan"
                      onClick={() => onPlanForDestination(dest)}
                      aria-label={`Plan trip to ${dest.name}`}
                    >
                      <span>Plan Trip</span>
                      <ArrowUpRight size={16} aria-hidden="true" />
                    </button>
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      )}
        </div>
        <aside className="explore-map-column" id="explore-map-section" aria-label="Destination map">
          <div className="explore-map-heading"><span>FIELD ATLAS / 06 PLACES</span><h2>Make the map<br />your starting point.</h2><p>Pan the northern hills. Each pin is a possible version of your weekend.</p></div>
          <IndiaTripMap onExplore={scrollToFilters} />
        </aside>
      </div>
    </div>
  );
}

export default ExploreDestinations;

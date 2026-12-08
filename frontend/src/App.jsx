import { useState, useEffect, useRef } from "react";
import { ArrowLeft, ArrowRight, ArrowUpRight, CalendarDays, CloudSun, Compass, WalletCards } from "lucide-react";
import Navbar from "./components/Navbar";
import Hero from "./components/Hero";
import ExploreDestinations from "./components/ExploreDestinations";
import DestinationModal from "./components/DestinationModal";
import TripPlannerForm from "./components/TripPlannerForm";
import TripResults from "./components/TripResults";
import MyTrips from "./components/MyTrips";
import AuthModal from "./components/AuthModal";
import IndiaTripMap from "./components/IndiaTripMap";
import { API_BASE } from "./lib/api";
import { destinationImages, fallbackDestinationImage } from "./data/destinationImages";
import "./App.css";
import "./Experiences.css";
import "./Routes.css";
import "./Responsive.css";
import "./Motion.css";
import "./Controls.css";
import "./Mosaic.css";
import "./Header.css";
import "./ExplorePage.css";
import "./ExplorePolish.css";
import "./ExploreUniform.css";
import "./NavigationPolish.css";
import "./TextScale.css";

function App() {
  const [activeTab, setActiveTab] = useState("home");
  const [selectedDestination, setSelectedDestination] = useState(null);
  const [isAuthOpen, setIsAuthOpen] = useState(false);
<<<<<<< HEAD
  const [deletedTrip, setDeletedTrip] = useState(null);
  const undoTimer = useRef(null);
=======
  const [authUser, setAuthUser] = useState(null);
  const [sessionExpiresAt, setSessionExpiresAt] = useState(null);
  const [authNotice, setAuthNotice] = useState("");
  const [deletedTrip, setDeletedTrip] = useState(null);
  const undoTimer = useRef(null);

  useEffect(() => {
    let mounted = true;
    fetch(`${API_BASE}/auth/me`, { credentials: "include" })
      .then(async (response) => {
        if (!response.ok) return;
        const session = await response.json();
        if (mounted) {
          setAuthUser(session.user);
          setSessionExpiresAt(session.expires_at);
        }
      })
      .catch(() => {})
      .finally(() => {
        if (mounted) setAuthNotice("");
      });
    return () => { mounted = false; };
  }, []);

  useEffect(() => {
    if (!sessionExpiresAt) return undefined;
    let timeoutId;
    const expireSession = () => {
      setAuthUser(null);
      setSessionExpiresAt(null);
      setAuthNotice("Your session expired. Please sign in again.");
    };
    const checkExpiry = () => {
      window.clearTimeout(timeoutId);
      const remaining = Date.parse(sessionExpiresAt) - Date.now();
      if (remaining <= 0) expireSession();
      else timeoutId = window.setTimeout(expireSession, remaining);
    };
    checkExpiry();
    document.addEventListener("visibilitychange", checkExpiry);
    return () => {
      window.clearTimeout(timeoutId);
      document.removeEventListener("visibilitychange", checkExpiry);
    };
  }, [sessionExpiresAt]);

  const handleAuthSuccess = (user, expiresAt) => {
    setAuthUser(user);
    setSessionExpiresAt(expiresAt);
    setAuthNotice("");
  };

  const handleSignOut = async () => {
    try {
      const response = await fetch(`${API_BASE}/auth/logout`, { method: "POST", credentials: "include" });
      if (!response.ok) throw new Error("The account service could not sign out.");
      setAuthUser(null);
      setSessionExpiresAt(null);
      setAuthNotice("You have signed out.");
    } catch {
      setAuthNotice("Could not sign out. Check that the account service is running and try again.");
    }
  };
>>>>>>> origin/main

  // Form state — exactly matching backend TripRequest schema. No changes here.
  const [form, setForm] = useState(() => ({
    location: "Delhi",
    budget: 15000,
    days: 2,
    people: 2,
    relationship: "couple",
    interests: ["mountains", "trekking"],
    max_travel_hours: 6,
    start_date: new Date(Date.now() + 86400000 * 3).toISOString().split("T")[0]
  }));

  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Saved Trips — persisted via localStorage (no database in original project)
  const [savedTrips, setSavedTrips] = useState(() => {
    try {
      const stored = localStorage.getItem("weekend_planner_saved_trips");
      return stored ? JSON.parse(stored) : [];
    } catch {
      return [];
    }
  });

  useEffect(() => {
    try {
      localStorage.setItem("weekend_planner_saved_trips", JSON.stringify(savedTrips));
    } catch (e) {
      console.error("Could not save to localStorage", e);
    }
  }, [savedTrips]);

  useEffect(() => () => window.clearTimeout(undoTimer.current), []);

  useEffect(() => {
    const revealTargets = document.querySelectorAll(".reveal-on-scroll");
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduceMotion || !("IntersectionObserver" in window)) {
      revealTargets.forEach((element) => element.classList.add("is-visible"));
      return undefined;
    }
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("is-visible");
        observer.unobserve(entry.target);
      });
    }, { threshold: 0.12, rootMargin: "0px 0px -36px 0px" });
    revealTargets.forEach((element) => observer.observe(element));
    return () => observer.disconnect();
  }, [activeTab]);

  // ── Trip planning: calls POST /plan-trip — unchanged business logic ──
  const planTrip = async (e) => {
    if (e && e.preventDefault) e.preventDefault();
    setLoading(true);
    setError(null);

    try {
      const response = await fetch(`${API_BASE}/plan-trip`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...form,
          budget: Number(form.budget),
          days: Number(form.days),
          people: Number(form.people),
          max_travel_hours: Number(form.max_travel_hours)
        })
      });

      const data = await response.json();

      if (!response.ok || data.error) {
        const detail = data.detail;
        setError(data.error || (typeof detail === "string" ? detail : detail?.[0]?.msg) || "We couldn’t build a plan from those details. Check your dates and try again.");
        setResult(null);
      } else {
        const enrichedResult = {
          ...data,
          id: Date.now().toString(),
          createdAt: new Date().toISOString()
        };
        setResult(enrichedResult);
        setActiveTab("results");
        window.scrollTo({ top: 0, behavior: "smooth" });
      }
    } catch {
      setError("Could not connect to the trip-planning service. Check that the FastAPI server is running, then try again.");
      setResult(null);
    } finally {
      setLoading(false);
    }
  };

  // Pre-fill interests without changing the travel limit from a destination card click
  const handleQuickPlanDestination = (dest) => {
    setForm((prev) => ({
      ...prev,
      interests: Array.from(new Set([...prev.interests, ...dest.activities]))
    }));
    setActiveTab("planner");
  };

  const handleSaveTrip = (tripToSave) => {
    if (!tripToSave) return;
    setSavedTrips((prev) => {
      const exists = prev.some((t) => t.id === tripToSave.id);
      if (exists) return prev;
      return [tripToSave, ...prev];
    });
  };

  const handleDeleteSavedTrip = (id) => {
    const trip = savedTrips.find((savedTrip) => savedTrip.id === id);
    if (!trip) return;
    window.clearTimeout(undoTimer.current);
    setDeletedTrip(trip);
    setSavedTrips((prev) => prev.filter((t) => t.id !== id));
    undoTimer.current = window.setTimeout(() => setDeletedTrip(null), 7000);
  };

  const handleUndoDelete = () => {
    if (!deletedTrip) return;
    window.clearTimeout(undoTimer.current);
    setSavedTrips((prev) => [deletedTrip, ...prev]);
    setDeletedTrip(null);
  };

  const handleViewSavedTrip = (trip) => {
    setResult(trip);
    setActiveTab("results");
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const navigateTo = (tab) => {
    setActiveTab(tab);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  return (
    <div className="app-shell">
      {/* ── Sticky Navigation ── */}
      <Navbar
        activeTab={activeTab}
        setActiveTab={navigateTo}
        onOpenAuth={() => setIsAuthOpen(true)}
        user={authUser}
        onSignOut={handleSignOut}
      />
<<<<<<< HEAD
=======
      {authNotice && <div className="auth-session-notice" role="status">{authNotice}</div>}
>>>>>>> origin/main
      {deletedTrip && <div className="undo-notice" role="status"><span>Trip removed from saved trips.</span><button onClick={handleUndoDelete}>Undo</button><button className="undo-dismiss" aria-label="Dismiss undo message" onClick={() => setDeletedTrip(null)}>×</button></div>}

      {/* ── Main View ── */}
      <a className="skip-link" href="#main-content">Skip to content</a>
      <main className="main-content" id="main-content" tabIndex="-1">
        <div key={activeTab} className="page-transition">

        {activeTab === "home" && (
          <div className="home-page">
            <Hero onStartPlanning={() => navigateTo("planner")} onExplore={() => navigateTo("explore")} />
            <section className="home-value-row reveal-on-scroll" aria-label="What your trip plan includes">
              <div className="home-value"><WalletCards size={21} aria-hidden="true" /><div><strong>Know before you go</strong><span>Clear costs, broken down</span></div></div>
              <div className="home-value"><CloudSun size={21} aria-hidden="true" /><div><strong>Follow the forecast</strong><span>Weather for your route</span></div></div>
              <div className="home-value"><CalendarDays size={21} aria-hidden="true" /><div><strong>Leave with a plan</strong><span>A day-by-day field guide</span></div></div>
            </section>
            <section className="home-section reveal-on-scroll" aria-labelledby="featured-heading">
              <div className="home-section-heading"><div><span className="eyebrow">Coordinates worth keeping</span><h2 id="featured-heading">Find your own<br />kind of distance.</h2></div><button className="text-link" onClick={() => navigateTo("explore")}>Open the atlas <ArrowUpRight size={16} aria-hidden="true" /></button></div>
              <div className="home-featured-grid">
                {[{ name: "Dharamshala", state: "Himachal Pradesh" }, { name: "Manali", state: "Himachal Pradesh" }, { name: "Rishikesh", state: "Uttarakhand" }].map((destination) => (
                  <button className="home-featured-card" key={destination.name} onClick={() => navigateTo("explore")} aria-label={`Explore ${destination.name}`}>
                    <img src={destinationImages[destination.name] || fallbackDestinationImage} alt={`${destination.name} landscape`} loading="lazy" width="720" height="540" onError={(event) => { event.currentTarget.onerror = null; event.currentTarget.src = fallbackDestinationImage; }} />
                    <span className="home-featured-card-info"><span>{destination.state}</span><h3>{destination.name}</h3></span>
                  </button>
                ))}
              </div>
            </section>
            <section className="home-map-section reveal-on-scroll" aria-labelledby="map-heading">
              <div className="home-map-copy"><span className="eyebrow">Routes, not just dots</span><h2 id="map-heading">The edge of the map is only a beginning.</h2><p>See how far a few free days can carry you. Explore a route, then shape it around your own time and budget.</p><button className="btn-primary" onClick={() => navigateTo("explore")}>Trace a route <ArrowRight size={16} aria-hidden="true" /></button></div>
              <IndiaTripMap onExplore={() => navigateTo("explore")} />
            </section>
            <section className="home-trips-preview reveal-on-scroll" aria-labelledby="home-trips-heading">
              <div className="home-section-heading"><div><span className="eyebrow">Your getaways</span><h2 id="home-trips-heading">My trips</h2></div><button className="text-link" onClick={() => navigateTo("saved")}>View saved trips <ArrowUpRight size={16} aria-hidden="true" /></button></div>
              {savedTrips.length ? <div className="home-trip-list">{savedTrips.slice(0, 2).map((trip) => <button className="home-trip-row" key={trip.id} onClick={() => handleViewSavedTrip(trip)}><span className="trip-row-icon"><Compass size={18} aria-hidden="true" /></span><span><strong>{trip.destinations?.[0]?.name || "Weekend escape"}</strong><small>{trip.profile?.days || 2} days · from {trip.profile?.starting_location || "India"}</small></span><span className="trip-row-arrow"><ArrowUpRight size={17} aria-hidden="true" /></span></button>)}</div> : <div className="home-empty-trips"><span className="empty-trip-mark"><Compass size={20} aria-hidden="true" /></span><div><strong>Your next getaway starts here</strong><p>Build a weekend plan around your budget and the things you enjoy.</p></div><button className="text-link" onClick={() => navigateTo("planner")}>Create a trip <ArrowRight size={16} aria-hidden="true" /></button></div>}
            </section>
          </div>
        )}

        {activeTab === "explore" && (
          <ExploreDestinations
            onSelectDestination={(dest) => setSelectedDestination(dest)}
            onPlanForDestination={(dest) => handleQuickPlanDestination(dest)}
            onPlanMyWeekend={() => navigateTo("planner")}
          />
        )}

        {activeTab === "planner" && (
          <TripPlannerForm
            form={form}
            setForm={setForm}
            onSubmit={planTrip}
            loading={loading}
            error={error}
          />
        )}

        {activeTab === "results" && (
          <>
            {/* Back link — pure UI navigation, no logic change */}
            <div className="results-back-strip">
              <button
                className="btn-back-to-planner"
                onClick={() => navigateTo("planner")}
                aria-label="Back to Trip Planner"
              >
                <ArrowLeft size={16} aria-hidden="true" />
                Back to Trip Planner
              </button>
            </div>
            <TripResults
              result={result}
              onSaveTrip={handleSaveTrip}
              savedTripIds={savedTrips.map((t) => t.id)}
            />
          </>
        )}

        {activeTab === "saved" && (
          <MyTrips
            savedTrips={savedTrips}
            onDeleteTrip={handleDeleteSavedTrip}
            onViewTrip={handleViewSavedTrip}
            onNavigateToPlanner={() => navigateTo("planner")}
          />
        )}

        </div>
      </main>

      {/* ── Destination Detail Modal ── */}
      {selectedDestination && (
        <DestinationModal
          destination={selectedDestination}
          onClose={() => setSelectedDestination(null)}
          onPlanTrip={(dest) => handleQuickPlanDestination(dest)}
        />
      )}

      {/* ── Auth Modal (frontend-only UI) ── */}
      <AuthModal
        isOpen={isAuthOpen}
        onClose={() => setIsAuthOpen(false)}
        onAuthSuccess={handleAuthSuccess}
      />

      {/* ── Footer ── */}
      <footer className="app-footer" role="contentinfo">
        <div className="footer-inner">
          <div>
            <div className="footer-brand">Weekend<span>Escapes</span></div>
            <p>Field notes for the nearby unknown.</p>
          </div>
          <nav className="footer-links" aria-label="Footer navigation">
            <button onClick={() => navigateTo("explore")}>Explore</button>
            <button onClick={() => navigateTo("planner")}>Plan a Trip</button>
            <button onClick={() => navigateTo("saved")}>My Trips</button>
            <button onClick={() => setIsAuthOpen(true)}>Sign In</button>
          </nav>
        </div>
      </footer>
    </div>
  );
}

export default App;

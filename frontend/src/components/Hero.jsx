import { lazy, Suspense, useEffect, useRef, useState } from "react";
import { ArrowDownRight, ArrowRight, LocateFixed, Pause, Play } from "lucide-react";
import { destinationImages, fallbackDestinationImage } from "../data/destinationImages";

const TravelScene = lazy(() => import("./TravelScene.jsx"));
const WAYPOINTS = [
  { name: "Dharamshala", region: "Kangra Valley", coordinate: "32.22° N / 76.32° E" },
  { name: "Manali", region: "Beas Valley", coordinate: "32.24° N / 77.19° E" },
  { name: "Rishikesh", region: "Upper Ganges", coordinate: "30.09° N / 78.27° E" },
];

export default function Hero({ onStartPlanning, onExplore }) {
  const sceneFrame = useRef(null);
  const [loadScene, setLoadScene] = useState(false);
  const [activeWaypoint, setActiveWaypoint] = useState(1);
  const [motionPaused, setMotionPaused] = useState(() => window.matchMedia("(prefers-reduced-motion: reduce)").matches);

  useEffect(() => {
    const frame = sceneFrame.current;
    if (!frame) return undefined;
    if (!("IntersectionObserver" in window)) {
      const frameId = window.requestAnimationFrame(() => setLoadScene(true));
      return () => window.cancelAnimationFrame(frameId);
    }
    const observer = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) return;
      setLoadScene(true);
      observer.disconnect();
    }, { rootMargin: "160px" });
    observer.observe(frame);
    return () => observer.disconnect();
  }, []);

  const waypoint = WAYPOINTS[activeWaypoint];
  return (
    <section className="home-hero" aria-labelledby="home-title">
      <div className="hero-atmosphere" aria-hidden="true" />
      <div className="hero-gridline hero-gridline-vertical" aria-hidden="true" />
      <div className="hero-gridline hero-gridline-horizontal" aria-hidden="true" />
      <div className="home-hero-image" ref={sceneFrame}>
        <img className="home-hero-fallback" src={destinationImages.Manali} alt="" width="1600" height="1000" fetchPriority="high" onError={(event) => { event.currentTarget.onerror = null; event.currentTarget.src = fallbackDestinationImage; }} />
        {loadScene && <Suspense fallback={null}><TravelScene selectedIndex={activeWaypoint} onSelect={setActiveWaypoint} paused={motionPaused} /></Suspense>}
      </div>
      <div className="hero-copy-wrap">
        <p className="hero-kicker"><span className="live-indicator" /> WeekendEscapes <span className="kicker-divider">/</span> Field notes for the nearby unknown</p>
        <h1 id="home-title"><span>Leave the</span><span>known <i>behind.</i></span></h1>
        <p className="home-hero-description">A few days can take you somewhere else entirely. Find a route into the mountains, with the time, weather, and cost already figured out.</p>
        <div className="home-hero-actions">
          <button className="btn-primary" onClick={onStartPlanning}>Build your escape <ArrowRight size={16} aria-hidden="true" /></button>
          <button className="hero-text-action" onClick={onExplore}>Explore the atlas <ArrowDownRight size={17} aria-hidden="true" /></button>
        </div>
        <div className="hero-annotation" aria-live="polite">
          <LocateFixed size={15} aria-hidden="true" />
          <div><span>Selected waypoint / {String(activeWaypoint + 1).padStart(2, "0")}</span><strong>{waypoint.name} · {waypoint.region}</strong><small>{waypoint.coordinate}</small></div>
        </div>
      </div>
      <div className="hero-side-label" aria-hidden="true"><span>32° 14′ N</span><span>01 — 03</span><span>HIMALAYAN ROUTE</span></div>
      <div className="hero-waypoints" role="group" aria-label="Choose a route waypoint">
        <span className="waypoints-label">Trace a route</span>
        <div className="waypoint-track" aria-hidden="true"><span style={{ "--route-progress": (activeWaypoint * 50) + "%" }} /></div>
        {WAYPOINTS.map((point, index) => (
          <button key={point.name} className={`waypoint-button ${index === activeWaypoint ? "active" : ""}`} onClick={() => setActiveWaypoint(index)} aria-pressed={index === activeWaypoint} aria-label={`Select ${point.name} waypoint`}>
            <span className="waypoint-dot" /><span>{point.name}</span>
          </button>
        ))}
      </div>
      <div className="hero-scroll-cue"><span>Scroll to explore</span><i /></div>
      <button className="scene-motion-toggle" onClick={() => setMotionPaused((paused) => !paused)} aria-pressed={motionPaused} aria-label={motionPaused ? "Resume landscape motion" : "Pause landscape motion"}>
        {motionPaused ? <Play size={13} aria-hidden="true" /> : <Pause size={13} aria-hidden="true" />}
        <span>{motionPaused ? "Resume motion" : "Pause motion"}</span>
      </button>
    </section>
  );
}

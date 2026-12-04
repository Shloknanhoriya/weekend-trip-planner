import { Trash2, Calendar, Compass, ArrowUpRight, BookmarkX, Route } from "lucide-react";
import { destinationImages, fallbackDestinationImage } from "../data/destinationImages";

function MyTrips({ savedTrips, onDeleteTrip, onViewTrip, onNavigateToPlanner }) {
  if (!savedTrips || savedTrips.length === 0) {
    return (
      <section className="journal-empty reveal-on-scroll">
        <div className="journal-empty-art" aria-hidden="true"><span /><span /><span /><Route size={36} /></div>
        <p className="page-kicker">Personal atlas / 00 entries</p>
        <h1>The map is<br /><em>still yours.</em></h1>
        <p className="journal-empty-copy">Your saved routes will live here. Start with a city, a few days, and see where the mountains take you.</p>
        <button className="journal-primary-action" onClick={onNavigateToPlanner}><Compass size={16} aria-hidden="true" /> Plan a first escape <ArrowUpRight size={16} aria-hidden="true" /></button>
        <BookmarkX className="journal-empty-icon" size={17} aria-hidden="true" />
      </section>
    );
  }

  return (
    <section className="journal-page reveal-on-scroll">
      <header className="journal-header">
        <div><p className="page-kicker">Personal atlas / {String(savedTrips.length).padStart(2, "0")} {savedTrips.length === 1 ? "entry" : "entries"}</p><h1>Places you’ve<br /><em>kept close.</em></h1></div>
        <p>Routes worth remembering.<br />Pick up where you left off.</p>
      </header>
      <div className="journal-grid">
        {savedTrips.map((trip, index) => {
          const mainDest = trip.destinations?.[0];
          const destName = mainDest?.name || "Weekend Trip";
          const location = trip.profile?.starting_location || "Origin";
          const image = destinationImages[destName] || fallbackDestinationImage;
          return (
            <article key={trip.id} className={`journal-entry ${index === 0 ? "journal-entry-featured" : ""}`}>
              <button className="journal-entry-image" onClick={() => onViewTrip(trip)} aria-label={`Open trip to ${destName}`}>
                <img src={image} alt={`Landscape near ${destName}`} width="900" height="620" loading="lazy" onError={(event) => { event.currentTarget.onerror = null; event.currentTarget.src = fallbackDestinationImage; }} />
                <span className="journal-entry-number">ENTRY / {String(index + 1).padStart(2, "0")}</span>
                <span className="journal-entry-image-title">{destName}</span>
                <span className="journal-entry-open"><ArrowUpRight size={18} aria-hidden="true" /></span>
              </button>
              <div className="journal-entry-info">
                <div><p className="journal-entry-label">FROM {location.toUpperCase()} <i>·</i> {trip.profile?.days || 2} DAYS</p><h2>{destName}<span> — weekend route</span></h2></div>
                {mainDest?.cost && <div className="journal-cost"><small>ESTIMATED TOTAL</small><strong>₹{mainDest.cost.total?.toLocaleString("en-IN")}</strong></div>}
              </div>
              <div className="journal-entry-footer">
                <span><Calendar size={13} aria-hidden="true" /> Saved to your atlas</span>
                <button onClick={() => onViewTrip(trip)}>Open itinerary <ArrowUpRight size={14} aria-hidden="true" /></button>
                <button className="journal-delete" onClick={() => onDeleteTrip(trip.id)} aria-label={`Remove saved trip to ${destName}`} title="Remove trip"><Trash2 size={15} aria-hidden="true" /></button>
              </div>
            </article>
          );
        })}
        <button className="journal-add-entry" onClick={onNavigateToPlanner}><span>+</span><strong>Plot another route</strong><small>Make a new memory.</small><ArrowUpRight size={16} aria-hidden="true" /></button>
      </div>
    </section>
  );
}

export default MyTrips;

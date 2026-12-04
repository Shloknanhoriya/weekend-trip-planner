import { useEffect, useRef } from "react";
import { X, MapPin, Clock, Mountain, CheckCircle2, Compass, Star } from "lucide-react";
import { destinationImages, fallbackDestinationImage } from "../data/destinationImages";

function DestinationModal({ destination, onClose, onPlanTrip }) {
  const dialogRef = useRef(null);
  const closeButtonRef = useRef(null);
  useEffect(() => {
    if (!destination) return undefined;
    const previouslyFocused = document.activeElement;
    closeButtonRef.current?.focus();
    return () => previouslyFocused?.focus?.();
  }, [destination, onClose]);

  if (!destination) return null;

  const imgUrl = destinationImages[destination.name] || fallbackDestinationImage;

  return (
    <div
      className="modal-backdrop animate-fade-in"
      onClick={onClose}
      onKeyDown={(event) => {
        if (event.key === "Escape") onClose();
        if (event.key === "Tab") {
          const focusable = dialogRef.current?.querySelectorAll('button:not([disabled]), [href], input:not([disabled]), [tabindex]:not([tabindex="-1"])');
          if (!focusable?.length) return;
          const first = focusable[0];
          const last = focusable[focusable.length - 1];
          if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
          else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
        }
      }}
      role="dialog"
      aria-modal="true"
      aria-labelledby="modal-dest-title"
    >
      <div ref={dialogRef} className="modal-content" onClick={(e) => e.stopPropagation()}>
        <button
          ref={closeButtonRef}
          className="modal-close-btn"
          onClick={onClose}
          aria-label="Close modal"
        >
          <X size={18} />
        </button>

        {/* Modal Header */}
        <div className="modal-image-header">
          <img
            src={imgUrl}
            alt={`Landscape view of ${destination.name}`}
            width="1000"
            height="560"
            onError={(e) => {
              e.currentTarget.onerror = null;
              e.currentTarget.src = fallbackDestinationImage;
            }}
          />
          <div className="modal-image-overlay">
            <span className="modal-rating-badge"><Star size={13} fill="currentColor" aria-hidden="true" /> {destination.rating} / 5.0</span>
            <h2 id="modal-dest-title">{destination.name}</h2>
            <p><MapPin size={14} aria-hidden="true" /> {destination.state}, India</p>
          </div>
        </div>

        {/* Modal Body */}
        <div className="modal-body">
          <div className="modal-meta-grid">
            <div className="meta-box">
              <Clock className="meta-icon" size={18} aria-hidden="true" />
              <div>
                <span className="meta-label">Est. Travel Duration</span>
                <span className="meta-value">{destination.travel_hours} Hours</span>
              </div>
            </div>

            <div className="meta-box">
              <Mountain className="meta-icon" size={18} aria-hidden="true" />
              <div>
                <span className="meta-label">Coordinates</span>
                <span className="meta-value">{destination.latitude.toFixed(2)}° N, {destination.longitude.toFixed(2)}° E</span>
              </div>
            </div>
          </div>

          <div className="modal-section">
            <h3>Overview</h3>
            <p className="modal-description">
              {destination.description || `${destination.name} is one of the premier weekend travel destinations in ${destination.state}, offering stunning natural vistas, serene outdoor environments, and rich cultural experiences.`}
            </p>
          </div>

          <div className="modal-section">
            <h3>Popular Activities</h3>
            <div className="modal-activities-list">
              {destination.activities.map((act) => (
                <div key={act} className="activity-item">
                  <CheckCircle2 size={16} className="check-icon" aria-hidden="true" />
                  <span>{act.charAt(0).toUpperCase() + act.slice(1)}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Action Row */}
          <div className="modal-actions">
            <button className="btn-modal-cancel" onClick={onClose}>
              Close
            </button>
            <button
              className="btn-modal-plan"
              onClick={() => {
                onClose();
                onPlanTrip(destination);
              }}
            >
              <Compass size={17} aria-hidden="true" />
              <span>Plan Trip to {destination.name}</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

export default DestinationModal;

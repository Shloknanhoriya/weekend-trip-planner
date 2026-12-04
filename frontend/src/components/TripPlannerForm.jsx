import { useState } from "react";
import { ArrowLeft, ArrowRight, MapPin, DollarSign, Calendar, Users, HeartHandshake, Clock, Sparkles, AlertCircle, Compass, Heart, UsersRound, House, Backpack } from "lucide-react";

function TripPlannerForm({ form, setForm, onSubmit, loading, error }) {
  const [step, setStep] = useState(0);
  const interestsList = ["mountains", "peaceful", "trekking", "adventure", "nature"];
  const relationshipOptions = [
    { value: "couple", label: "Couple", icon: Heart },
    { value: "friends", label: "Friends", icon: UsersRound },
    { value: "family", label: "Family", icon: House },
    { value: "solo", label: "Solo", icon: Backpack }
  ];
  const presetBudgets = [8000, 12000, 18000, 25000];
  const stages = [
    { title: "Starting point", caption: "Where your route begins" },
    { title: "Your window", caption: "Time, people & budget" },
    { title: "Your kind of escape", caption: "Choose a pace" },
  ];

  const handleChange = (event) => {
    const { name, value } = event.target;
    setForm((prev) => ({ ...prev, [name]: value }));
  };
  const handleInterestToggle = (interest) => {
    setForm((prev) => ({
      ...prev,
      interests: prev.interests.includes(interest)
        ? prev.interests.length > 1 ? prev.interests.filter((item) => item !== interest) : prev.interests
        : [...prev.interests, interest]
    }));
  };
  const adjustCounter = (field, delta, min = 1, max = 14) => {
    setForm((prev) => ({ ...prev, [field]: Math.min(max, Math.max(min, Number(prev[field] || 1) + delta)) }));
  };
  const continueToNextStage = (event) => {
    const formElement = event.currentTarget.closest("form");
    const requiredFields = formElement?.querySelectorAll("input[required]") || [];
    for (const field of requiredFields) {
      if (!field.reportValidity()) return;
    }
    setStep((current) => Math.min(stages.length - 1, current + 1));
  };

  return (
    <section className="planner-experience reveal-on-scroll">
      <header className="planner-intro">
        <p className="planner-kicker"><span className="live-indicator" /> Expedition builder / 01—03</p>
        <h1>Make room<br /><span>for elsewhere.</span></h1>
        <p>Three quick coordinates. We’ll find the mountain route that fits.</p>
      </header>
      <div className="planner-layout">
        <nav className="planner-steps" aria-label="Trip planning progress">
          {stages.map((stage, index) => (
            <button type="button" key={stage.title} className={`planner-step ${index === step ? "active" : ""} ${index < step ? "complete" : ""}`} onClick={() => index <= step && setStep(index)} aria-current={index === step ? "step" : undefined} disabled={index > step}>
              <span className="planner-step-number">{index < step ? "✓" : `0${index + 1}`}</span>
              <span className="planner-step-copy"><strong>{stage.title}</strong><small>{stage.caption}</small></span>
            </button>
          ))}
          <div className="planner-step-note"><Compass size={17} aria-hidden="true" /><span>Built around your time away, not a template.</span></div>
        </nav>
        <div className="planner-stage">
          <div className="planner-stage-heading">
            <span>Stage 0{step + 1} <i>/ 03</i></span>
            <h2>{stages[step].title}</h2>
            <p>{stages[step].caption}</p>
          </div>
          {error && <div className="error-banner" role="alert"><AlertCircle size={18} aria-hidden="true" /><span>{error}</span></div>}
          <form onSubmit={onSubmit} className="planner-form">
            {step === 0 && (
              <div className="planner-fields planner-fields-origin">
                <div className="input-group">
                  <label htmlFor="input-location"><MapPin size={16} aria-hidden="true" /> Start from</label>
                  <input id="input-location" type="text" name="location" placeholder="e.g. Delhi, Chandigarh, Dehradun…" autoComplete="off" value={form.location} onChange={handleChange} required />
                  <small>Your starting city sets a realistic travel radius.</small>
                </div>
                <div className="input-group">
                  <label htmlFor="input-start-date"><Calendar size={16} aria-hidden="true" /> Leave on</label>
                  <input id="input-start-date" type="date" name="start_date" value={form.start_date} onChange={handleChange} required />
                  <small>We’ll check the forecast for your dates.</small>
                </div>
              </div>
            )}
            {step === 1 && (
              <div className="planner-fields planner-fields-window">
                <div className="input-group budget-field">
                  <div className="label-row"><label htmlFor="input-budget"><DollarSign size={16} aria-hidden="true" /> Total budget · ₹</label><strong className="budget-display">₹{Number(form.budget).toLocaleString("en-IN")}</strong></div>
                  <div className="budget-control-row">
                    <input id="budget-range" className="budget-range" type="range" min="3000" max="50000" step="1000" value={Math.min(50000, Math.max(3000, Number(form.budget) || 3000))} onChange={(event) => setForm((prev) => ({ ...prev, budget: Number(event.target.value) }))} aria-label="Adjust trip budget" />
                    <input id="input-budget" type="number" name="budget" min="1000" step="500" value={form.budget} onChange={handleChange} aria-label="Enter exact trip budget in rupees" required />
                  </div>
                  <div className="budget-range-scale"><span>₹3k</span><span>₹50k</span></div>
                  <div className="budget-presets" aria-label="Preset budget options">
                    {presetBudgets.map((value) => <button type="button" key={value} className={`preset-chip ${Number(form.budget) === value ? "selected" : ""}`} onClick={() => setForm((prev) => ({ ...prev, budget: value }))}>₹{value.toLocaleString("en-IN")}</button>)}
                  </div>
                </div>
                <div className="planner-counter-row">
                  <div className="input-group">
                    <span className="input-label" id="days-label"><Calendar size={16} aria-hidden="true" /> Time away</span>
                    <div className="counter-box"><button type="button" onClick={() => adjustCounter("days", -1, 1, 14)} aria-label="Decrease days">−</button><span aria-live="polite" aria-labelledby="days-label">{form.days} {form.days === 1 ? "day" : "days"}</span><button type="button" onClick={() => adjustCounter("days", 1, 1, 14)} aria-label="Increase days">+</button></div>
                  </div>
                  <div className="input-group">
                    <span className="input-label" id="people-label"><Users size={16} aria-hidden="true" /> Travellers</span>
                    <div className="counter-box"><button type="button" onClick={() => adjustCounter("people", -1, 1, 20)} aria-label="Decrease travelers">−</button><span aria-live="polite" aria-labelledby="people-label">{form.people} {form.people === 1 ? "person" : "people"}</span><button type="button" onClick={() => adjustCounter("people", 1, 1, 20)} aria-label="Increase travelers">+</button></div>
                  </div>
                </div>
                <div className="input-group travel-window">
                  <label htmlFor="input-travel-hours"><Clock size={16} aria-hidden="true" /> Max time on the road</label>
                  <div className="slider-wrapper"><input id="input-travel-hours" type="range" name="max_travel_hours" min="1" max="12" value={form.max_travel_hours} onChange={handleChange} aria-valuemin={1} aria-valuemax={12} aria-valuenow={form.max_travel_hours} /><span className="slider-value">{form.max_travel_hours} hrs</span></div>
                </div>
              </div>
            )}
            {step === 2 && (
              <div className="planner-fields planner-fields-vibe">
                <div className="input-group">
                  <span className="input-label"><HeartHandshake size={16} aria-hidden="true" /> Who’s coming along?</span>
                  <div className="relationship-grid" role="group" aria-label="Travel group type">
                    {relationshipOptions.map((option) => <button type="button" key={option.value} className={`relation-card ${form.relationship === option.value ? "selected" : ""}`} onClick={() => setForm((prev) => ({ ...prev, relationship: option.value }))} aria-pressed={form.relationship === option.value}><option.icon size={19} aria-hidden="true" /><span>{option.label}</span></button>)}
                  </div>
                </div>
                <div className="input-group">
                  <span className="input-label"><Compass size={16} aria-hidden="true" /> What do you want more of?</span>
                  <div className="interests-grid" role="group" aria-label="Choose at least one activity">
                    {interestsList.map((interest) => {
                      const selected = form.interests.includes(interest);
                      return <button type="button" key={interest} className={`interest-pill ${selected ? "selected" : ""}`} onClick={() => handleInterestToggle(interest)} aria-pressed={selected}>{interest}</button>;
                    })}
                  </div>
                </div>
                <div className="planner-summary-line"><span>Your coordinates</span><strong>{form.location || "Starting city"} <i>→</i> {form.days} days <i>·</i> ₹{Number(form.budget).toLocaleString("en-IN")} <i>·</i> {form.people} travellers</strong></div>
              </div>
            )}
            <div className="planner-stage-actions">
              {step > 0 && <button className="planner-back" type="button" onClick={() => setStep(step - 1)}><ArrowLeft size={15} aria-hidden="true" /> Previous</button>}
              {step < stages.length - 1
                ? <button className="planner-next" type="button" onClick={continueToNextStage}>Continue <ArrowRight size={16} aria-hidden="true" /></button>
                : <button className="planner-next" type="submit" disabled={loading}>{loading ? <><span className="planner-spinner" aria-hidden="true" /> Mapping your route…</> : <><Sparkles size={16} aria-hidden="true" /> Find my route</>}</button>}
            </div>
          </form>
        </div>
      </div>
    </section>
  );
}

export default TripPlannerForm;

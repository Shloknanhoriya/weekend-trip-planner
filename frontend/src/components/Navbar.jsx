import { useState } from "react";
import { Compass, MapPin, Calendar, Heart, User, Menu, X, LogOut } from "lucide-react";

function Navbar({ activeTab, setActiveTab, onOpenAuth, user, onSignOut }) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const navItems = [
    { id: "home", label: "Home", icon: Compass },
    { id: "explore", label: "Explore", icon: MapPin },
    { id: "planner", label: "Planner", icon: Calendar },
    { id: "saved", label: "My Trips", icon: Heart },
  ];

  const handleNavClick = (id) => {
    setActiveTab(id);
    setMobileMenuOpen(false);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  return (
    <header className="navbar-container" role="banner">
      <div className="navbar-inner">
        
        {/* Brand Logo */}
        <button
          className="navbar-brand"
          onClick={() => handleNavClick("home")}
          aria-label="WeekendEscapes Home"
        >
          <div className="logo-icon-wrapper">
            <Compass className="logo-icon" size={22} aria-hidden="true" />
          </div>
          <div className="brand-text">
            <span className="brand-title">Weekend<span className="text-accent">Escapes</span></span>
            <span className="brand-subtitle">The Himalayan field guide</span>
          </div>
        </button>

        {/* Desktop Navigation Links */}
        <nav className="navbar-links" aria-label="Main Navigation">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                className={`nav-link ${isActive ? "active" : ""}`}
                onClick={() => handleNavClick(item.id)}
                aria-current={isActive ? "page" : undefined}
                disabled={item.disabled}
                aria-disabled={item.disabled || undefined}
              >
                <Icon className="nav-icon" size={17} aria-hidden="true" />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        {/* Right Actions */}
        <div className="navbar-actions">
          <button
            className="btn-user-auth"
            onClick={user ? onSignOut : onOpenAuth}
            aria-label={user ? `Sign out ${user.name}` : "Sign in"}
            title={user ? `Signed in as ${user.email}` : undefined}
          >
            {user ? <LogOut size={16} aria-hidden="true" /> : <User size={17} aria-hidden="true" />}
            <span className="auth-label">{user ? "Sign out" : "Sign in"}</span>
          </button>

          {/* Mobile Menu Toggle */}
          <button
            className="btn-mobile-toggle"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            aria-expanded={mobileMenuOpen}
            aria-label={mobileMenuOpen ? "Close menu" : "Open menu"}
          >
            {mobileMenuOpen ? <X size={22} /> : <Menu size={22} />}
          </button>
        </div>
      </div>

      {/* Mobile Menu Drawer */}
      {mobileMenuOpen && (
        <nav className="mobile-drawer animate-fade-in" aria-label="Mobile Navigation">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                className={`mobile-nav-link ${isActive ? "active" : ""}`}
                onClick={() => handleNavClick(item.id)}
                aria-current={isActive ? "page" : undefined}
                disabled={item.disabled}
                aria-disabled={item.disabled || undefined}
              >
                <Icon size={18} aria-hidden="true" />
                <span>{item.label}</span>
              </button>
            );
          })}

          <div className="mobile-drawer-divider" />

          <button
            className="mobile-auth-btn"
            onClick={() => {
              if (user) onSignOut();
              else onOpenAuth();
              setMobileMenuOpen(false);
            }}
          >
            {user ? <LogOut size={18} aria-hidden="true" /> : <User size={18} aria-hidden="true" />}
            <span>{user ? "Sign out" : "Sign in / Register"}</span>
          </button>
        </nav>
      )}
    </header>
  );
}

export default Navbar;

import { useEffect, useRef } from "react";
import { Compass, X } from "lucide-react";

export default function AuthModal({ isOpen, onClose }) {
  const dialog = useRef(null);
  useEffect(() => {
    if (!isOpen) return;
    const previous = document.activeElement;
    const element = dialog.current;
    element.showModal();
    return () => { element.close(); previous?.focus(); };
  }, [isOpen]);
  return (
    <dialog ref={dialog} className="auth-modal-card" aria-labelledby="account-title"
      onCancel={(event) => { event.preventDefault(); onClose(); }}>
      <button type="button" className="auth-close-btn" onClick={onClose} aria-label="Close account notice"><X size={18} /></button>
      <div className="auth-header">
        <div className="auth-logo"><Compass size={22} aria-hidden="true" /></div>
        <h2 id="account-title">Accounts aren’t available in this build</h2>
        <p>You can still plan trips and save them in this browser without signing in.</p>
      </div>
    </dialog>
  );
}

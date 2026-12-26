import { useEffect, useRef, useState } from "react";
import {
  submitDealrRequest,
  type DealrRequestType,
} from "../lib/firebaseCatalog";

interface RequestModalProps {
  open: boolean;
  defaultType?: DealrRequestType;
  onClose: () => void;
}

const TYPE_OPTIONS: Array<{
  id: DealrRequestType;
  label: string;
  placeholder: string;
}> = [
  {
    id: "store",
    label: "Store",
    placeholder: "e.g. Checkers, Makro, Clicks, Food Lover's Market",
  },
  {
    id: "product",
    label: "Product / Brand",
    placeholder: "e.g. Nivea roll-on, Clover 2L milk, All Gold jam",
  },
  {
    id: "theme",
    label: "This time it's... theme",
    placeholder: "e.g. Easter, Braai Day, Winter Essentials",
  },
];

export function RequestModal({
  open,
  defaultType = "store",
  onClose,
}: RequestModalProps) {
  const [type, setType] = useState<DealrRequestType>(defaultType);
  const [name, setName] = useState("");
  const [note, setNote] = useState("");
  const [email, setEmail] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const nameInputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    if (!open) return;
    setType(defaultType);
    setSubmitted(false);
    setError(null);
    const timer = window.setTimeout(() => {
      nameInputRef.current?.focus();
    }, 120);
    return () => window.clearTimeout(timer);
  }, [open, defaultType]);

  useEffect(() => {
    if (!open) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  const activeOption =
    TYPE_OPTIONS.find((opt) => opt.id === type) ?? TYPE_OPTIONS[0];

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const cleanedName = name.trim();
    if (cleanedName.length < 2) {
      setError("Please enter a store, product, or theme name.");
      return;
    }

    setSubmitting(true);
    setError(null);
    try {
      await submitDealrRequest({
        type,
        name: cleanedName,
        note,
        email,
        source_path: window.location.pathname || "/",
      });
      setSubmitted(true);
      setName("");
      setNote("");
      setEmail("");
    } catch {
      setError("Could not send your request right now. Please try again.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      className="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-labelledby="request-modal-title"
      onClick={onClose}
    >
      <div
        className="modal-panel modal-panel--compact"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="modal-header">
          <div>
            <h2 id="request-modal-title" className="modal-title">
              Request a store or product
            </h2>
            <p className="modal-subtitle">
              Tell us what you want compared next. Every request helps us bring
              more South African retailers onboard.
            </p>
          </div>
          <button
            type="button"
            className="btn-secondary modal-close-desktop"
            onClick={onClose}
          >
            Close
          </button>
        </div>

        <div className="modal-body">
          {submitted ? (
            <div className="request-success">
              <p className="request-success__title">
                Thanks, we&apos;ve logged your request.
              </p>
              <p className="modal-subtitle">
                We review shopper requests every week when adding stores,
                brands, and seasonal specials.
              </p>
              <div className="request-actions">
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={() => setSubmitted(false)}
                >
                  Submit another
                </button>
                <button
                  type="button"
                  className="btn-primary"
                  onClick={onClose}
                >
                  Done
                </button>
              </div>
            </div>
          ) : (
            <form className="request-form" onSubmit={handleSubmit}>
              <div className="request-field">
                <label className="modal-variants__label">
                  What are you requesting?
                </label>
                <div
                  className="request-type-grid"
                  role="group"
                  aria-label="Request category"
                >
                  {TYPE_OPTIONS.map((opt) => (
                    <button
                      key={opt.id}
                      type="button"
                      className={`request-type-btn${
                        type === opt.id ? " is-active" : ""
                      }`}
                      aria-pressed={type === opt.id}
                      onClick={() => setType(opt.id)}
                    >
                      {opt.label}
                    </button>
                  ))}
                </div>
              </div>

              <div className="request-field">
                <label htmlFor="request-name" className="request-label">
                  {activeOption.label} name
                </label>
                <input
                  ref={nameInputRef}
                  id="request-name"
                  type="text"
                  className="request-input"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder={activeOption.placeholder}
                  maxLength={120}
                  required
                />
              </div>

              <div className="request-field">
                <label htmlFor="request-note" className="request-label">
                  Details <span className="request-optional">(optional)</span>
                </label>
                <textarea
                  id="request-note"
                  className="request-textarea"
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                  placeholder="Pack size, specific brand, or anything else helpful"
                  maxLength={500}
                  rows={3}
                />
              </div>

              <div className="request-field">
                <label htmlFor="request-email" className="request-label">
                  Email <span className="request-optional">(optional, if you want an update)</span>
                </label>
                <input
                  id="request-email"
                  type="email"
                  className="request-input"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  maxLength={160}
                />
              </div>

              {error ? <p className="request-error">{error}</p> : null}

              <div className="request-actions">
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={onClose}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="btn-primary"
                  disabled={submitting}
                >
                  {submitting ? "Sending..." : "Send request"}
                </button>
              </div>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}

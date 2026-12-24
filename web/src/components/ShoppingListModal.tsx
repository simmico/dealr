import { useEffect, useState } from "react";
import type { ShoppingListItem } from "../types";
import {
  buildPlainTextList,
  downloadShoppingListPdf,
  formatZar,
  groupItemsByStore,
} from "../lib/shoppingListExport";
import { trackShoppingListExport } from "../lib/intentTracker";

interface ShoppingListModalProps {
  isOpen: boolean;
  items: ShoppingListItem[];
  onClose: () => void;
  onContinueBrowsing: () => void;
  onUpdateQty: (itemId: string, delta: number) => void;
  onToggleChecked: (itemId: string) => void;
  onRemoveItem: (itemId: string) => void;
  onClearAll: () => void;
}

export function ShoppingListModal({
  isOpen,
  items,
  onClose,
  onContinueBrowsing,
  onUpdateQty,
  onToggleChecked,
  onRemoveItem,
  onClearAll,
}: ShoppingListModalProps) {
  const [feedback, setFeedback] = useState<string | null>(null);
  const [confirmClear, setConfirmClear] = useState(false);

  useEffect(() => {
    if (!isOpen) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        if (confirmClear) setConfirmClear(false);
        else onClose();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("keydown", onKey);
    };
  }, [isOpen, confirmClear, onClose]);

  if (!isOpen) return null;

  const groups = groupItemsByStore(items);
  const grandTotal = groups.reduce((acc, g) => acc + g.subtotal_zar, 0);
  const totalCount = items.reduce((acc, i) => acc + i.quantity, 0);

  const showNotice = (msg: string) => {
    setFeedback(msg);
    window.setTimeout(() => setFeedback(null), 2600);
  };

  const handleCopy = async () => {
    const text = buildPlainTextList(items);
    try {
      await navigator.clipboard.writeText(text);
      void trackShoppingListExport("copy", items);
      showNotice("List copied. Ready to paste into WhatsApp or Notes.");
    } catch {
      showNotice("Could not access clipboard. Try downloading the PDF.");
    }
  };

  const handleShare = async () => {
    const text = buildPlainTextList(items);
    if (navigator.share) {
      try {
        await navigator.share({
          title: "Dealr shopping list",
          text,
        });
        void trackShoppingListExport("share", items);
        return;
      } catch {
        return;
      }
    }
    await handleCopy();
  };

  const handleDownloadPdf = () => {
    downloadShoppingListPdf(items);
    void trackShoppingListExport("download_pdf", items);
    showNotice("PDF checklist downloaded.");
  };

  return (
    <div
      className="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-labelledby="list-modal-title"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="modal-panel">
        <div className="modal-header">
          <div>
            <h2 id="list-modal-title" className="modal-title">
              Your shopping list
            </h2>
            <p className="modal-subtitle tabular">
              {totalCount} {totalCount === 1 ? "item" : "items"} across{" "}
              {groups.length} {groups.length === 1 ? "store" : "stores"}
            </p>
          </div>
          <button
            type="button"
            className="btn-secondary"
            onClick={onContinueBrowsing}
          >
            <span className="material-symbols-outlined">add</span>
            {items.length === 0 ? "Add items" : "Add more items"}
          </button>
        </div>

        <div className="modal-body" data-lenis-prevent="">
          <div className="notice-box">
            No account required. Your list is kept in this browser. Copy, share,
            or download your PDF before clearing your browser or switching
            devices.
          </div>

          {items.length === 0 ? (
            <p className="modal-subtitle">
              Your list is empty. Browse daily essentials to compare store
              prices and add items here.
            </p>
          ) : (
            groups.map((group) => (
              <section key={group.store_id} className="store-group">
                <div className="store-group__header">
                  <h3 className="store-group__name">{group.store_name}</h3>
                  <span className="store-group__subtotal tabular">
                    {formatZar(group.subtotal_zar)}
                  </span>
                </div>

                {group.items.map((item) => (
                  <div key={item.id} className="list-item">
                    <div className="list-item__left">
                      <button
                        type="button"
                        className="check-btn"
                        aria-label={
                          item.checked
                            ? `Uncheck ${item.product_title}`
                            : `Check off ${item.product_title}`
                        }
                        onClick={() => onToggleChecked(item.id)}
                      >
                        <span
                          className={`material-symbols-outlined${
                            item.checked ? " is-filled" : ""
                          }`}
                        >
                          {item.checked ? "check_box" : "check_box_outline_blank"}
                        </span>
                      </button>

                      <div>
                        <p
                          className={`list-item__title${
                            item.checked ? " is-checked" : ""
                          }`}
                        >
                          {item.product_title}
                        </p>
                        <p className="list-item__meta tabular">
                          {item.pack_size_display} · {formatZar(item.unit_price_zar)} each
                          {item.loyalty_program
                            ? ` · ${
                                item.loyalty_program.toLowerCase().includes("card")
                                  ? item.loyalty_program
                                  : `${item.loyalty_program} card`
                              }`
                            : ""}
                        </p>
                      </div>
                    </div>

                    <div className="list-item__right">
                      <span className="tabular" style={{ fontWeight: 600, fontSize: 14 }}>
                        {formatZar(item.unit_price_zar * item.quantity)}
                      </span>
                      <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                        <div className="stepper">
                          <button
                            type="button"
                            className="stepper__btn"
                            aria-label="Decrease quantity"
                            onClick={() => onUpdateQty(item.id, -1)}
                          >
                            <span className="material-symbols-outlined">remove</span>
                          </button>
                          <span className="stepper__val">{item.quantity}</span>
                          <button
                            type="button"
                            className="stepper__btn"
                            aria-label="Increase quantity"
                            onClick={() => onUpdateQty(item.id, 1)}
                          >
                            <span className="material-symbols-outlined">add</span>
                          </button>
                        </div>
                        <button
                          type="button"
                          className="icon-btn"
                          aria-label={`Remove ${item.product_title}`}
                          onClick={() => onRemoveItem(item.id)}
                        >
                          <span className="material-symbols-outlined">delete</span>
                        </button>
                      </div>
                    </div>
                  </div>
                ))}
              </section>
            ))
          )}
        </div>

        {items.length > 0 ? (
          <div className="modal-footer">
            <div
              style={{
                display: "flex",
                alignItems: "baseline",
                justifyContent: "space-between",
              }}
            >
              <span style={{ fontSize: 14, fontWeight: 500 }}>
                Estimated total
              </span>
              <span className="tabular" style={{ fontSize: 20, fontWeight: 600 }}>
                {formatZar(grandTotal)}
              </span>
            </div>

            {feedback ? (
              <p className="modal-subtitle" style={{ color: "var(--ink-primary)" }}>
                {feedback}
              </p>
            ) : null}

            {confirmClear ? (
              <div className="list-actions">
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={() => setConfirmClear(false)}
                >
                  Keep list
                </button>
                <button
                  type="button"
                  className="btn-primary"
                  onClick={() => {
                    onClearAll();
                    setConfirmClear(false);
                  }}
                >
                  Clear list
                </button>
              </div>
            ) : (
              <div className="modal-footer__actions-row">
                <button
                  type="button"
                  className="btn-text-muted"
                  onClick={() => setConfirmClear(true)}
                >
                  Clear list
                </button>
                <div className="modal-footer__primary-group">
                  <button
                    type="button"
                    className="btn-secondary"
                    onClick={handleCopy}
                  >
                    <span className="material-symbols-outlined">content_copy</span>
                    Copy
                  </button>
                  <button
                    type="button"
                    className="btn-secondary"
                    onClick={handleShare}
                  >
                    <span className="material-symbols-outlined">share</span>
                    Share
                  </button>
                  <button
                    type="button"
                    className="btn-primary"
                    onClick={handleDownloadPdf}
                  >
                    <span className="material-symbols-outlined">download</span>
                    Download PDF
                  </button>
                </div>
              </div>
            )}
          </div>
        ) : null}
      </div>
    </div>
  );
}

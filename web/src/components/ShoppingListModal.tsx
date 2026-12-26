import { useEffect, useState } from "react";
import type { ShoppingListItem } from "../types";
import {
  buildPlainTextList,
  buildWhatsAppShareUrl,
  formatZar,
  groupItemsByStore,
  isMobileFileShareSupported,
  preloadPdfLibrary,
  shareOrDownloadShoppingListPdf,
} from "../lib/shoppingListExport";
import { trackShoppingListExport } from "../lib/intentTracker";

interface ShoppingListModalProps {
  isOpen: boolean;
  items: ShoppingListItem[];
  onClose: () => void;
  onUpdateQty: (itemId: string, delta: number) => void;
  onRemoveItem: (itemId: string) => void;
  onClearAll: () => void;
}

export function ShoppingListModal({
  isOpen,
  items,
  onClose,
  onUpdateQty,
  onRemoveItem,
  onClearAll,
}: ShoppingListModalProps) {
  const [feedback, setFeedback] = useState<string | null>(null);
  const [confirmClear, setConfirmClear] = useState(false);
  const [copyPulsing, setCopyPulsing] = useState(false);
  const [pdfBusy, setPdfBusy] = useState(false);
  const useSharePdf = isMobileFileShareSupported();

  useEffect(() => {
    if (!isOpen) {
      setConfirmClear(false);
      return;
    }
    void preloadPdfLibrary();
  }, [isOpen]);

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
      setCopyPulsing(true);
      window.setTimeout(() => setCopyPulsing(false), 380);
      showNotice("List copied. Ready to paste into WhatsApp or Notes.");
    } catch {
      showNotice("Could not access clipboard. Try downloading the PDF.");
    }
  };

  const handleWhatsApp = () => {
    void trackShoppingListExport("share", items);
    window.open(buildWhatsAppShareUrl(items), "_blank", "noopener,noreferrer");
  };

  const handlePdfAction = async () => {
    if (pdfBusy) return;
    setPdfBusy(true);
    try {
      const outcome = await shareOrDownloadShoppingListPdf(items);
      if (outcome === "shared") {
        void trackShoppingListExport("share", items);
        showNotice("PDF checklist shared.");
      } else if (outcome === "downloaded") {
        void trackShoppingListExport("download_pdf", items);
        showNotice("PDF checklist downloaded.");
      }
    } finally {
      setPdfBusy(false);
    }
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
            className="btn-secondary modal-close-desktop"
            onClick={onClose}
          >
            <span className="material-symbols-outlined">close</span>
            Close
          </button>
        </div>

        <div className="modal-body">
          {items.length === 0 ? (
            <>
              <div className="notice-box">
                <strong>Your list is empty.</strong> Add items from Daily
                essentials or This time it&apos;s... to build a personalised
                shopping list grouped by store, ready to copy, share, or
                download as a PDF.
              </div>
              <p className="modal-subtitle">
                No account required. Your list stays saved in this browser, so
                copy, share, or download your PDF before clearing your browser
                or switching devices.
              </p>
            </>
          ) : (
            <>
              <div className="notice-box">
                No account required. Your list stays saved in this browser, so
                copy, share, or download your PDF before clearing your browser
                or switching devices.
              </div>
              {groups.map((group) => (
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
                      <div>
                        <p className="list-item__title">
                          {item.product_title}
                        </p>
                        <p className="list-item__meta tabular">
                          {item.pack_size_display} ·{" "}
                          {item.multibuy_qty
                            ? `Deal: ${item.multibuy_qty} for ${formatZar(
                                item.unit_price_zar
                              )}`
                            : `${formatZar(item.unit_price_zar)} each`}
                          {item.loyalty_program
                            ? ` · ${
                                item.loyalty_program
                                  .toLowerCase()
                                  .includes("card")
                                  ? item.loyalty_program
                                  : `${item.loyalty_program} card`
                              }`
                            : ""}
                        </p>
                      </div>
                    </div>

                    <div className="list-item__right">
                      <span
                        className="tabular"
                        style={{ fontWeight: 600, fontSize: 14 }}
                      >
                        {formatZar(item.unit_price_zar * item.quantity)}
                      </span>
                      <div
                        style={{ display: "flex", alignItems: "center", gap: 6 }}
                      >
                        <div className="stepper">
                          <button
                            type="button"
                            className="stepper__btn"
                            aria-label="Decrease quantity"
                            onClick={() => onUpdateQty(item.id, -1)}
                          >
                            <span className="material-symbols-outlined">
                              remove
                            </span>
                          </button>
                          <span className="stepper__val">{item.quantity}</span>
                          <button
                            type="button"
                            className="stepper__btn"
                            aria-label="Increase quantity"
                            onClick={() => onUpdateQty(item.id, 1)}
                          >
                            <span className="material-symbols-outlined">
                              add
                            </span>
                          </button>
                        </div>
                        <button
                          type="button"
                          className="icon-btn"
                          aria-label={`Remove ${item.product_title}`}
                          onClick={() => onRemoveItem(item.id)}
                        >
                          <span className="material-symbols-outlined">
                            delete
                          </span>
                        </button>
                      </div>
                    </div>
                  </div>
                ))}
              </section>
              ))}
            </>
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
              <span
                className="tabular"
                style={{ fontSize: 20, fontWeight: 600 }}
              >
                {formatZar(grandTotal)}
              </span>
            </div>

            {feedback ? (
              <p
                className="modal-subtitle"
                style={{ color: "var(--ink-primary)" }}
              >
                {feedback}
              </p>
            ) : null}

            {confirmClear ? (
              <div className="modal-confirm-clear">
                <p className="modal-confirm-clear__text">
                  Are you sure you want to clear the list?
                </p>
                <div className="modal-confirm-clear__actions">
                  <button
                    type="button"
                    className="btn-secondary"
                    onClick={() => setConfirmClear(false)}
                  >
                    Cancel
                  </button>
                  <button
                    type="button"
                    className="btn-primary"
                    onClick={() => {
                      onClearAll();
                      setConfirmClear(false);
                    }}
                  >
                    Yes, clear list
                  </button>
                </div>
              </div>
            ) : (
              <>
                <div className="modal-footer__export-row">
                  <button
                    type="button"
                    className={`btn-secondary${copyPulsing ? " is-pulsing" : ""}`}
                    onClick={handleCopy}
                  >
                    <span className="material-symbols-outlined">
                      {copyPulsing ? "check" : "content_copy"}
                    </span>
                    {copyPulsing ? "Copied" : "Copy"}
                  </button>
                  <button
                    type="button"
                    className="btn-secondary"
                    onClick={handleWhatsApp}
                  >
                    <span className="material-symbols-outlined">chat</span>
                    WhatsApp
                  </button>
                  <button
                    type="button"
                    className="btn-primary"
                    onClick={() => void handlePdfAction()}
                    disabled={pdfBusy}
                  >
                    <span className="material-symbols-outlined">
                      {useSharePdf ? "ios_share" : "download"}
                    </span>
                    {useSharePdf ? "Share PDF" : "Download PDF"}
                  </button>
                </div>

                <div className="modal-footer__utility-row">
                  <button
                    type="button"
                    className="btn-secondary"
                    onClick={() => setConfirmClear(true)}
                  >
                    <span className="material-symbols-outlined">delete</span>
                    Clear list
                  </button>
                  <button
                    type="button"
                    className="btn-secondary modal-close-mobile"
                    onClick={onClose}
                  >
                    <span className="material-symbols-outlined">close</span>
                    Close
                  </button>
                </div>
              </>
            )}
          </div>
        ) : (
          <div className="modal-footer modal-footer--empty-mobile">
            <button
              type="button"
              className="btn-secondary"
              style={{ width: "100%" }}
              onClick={onClose}
            >
              <span className="material-symbols-outlined">close</span>
              Close
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

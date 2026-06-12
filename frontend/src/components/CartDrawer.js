import React from "react";
import "./CartDrawer.css";

export default function CartDrawer({ open, onClose, cart }) {
  const items = cart?.items || [];
  const subtotal = cart?.subtotal_usd || 0;
  return (
    <>
      <div
        className={`cart-overlay ${open ? "open" : ""}`}
        onClick={onClose}
        aria-hidden={!open}
      />
      <aside className={`cart-drawer ${open ? "open" : ""}`}>
        <header className="cart-header">
          <h3>Your cart</h3>
          <button className="cart-close" onClick={onClose} aria-label="Close cart">
            ×
          </button>
        </header>

        <div className="cart-body">
          {items.length === 0 ? (
            <div className="cart-empty">
              Your cart is empty. Ask the assistant to add a part for you, or
              add one from any product card.
            </div>
          ) : (
            <ul className="cart-list">
              {items.map((it) => (
                <li key={it.part_number} className="cart-item">
                  <div className="cart-item-info">
                    <div className="cart-item-name">{it.name}</div>
                    <div className="cart-item-meta">
                      <span>{it.part_number}</span>
                      <span>× {it.quantity}</span>
                    </div>
                  </div>
                  <div className="cart-item-price">
                    ${it.line_total_usd.toFixed(2)}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>

        <footer className="cart-footer">
          <div className="cart-subtotal">
            <span>Subtotal</span>
            <span className="cart-subtotal-amount">
              ${subtotal.toFixed(2)}
            </span>
          </div>
          <button className="cart-checkout" disabled={items.length === 0}>
            Checkout (mock)
          </button>
        </footer>
      </aside>
    </>
  );
}

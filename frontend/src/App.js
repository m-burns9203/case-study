import React, { useEffect, useState } from "react";
import "./App.css";
import ChatWindow from "./components/ChatWindow";
import CartDrawer from "./components/CartDrawer";

function App() {
  const [sessionId, setSessionId] = useState(null);
  const [cartOpen, setCartOpen] = useState(false);
  const [cartCount, setCartCount] = useState(0);
  const [cart, setCart] = useState({ items: [], subtotal_usd: 0 });

  useEffect(() => {
    fetch("http://localhost:8000/api/session", { method: "POST" })
      .then((r) => r.json())
      .then((j) => setSessionId(j.session_id))
      .catch(() => setSessionId(null));
  }, []);

  const refreshCart = async () => {
    if (!sessionId) return;
    try {
      const r = await fetch(
        `http://localhost:8000/api/session/${sessionId}/cart`
      );
      const j = await r.json();
      setCart({ items: j.items || [], subtotal_usd: j.subtotal_usd || 0 });
      setCartCount(j.item_count || 0);
    } catch {
      /* no-op */
    }
  };

  return (
    <div className="App">
      <header className="ps-header">
        <div className="ps-header-inner">
          <div className="ps-wordmark">
            <span className="ps-wordmark-part">Part</span>
            <span className="ps-wordmark-select">Select</span>
            <span className="ps-wordmark-assistant"> Assistant</span>
          </div>
          <div className="ps-header-meta">
            <span className="ps-scope-pill">refrigerator</span>
            <span className="ps-scope-pill">dishwasher</span>
            <button
              className="ps-cart-button"
              onClick={() => setCartOpen(true)}
              aria-label="View cart"
            >
              Cart
              {cartCount > 0 && (
                <span className="ps-cart-badge">{cartCount}</span>
              )}
            </button>
          </div>
        </div>
      </header>

      <main className="ps-main">
        <ChatWindow sessionId={sessionId} onCartChange={refreshCart} />
      </main>

      <CartDrawer
        open={cartOpen}
        onClose={() => setCartOpen(false)}
        cart={cart}
      />
    </div>
  );
}

export default App;

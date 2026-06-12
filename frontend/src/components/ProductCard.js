import React from "react";
import "./ProductCard.css";

function formatPrice(p) {
  return typeof p === "number" ? `$${p.toFixed(2)}` : "—";
}

function CompatibilityBadge({ status, model }) {
  if (!status) return null;
  if (status === "compatible") {
    return (
      <span className="badge badge-success">
        ✓ Fits {model || "your model"}
      </span>
    );
  }
  if (status === "not_compatible") {
    return (
      <span className="badge badge-danger">
        ✗ Not compatible with {model || "that model"}
      </span>
    );
  }
  return (
    <span className="badge badge-muted">
      Compatibility unverified
    </span>
  );
}

function StockPill({ inStock }) {
  return (
    <span className={`stock-pill ${inStock ? "stock-in" : "stock-out"}`}>
      {inStock ? "In stock" : "Backordered"}
    </span>
  );
}

function ProductCard({ card, onAddToCart }) {
  const {
    part_number,
    name,
    brand,
    appliance_type,
    price_usd,
    in_stock,
    product_url,
    install_difficulty,
    compatibility,
    compatibility_model,
  } = card;

  return (
    <div className="product-card">
      <div className="card-image-placeholder" aria-hidden="true">
        {/* Use a styled placeholder rather than a remote image so the demo
            stays self-contained even if PartSelect's CDN blocks hotlinking. */}
        <div className="card-image-monogram">
          {appliance_type === "dishwasher" ? "DW" : "RF"}
        </div>
      </div>
      <div className="card-body">
        <div className="card-brand">{brand}</div>
        <div className="card-name">{name}</div>
        <div className="card-meta">
          <span className="card-ps">{part_number}</span>
          <StockPill inStock={in_stock} />
        </div>
        <CompatibilityBadge
          status={compatibility}
          model={compatibility_model}
        />
        {install_difficulty && (
          <div className="card-difficulty">
            Install: <strong>{install_difficulty}</strong>
          </div>
        )}
        <div className="card-footer">
          <div className="card-price">{formatPrice(price_usd)}</div>
          <div className="card-actions">
            <button
              className="card-add"
              onClick={() => onAddToCart && onAddToCart(part_number)}
              disabled={!in_stock}
            >
              Add to cart
            </button>
            {product_url && (
              <a
                href={product_url}
                target="_blank"
                rel="noreferrer noopener"
                className="card-view ps-link"
              >
                View on PartSelect ↗
              </a>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export default ProductCard;

import React from "react";
import "./StatusChip.css";

const LABELS = {
  search_parts: "Searching parts…",
  get_part_details: "Looking up part…",
  check_compatibility: "Checking compatibility…",
  diagnose_issue: "Building troubleshooting guide…",
  get_installation_info: "Pulling install steps…",
  get_order_status: "Looking up order…",
  manage_cart: "Updating cart…",
};

export default function StatusChip({ tool }) {
  return (
    <span className="status-chip">
      <span className="status-dot" />
      <span className="status-label">{LABELS[tool] || tool}</span>
    </span>
  );
}

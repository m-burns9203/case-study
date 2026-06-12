import React from "react";
import "./SuggestedPrompts.css";

const PROMPTS = [
  "How can I install part number PS11752778?",
  "Is this part compatible with my WDT780SAEM1 model?",
  "The ice maker on my Whirlpool fridge is not working. How can I fix it?",
];

export default function SuggestedPrompts({ onPick }) {
  return (
    <div className="suggested-prompts">
      {PROMPTS.map((p, i) => (
        <button
          key={i}
          className="prompt-chip"
          onClick={() => onPick(p)}
        >
          {p}
        </button>
      ))}
    </div>
  );
}

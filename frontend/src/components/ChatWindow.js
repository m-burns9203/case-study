import React, { useEffect, useRef, useState } from "react";
import { marked } from "marked";
import "./ChatWindow.css";
import { streamChat } from "../api/api";
import ProductCard from "./ProductCard";
import SuggestedPrompts from "./SuggestedPrompts";
import StatusChip from "./StatusChip";

function ChatWindow({ sessionId, onCartChange }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [streaming, setStreaming] = useState(false);
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streaming]);

  const renderMarkdown = (text) => ({
    __html: marked.parse(text || "", { breaks: true }),
  });

  const handleSend = async (raw) => {
    const text = (raw ?? input).trim();
    if (!text || streaming || !sessionId) return;

    setInput("");
    const userMsg = { role: "user", content: text };
    const assistantMsg = {
      role: "assistant",
      content: "",
      cards: [],
      statuses: [],
      done: false,
    };
    setMessages((prev) => [...prev, userMsg, assistantMsg]);
    setStreaming(true);

    try {
      for await (const evt of streamChat(text, sessionId)) {
        if (evt.type === "text_delta") {
          setMessages((prev) => {
            const next = [...prev];
            const last = { ...next[next.length - 1] };
            const prior = last.content || "";
            // Separate consecutive text blocks (preamble before tools + final
            // reply after tools) with a paragraph break so they don't run
            // together as one sentence.
            const sep =
              prior && !/[\s\n]$/.test(prior) ? "\n\n" : "";
            last.content = prior + sep + evt.text;
            next[next.length - 1] = last;
            return next;
          });
        } else if (evt.type === "card") {
          setMessages((prev) => {
            const next = [...prev];
            const last = { ...next[next.length - 1] };
            const seen = new Set(last.cards.map((c) => c.part_number));
            if (!seen.has(evt.card.part_number)) {
              last.cards = [...last.cards, evt.card];
            }
            next[next.length - 1] = last;
            return next;
          });
        } else if (evt.type === "status") {
          setMessages((prev) => {
            const next = [...prev];
            const last = { ...next[next.length - 1] };
            last.statuses = [...(last.statuses || []), evt.tool];
            next[next.length - 1] = last;
            return next;
          });
        } else if (evt.type === "guardrail") {
          setMessages((prev) => {
            const next = [...prev];
            const last = { ...next[next.length - 1] };
            last.guardrail = evt.verdict;
            next[next.length - 1] = last;
            return next;
          });
        } else if (evt.type === "done") {
          setMessages((prev) => {
            const next = [...prev];
            const last = { ...next[next.length - 1] };
            last.done = true;
            last.stopReason = evt.stop_reason;
            next[next.length - 1] = last;
            return next;
          });
        }
      }
    } catch (e) {
      setMessages((prev) => {
        const next = [...prev];
        const last = { ...next[next.length - 1] };
        last.content =
          (last.content || "") +
          `\n\n*Sorry, something went wrong: ${e.message}*`;
        last.done = true;
        next[next.length - 1] = last;
        return next;
      });
    } finally {
      setStreaming(false);
      onCartChange && onCartChange();
    }
  };

  const handleAddToCart = (partNumber) => {
    handleSend(`Add ${partNumber} to my cart.`);
  };

  const empty = messages.length === 0;

  return (
    <div className="chat-wrap">
      <div className="messages-container">
        {empty && (
          <div className="empty-state">
            <h2>Hi! I help with refrigerator and dishwasher parts.</h2>
            <p>
              Ask about installation, compatibility, troubleshooting, or your
              order. Try one of these to start:
            </p>
            <SuggestedPrompts onPick={(p) => handleSend(p)} />
          </div>
        )}

        {messages.map((m, i) => (
          <div key={i} className={`${m.role}-message-container`}>
            {m.role === "assistant" &&
              m.statuses &&
              m.statuses.length > 0 &&
              !m.done && (
                <div className="status-row">
                  {m.statuses.map((s, j) => (
                    <StatusChip key={j} tool={s} />
                  ))}
                </div>
              )}

            {(m.content || m.role === "user") && (
              <div className={`message ${m.role}-message`}>
                <div
                  className="markdown"
                  dangerouslySetInnerHTML={renderMarkdown(m.content)}
                />
              </div>
            )}

            {m.role === "assistant" && m.cards && m.cards.length > 0 && (
              <div className="cards-row">
                {m.cards.map((c) => (
                  <ProductCard
                    key={c.part_number}
                    card={c}
                    onAddToCart={handleAddToCart}
                  />
                ))}
              </div>
            )}
          </div>
        ))}

        <div ref={endRef} />
      </div>

      <div className="input-area">
        <input
          type="text"
          value={input}
          disabled={streaming || !sessionId}
          onChange={(e) => setInput(e.target.value)}
          placeholder={
            sessionId
              ? "Ask about a part, model, or symptom…"
              : "Connecting to backend…"
          }
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              handleSend();
            }
          }}
        />
        <button
          className="send-button"
          onClick={() => handleSend()}
          disabled={streaming || !sessionId || !input.trim()}
        >
          {streaming ? "…" : "Send"}
        </button>
      </div>
    </div>
  );
}

export default ChatWindow;

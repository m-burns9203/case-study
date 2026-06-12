// SSE consumer for /api/chat.
//
// Yields parsed events: { type, ... } as the backend emits them.
// Uses fetch + ReadableStream rather than EventSource because we POST.

const API_BASE = "http://localhost:8000";

export async function* streamChat(message, sessionId) {
  const resp = await fetch(`${API_BASE}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, session_id: sessionId }),
  });

  if (!resp.ok || !resp.body) {
    throw new Error(`Chat request failed: ${resp.status}`);
  }

  const reader = resp.body.getReader();
  const decoder = new TextDecoder();
  let buf = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buf += decoder.decode(value, { stream: true });
    // SSE frames are separated by a blank line.
    let idx;
    while ((idx = buf.indexOf("\n\n")) >= 0) {
      const frame = buf.slice(0, idx);
      buf = buf.slice(idx + 2);
      const dataLine = frame
        .split("\n")
        .find((l) => l.startsWith("data:"));
      if (!dataLine) continue;
      const payload = dataLine.slice(5).trim();
      try {
        yield JSON.parse(payload);
      } catch {
        // skip malformed frame
      }
    }
  }
}

export async function startSession() {
  const r = await fetch(`${API_BASE}/api/session`, { method: "POST" });
  return r.json();
}

export async function fetchCart(sessionId) {
  const r = await fetch(`${API_BASE}/api/session/${sessionId}/cart`);
  return r.json();
}

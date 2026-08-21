"use client";

import { useRef, useState } from "react";
import { sendChatMessage } from "@/lib/api";
import { Markdown } from "@/components/Markdown";
import type { ChatMessage, Persona } from "@/lib/types";

interface ChatPanelProps {
  persona: Persona;
  cityName: string;
}

// A small dictionary of example prompts the agent is known to answer well --
// grounded in what's actually in the ingested corpus, not generic filler.
const SUGGESTED_PROMPTS = [
  "What is SEAS5 and how does it work?",
  "What's the current El Nino status?",
  "Was ECMWF's April 2026 forecast correct?",
  "Why does El Nino affect drought risk in my region?",
];

export function ChatPanel({ persona, cityName }: ChatPanelProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement | null>(null);

  async function submitQuestion(question: string) {
    if (!question || loading) return;

    setMessages((prev) => [...prev, { role: "user", content: question }]);
    setInput("");
    setLoading(true);
    setError(null);

    try {
      const answer = await sendChatMessage(question, persona, cityName);
      setMessages((prev) => [...prev, { role: "assistant", content: answer }]);
    } catch {
      setError("Couldn't reach PulseAtlas's agent. Is the backend running?");
    } finally {
      setLoading(false);
    }
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    submitQuestion(input.trim());
  }

  function pickSuggestion(prompt: string) {
    setInput(prompt);
    inputRef.current?.focus();
  }

  return (
    <div className="flex h-full flex-col rounded-xl border border-border bg-slate p-6">
      <div className="mb-3 flex items-center justify-between">
        <h2 className="font-heading text-lg font-semibold">Ask PulseAtlas</h2>
        <span className="font-mono text-xs text-muted">
          as {persona} in {cityName}
        </span>
      </div>

      <div className="flex-1 space-y-3 overflow-y-auto pr-1" style={{ minHeight: 220, maxHeight: 420 }}>
        {messages.length === 0 ? (
          <div className="flex flex-col gap-3">
            <p className="text-sm text-muted">
              Ask about ECMWF forecasts, oscillation state, or past forecast accuracy &mdash; grounded in
              ingested documentation, not general knowledge.
            </p>
            <div className="flex flex-col gap-1.5">
              <span className="font-mono text-[10px] uppercase tracking-wider text-muted">Try asking</span>
              <div className="flex flex-wrap gap-1.5">
                {SUGGESTED_PROMPTS.map((prompt) => (
                  <button
                    key={prompt}
                    type="button"
                    onClick={() => pickSuggestion(prompt)}
                    className="rounded-full border border-border px-2.5 py-1 text-left text-xs text-parchment/70 transition-colors hover:border-cyan/40 hover:text-parchment"
                  >
                    {prompt}
                  </button>
                ))}
              </div>
            </div>
          </div>
        ) : null}
        {messages.map((m, i) => (
          <div
            key={i}
            className={`rounded-lg px-3 py-2 text-sm ${
              m.role === "user"
                ? "ml-8 bg-cyan/10 text-parchment"
                : "mr-4 border border-border bg-slate-raised text-parchment/90"
            }`}
          >
            <p className="mb-0.5 font-mono text-[10px] uppercase tracking-wider text-muted">
              {m.role === "user" ? "You" : "PulseAtlas"}
            </p>
            {m.role === "assistant" ? (
              <Markdown>{m.content}</Markdown>
            ) : (
              <p className="whitespace-pre-wrap">{m.content}</p>
            )}
          </div>
        ))}
        {loading ? <p className="font-mono text-xs text-muted">Thinking&hellip;</p> : null}
        {error ? <p className="text-sm text-ember">{error}</p> : null}
      </div>

      <form onSubmit={handleSubmit} className="mt-4 flex gap-2">
        <input
          ref={inputRef}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="e.g. Is the current heat risk driven by El Nino?"
          className="flex-1 rounded-md border border-border bg-navy px-3 py-2 text-sm text-parchment placeholder:text-muted focus:border-cyan focus:outline-none"
          disabled={loading}
        />
        <button
          type="submit"
          disabled={loading || !input.trim()}
          className="rounded-md border border-cyan/40 bg-cyan/15 px-4 py-2 text-sm font-medium text-cyan transition-colors hover:bg-cyan/25 disabled:cursor-not-allowed disabled:opacity-40"
        >
          Send
        </button>
      </form>
    </div>
  );
}

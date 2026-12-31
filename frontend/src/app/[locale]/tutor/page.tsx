"use client";

import React, { useRef, useState } from "react";
import Link from "next/link";
import { useLocale } from "next-intl";
import {
  BookOpen,
  Mic,
  MicOff,
  Send,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Volume2,
} from "lucide-react";
import { API_BASE, apiFetch, getAccessToken } from "@/lib/api";
import { listenOnce, speakText } from "@/lib/speech";
import { cn } from "@/lib/utils";

interface Citation {
  lesson_slug: string;
  title: string;
  mode: string;
  score: number;
}

interface ChatMsg {
  role: "user" | "assistant";
  text: string;
  citations?: Citation[];
  modelVersion?: string;
  blocked?: boolean;
}

export default function TutorPage() {
  const locale = useLocale();
  const [tab, setTab] = useState<"tutor" | "scam">("tutor");
  const [mode, setMode] = useState<"beginner" | "intermediate" | "pro">("beginner");
  const [trade, setTrade] = useState("shopkeeper");
  const [input, setInput] = useState("");
  const [listening, setListening] = useState(false);
  const [streaming, setStreaming] = useState(false);
  const [messages, setMessages] = useState<ChatMsg[]>([
    {
      role: "assistant",
      text: "Namaste! Speak or type any question about safe UPI, spotting scams, AI for your shop/trade, spreadsheets, prompts, or web coding. Every answer cites SkillBridge lessons.",
      modelVersion: "skillbridge-grounded-local-v1",
    },
  ]);
  const stopMicRef = useRef<(() => void) | null>(null);

  // P2 Scam checker state
  const [scamInput, setScamInput] = useState("");
  const [scamResult, setScamResult] = useState<{
    verdict: string;
    risk_score: number;
    reasons: string[];
    advice: string;
    helpline_india: string;
  } | null>(null);

  function toggleVoice() {
    if (listening) {
      stopMicRef.current?.();
      setListening(false);
      return;
    }
    setListening(true);
    stopMicRef.current = listenOnce(
      locale,
      (transcript) => {
        setInput(transcript);
        setListening(false);
      },
      () => {
        setListening(false);
        setInput("How do I stay safe from UPI PIN refund scams?");
      },
      () => setListening(false)
    );
  }

  async function sendQuestion(questionText?: string) {
    const q = (questionText ?? input).trim();
    if (!q || streaming) return;
    setInput("");
    setMessages((prev) => [...prev, { role: "user", text: q }, { role: "assistant", text: "" }]);
    setStreaming(true);

    try {
      const headers: Record<string, string> = { "Content-Type": "application/json" };
      const token = getAccessToken();
      if (token) headers.Authorization = `Bearer ${token}`;

      const res = await fetch(`${API_BASE}/api/v1/tutor/chat`, {
        method: "POST",
        headers,
        body: JSON.stringify({ message: q, language: locale, trade, mode }),
      });

      if (!res.body) throw new Error("Streaming unavailable");
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buf = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });
        const events = buf.split("\n\n");
        buf = events.pop() || "";

        for (const evt of events) {
          const lines = evt.split("\n");
          const eventName = lines.find((l) => l.startsWith("event:"))?.slice(6).trim();
          const rawData = lines.find((l) => l.startsWith("data:"))?.slice(5).trim();
          if (!rawData) continue;
          const parsed = JSON.parse(rawData);

          if (eventName === "meta") {
            setMessages((prev) => {
              const copy = [...prev];
              copy[copy.length - 1] = {
                ...copy[copy.length - 1],
                citations: parsed.citations || [],
                modelVersion: parsed.model_version,
                blocked: Boolean(parsed.blocked),
              };
              return copy;
            });
          } else if (eventName === "token") {
            setMessages((prev) => {
              const copy = [...prev];
              copy[copy.length - 1] = {
                ...copy[copy.length - 1],
                text: copy[copy.length - 1].text + (parsed.text || ""),
              };
              return copy;
            });
          }
        }
      }
    } catch {
      setMessages((prev) => {
        const copy = [...prev];
        copy[copy.length - 1] = {
          role: "assistant",
          text: "Network unavailable right now. Open your downloaded offline lessons in the Learn tab to keep practicing!",
        };
        return copy;
      });
    } finally {
      setStreaming(false);
    }
  }

  async function runScamCheck(e: React.FormEvent) {
    e.preventDefault();
    if (!scamInput.trim()) return;
    const res = await apiFetch<typeof scamResult>("/api/v1/tutor/scam-check", {
      method: "POST",
      body: JSON.stringify({ message: scamInput }),
    });
    setScamResult(res);
  }

  return (
    <div className="mx-auto max-w-4xl space-y-5 px-4 py-6 sm:py-8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-fg sm:text-3xl">AI Voice Tutor</h1>
          <p className="text-sm text-muted">Grounded in SkillBridge lessons • Ephemeral voice (not stored)</p>
        </div>

        <div role="tablist" className="grid grid-cols-2 gap-1 rounded-xl border border-border bg-surface-alt p-1">
          <button
            type="button"
            role="tab"
            aria-selected={tab === "tutor"}
            onClick={() => setTab("tutor")}
            className={cn(
              "inline-flex min-h-10 items-center gap-1.5 rounded-lg px-3 text-xs font-semibold sm:text-sm",
              tab === "tutor" ? "bg-surface text-primary shadow-sm" : "text-muted"
            )}
          >
            <Sparkles className="h-4 w-4" /> Tutor
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={tab === "scam"}
            onClick={() => setTab("scam")}
            className={cn(
              "inline-flex min-h-10 items-center gap-1.5 rounded-lg px-3 text-xs font-semibold sm:text-sm",
              tab === "scam" ? "bg-surface text-accent shadow-sm" : "text-muted"
            )}
          >
            <ShieldAlert className="h-4 w-4" /> Scam Checker
          </button>
        </div>
      </div>

      {tab === "tutor" ? (
        <div className="space-y-4">
          {/* Context controls */}
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={mode}
              onChange={(e) => setMode(e.target.value as typeof mode)}
              aria-label="Tutor mode"
              className="min-h-10 rounded-xl border border-border bg-surface px-3 text-sm font-medium"
            >
              <option value="beginner">Mode: Beginner</option>
              <option value="intermediate">Mode: Intermediate</option>
              <option value="pro">Mode: Pro</option>
            </select>
            <select
              value={trade}
              onChange={(e) => setTrade(e.target.value)}
              aria-label="Your trade"
              className="min-h-10 rounded-xl border border-border bg-surface px-3 text-sm font-medium"
            >
              <option value="shopkeeper">Trade: Shopkeeper</option>
              <option value="tailor">Trade: Tailor</option>
              <option value="farmer">Trade: Farmer</option>
              <option value="driver">Trade: Driver</option>
              <option value="student">Trade: Student</option>
            </select>
            <button
              type="button"
              onClick={() => sendQuestion("How do I stay safe from UPI PIN refund scams?")}
              className="min-h-10 rounded-full border border-border bg-surface-alt px-3 text-xs font-medium hover:border-primary"
            >
              Ask: Safe UPI PIN
            </button>
            <button
              type="button"
              onClick={() => sendQuestion("Write a polite WhatsApp payment reminder example")}
              className="min-h-10 rounded-full border border-border bg-surface-alt px-3 text-xs font-medium hover:border-primary"
            >
              Ask: Payment reminder
            </button>
          </div>

          {/* Messages */}
          <div
            role="log"
            aria-live="polite"
            className="min-h-[340px] max-h-[520px] space-y-4 overflow-y-auto rounded-3xl border border-border bg-surface p-4 sm:p-6"
          >
            {messages.map((m, idx) => (
              <div
                key={idx}
                className={cn(
                  "flex flex-col gap-2 rounded-2xl p-4 text-sm leading-relaxed",
                  m.role === "user"
                    ? "ml-auto max-w-[85%] bg-primary text-primary-fg"
                    : "mr-auto max-w-[92%] border border-border bg-bg text-fg"
                )}
              >
                <p className="whitespace-pre-wrap">{m.text || (streaming ? "Thinking..." : "")}</p>

                {m.role === "assistant" && m.text && (
                  <div className="flex flex-wrap items-center justify-between gap-2 border-t border-border/60 pt-2">
                    <button
                      type="button"
                      onClick={() => speakText(m.text, locale)}
                      className="inline-flex items-center gap-1 text-xs font-semibold text-accent hover:underline"
                    >
                      <Volume2 className="h-3.5 w-3.5" /> Speak
                    </button>
                    {m.modelVersion && (
                      <span className="font-mono text-[11px] text-muted">{m.modelVersion}</span>
                    )}
                  </div>
                )}

                {m.citations && m.citations.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 pt-1">
                    {m.citations.map((c) => (
                      <Link
                        key={c.lesson_slug}
                        href={`/${locale}/learn/${c.lesson_slug}`}
                        className="inline-flex items-center gap-1 rounded-full border border-primary/30 bg-primary/10 px-2.5 py-0.5 text-xs font-medium text-primary hover:underline"
                      >
                        <BookOpen className="h-3 w-3" /> {c.title}
                      </Link>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>

          {/* Input composer */}
          <form
            onSubmit={(e) => { e.preventDefault(); sendQuestion(); }}
            className="flex items-center gap-2 rounded-2xl border border-border bg-surface p-2 shadow-sm"
          >
            <button
              type="button"
              onClick={toggleVoice}
              aria-label={listening ? "Stop voice input" : "Speak question"}
              className={cn(
                "inline-flex min-h-12 min-w-12 items-center justify-center rounded-xl transition-colors",
                listening ? "bg-danger text-white" : "bg-accent/15 text-accent hover:bg-accent/25"
              )}
            >
              {listening ? <MicOff className="h-5 w-5" /> : <Mic className="h-5 w-5" />}
            </button>
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Speak or type your question..."
              className="min-h-12 flex-1 bg-transparent px-2 text-base text-fg outline-none"
            />
            <button
              type="submit"
              disabled={streaming || !input.trim()}
              aria-label="Send message"
              className="inline-flex min-h-12 items-center gap-1.5 rounded-xl bg-primary px-4 text-sm font-semibold text-primary-fg disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
              <span className="hidden sm:inline">Send</span>
            </button>
          </form>
        </div>
      ) : (
        <div className="space-y-5 rounded-3xl border border-border bg-surface p-6 shadow-sm">
          <div className="space-y-1">
            <h2 className="text-xl font-bold text-fg">Is this message a scam?</h2>
            <p className="text-sm text-muted">
              Paste any suspicious SMS or WhatsApp text. Never paste your real OTP, password, or Aadhaar number.
            </p>
          </div>
          <form onSubmit={runScamCheck} className="space-y-3">
            <textarea
              rows={4}
              value={scamInput}
              onChange={(e) => setScamInput(e.target.value)}
              placeholder="Example: URGENT! Your KYC will be blocked tonight. Enter UPI PIN to receive refund: http://bit.ly/..."
              className="w-full rounded-2xl border border-border bg-bg p-4 text-sm text-fg"
            />
            <div className="flex flex-wrap gap-2">
              <button
                type="submit"
                className="inline-flex min-h-12 items-center gap-2 rounded-xl bg-accent px-5 text-sm font-semibold text-accent-fg"
              >
                <ShieldAlert className="h-4 w-4" /> Check message safety
              </button>
              <button
                type="button"
                onClick={() => setScamInput("URGENT! Your electricity bill is unpaid. Install AnyDesk APK and enter UPI PIN to get cashback http://bit.ly/paynow")}
                className="min-h-12 rounded-xl border border-border px-4 text-xs font-semibold hover:bg-surface-alt"
              >
                Try sample scam SMS
              </button>
            </div>
          </form>

          {scamResult && (
            <div
              role="status"
              className={cn(
                "space-y-3 rounded-2xl border p-5",
                scamResult.verdict === "likely_scam"
                  ? "border-danger/40 bg-danger/10"
                  : scamResult.verdict === "caution"
                  ? "border-warning/40 bg-warning/10"
                  : "border-success/40 bg-success/10"
              )}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="inline-flex items-center gap-2 text-base font-bold uppercase">
                  {scamResult.verdict === "likely_scam" ? <ShieldAlert className="h-5 w-5 text-danger" /> : <ShieldCheck className="h-5 w-5 text-success" />}
                  {scamResult.verdict.replace("_", " ")}
                </span>
                <span className="font-mono text-sm font-bold">Risk score: {scamResult.risk_score}/100</span>
              </div>
              <ul className="list-disc space-y-1 pl-5 text-sm text-fg">
                {scamResult.reasons.map((r) => (
                  <li key={r}>{r}</li>
                ))}
              </ul>
              <p className="text-sm font-medium text-fg">{scamResult.advice}</p>
              <p className="text-xs text-muted">India Cyber Crime Helpline: {scamResult.helpline_india}</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

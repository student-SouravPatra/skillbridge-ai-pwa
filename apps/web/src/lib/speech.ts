"use client";

import { getLanguageConfig } from "@/i18n/config";

interface SpeechRecognitionAlternativeLike {
  transcript: string;
}
interface SpeechRecognitionResultLike {
  0: SpeechRecognitionAlternativeLike;
}
interface SpeechRecognitionEventLike {
  results: ArrayLike<SpeechRecognitionResultLike>;
}
interface SpeechRecognitionLike {
  lang: string;
  interimResults: boolean;
  maxAlternatives: number;
  onresult: ((ev: SpeechRecognitionEventLike) => void) | null;
  onerror: ((ev: { error: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}

export function isSpeechRecognitionSupported(): boolean {
  if (typeof window === "undefined") return false;
  const w = window as unknown as Record<string, unknown>;
  return Boolean(w.SpeechRecognition || w.webkitSpeechRecognition);
}

export function isSpeechSynthesisSupported(): boolean {
  return typeof window !== "undefined" && "speechSynthesis" in window;
}

export function speakText(text: string, locale: string): void {
  if (!isSpeechSynthesisSupported()) return;
  window.speechSynthesis.cancel();
  const clean = text.replace(/[*_`#💡📌]/g, "").slice(0, 600);
  const utter = new SpeechSynthesisUtterance(clean);
  utter.lang = getLanguageConfig(locale).speechLocale;
  utter.rate = 0.94;
  window.speechSynthesis.speak(utter);
}

export function stopSpeaking(): void {
  if (isSpeechSynthesisSupported()) {
    window.speechSynthesis.cancel();
  }
}

export function listenOnce(
  locale: string,
  onTranscript: (text: string) => void,
  onError?: (err: string) => void,
  onEnd?: () => void
): () => void {
  if (typeof window === "undefined") {
    onError?.("Voice input unavailable on server.");
    return () => undefined;
  }
  const w = window as unknown as Record<string, new () => SpeechRecognitionLike>;
  const Ctor = w.SpeechRecognition || w.webkitSpeechRecognition;
  if (!Ctor) {
    onError?.("Browser voice input not supported here — type your question or use the demo mic button.");
    return () => undefined;
  }

  const recog = new Ctor();
  recog.lang = getLanguageConfig(locale).speechLocale;
  recog.interimResults = false;
  recog.maxAlternatives = 1;
  recog.onresult = (ev) => {
    const text = ev.results?.[0]?.[0]?.transcript || "";
    if (text) onTranscript(text);
  };
  recog.onerror = (ev) => onError?.(ev.error || "mic_error");
  recog.onend = () => onEnd?.();
  recog.start();
  return () => {
    try {
      recog.stop();
    } catch {
      // ignore
    }
  };
}

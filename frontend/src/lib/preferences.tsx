"use client";

import React, { createContext, useContext, useEffect, useState, useCallback } from "react";

interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
}

interface PreferencesState {
  dark: boolean;
  highContrast: boolean;
  dyslexiaFont: boolean;
  lowDataMode: boolean;
  fontScale: number;
  simulatedOffline: boolean;
  isOnline: boolean;
  canInstall: boolean;
  setDark: (v: boolean) => void;
  setHighContrast: (v: boolean) => void;
  setDyslexiaFont: (v: boolean) => void;
  setLowDataMode: (v: boolean) => void;
  setFontScale: (v: number) => void;
  setSimulatedOffline: (v: boolean) => void;
  triggerInstall: () => Promise<boolean>;
}

const PrefsContext = createContext<PreferencesState | null>(null);

const STORAGE_KEY = "sb_prefs_v1";

export function PreferencesProvider({ children }: { children: React.ReactNode }) {
  const [dark, setDarkState] = useState(false);
  const [highContrast, setHighContrastState] = useState(false);
  const [dyslexiaFont, setDyslexiaFontState] = useState(false);
  const [lowDataMode, setLowDataModeState] = useState(false);
  const [fontScale, setFontScaleState] = useState(1);
  const [simulatedOffline, setSimulatedOffline] = useState(false);
  const [browserOnline, setBrowserOnline] = useState(true);
  const [installEvent, setInstallEvent] = useState<BeforeInstallPromptEvent | null>(null);

  useEffect(() => {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (typeof parsed.dark === "boolean") setDarkState(parsed.dark);
        if (typeof parsed.highContrast === "boolean") setHighContrastState(parsed.highContrast);
        if (typeof parsed.dyslexiaFont === "boolean") setDyslexiaFontState(parsed.dyslexiaFont);
        if (typeof parsed.lowDataMode === "boolean") setLowDataModeState(parsed.lowDataMode);
        if (typeof parsed.fontScale === "number") setFontScaleState(parsed.fontScale);
      }
    } catch {
      // Ignore storage failures in restricted browsers
    }

    setBrowserOnline(navigator.onLine);
    const onOnline = () => setBrowserOnline(true);
    const onOffline = () => setBrowserOnline(false);
    const onInstall = (e: Event) => {
      e.preventDefault();
      setInstallEvent(e as BeforeInstallPromptEvent);
    };

    window.addEventListener("online", onOnline);
    window.addEventListener("offline", onOffline);
    window.addEventListener("beforeinstallprompt", onInstall);

    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(() => null);
    }

    return () => {
      window.removeEventListener("online", onOnline);
      window.removeEventListener("offline", onOffline);
      window.removeEventListener("beforeinstallprompt", onInstall);
    };
  }, []);

  useEffect(() => {
    const html = document.documentElement;
    html.classList.toggle("dark", dark);
    html.classList.toggle("high-contrast", highContrast);
    html.classList.toggle("dyslexia-font", dyslexiaFont);
    html.classList.toggle("low-data", lowDataMode);
    html.style.setProperty("--sb-font-scale", String(fontScale));

    try {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({ dark, highContrast, dyslexiaFont, lowDataMode, fontScale })
      );
    } catch {
      // ignore
    }
  }, [dark, highContrast, dyslexiaFont, lowDataMode, fontScale]);

  const triggerInstall = useCallback(async () => {
    if (!installEvent) return false;
    await installEvent.prompt();
    const result = await installEvent.userChoice;
    setInstallEvent(null);
    return result.outcome === "accepted";
  }, [installEvent]);

  return (
    <PrefsContext.Provider
      value={{
        dark,
        highContrast,
        dyslexiaFont,
        lowDataMode,
        fontScale,
        simulatedOffline,
        isOnline: browserOnline && !simulatedOffline,
        canInstall: Boolean(installEvent),
        setDark: setDarkState,
        setHighContrast: setHighContrastState,
        setDyslexiaFont: setDyslexiaFontState,
        setLowDataMode: setLowDataModeState,
        setFontScale: setFontScaleState,
        setSimulatedOffline,
        triggerInstall,
      }}
    >
      {children}
    </PrefsContext.Provider>
  );
}

export function usePreferences(): PreferencesState {
  const ctx = useContext(PrefsContext);
  if (!ctx) {
    throw new Error("usePreferences must be used within PreferencesProvider");
  }
  return ctx;
}

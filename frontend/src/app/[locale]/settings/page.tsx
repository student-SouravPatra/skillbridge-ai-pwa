"use client";

import React, { useState } from "react";
import { Download, Eye, ShieldCheck, SignalLow, Trash2, Type } from "lucide-react";
import { apiFetch, clearAuthSession, getAccessToken } from "@/lib/api";
import { usePreferences } from "@/lib/preferences";

export default function SettingsPage() {
  const prefs = usePreferences();
  const [status, setStatus] = useState("");

  async function exportMyData() {
    if (!getAccessToken()) {
      setStatus("Sign in to export your full personal learning archive (DPDP Act).");
      return;
    }
    const data = await apiFetch("/api/v1/users/me/export");
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "skillbridge-my-data.json";
    a.click();
    URL.revokeObjectURL(url);
    setStatus("Personal data archive downloaded (JSON).");
  }

  async function deleteMyData() {
    if (!getAccessToken()) {
      setStatus("Sign in to request account erasure.");
      return;
    }
    if (!window.confirm("Permanently erase your SkillBridge AI account and data under DPDP Act?")) return;
    await apiFetch("/api/v1/users/me", { method: "DELETE" });
    clearAuthSession();
    setStatus("Your account and personal records have been permanently deleted.");
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6 px-4 py-6 sm:py-8">
      <div>
        <h1 className="text-2xl font-bold text-fg sm:text-3xl">Accessibility, Data & Privacy</h1>
        <p className="text-sm text-muted">Customize readability, bandwidth savings, and your DPDP Act (India) data rights.</p>
      </div>

      {status && <p role="status" className="rounded-xl bg-primary/10 px-4 py-3 text-sm font-medium text-primary">{status}</p>}

      {/* Accessibility */}
      <section className="space-y-4 rounded-3xl border border-border bg-surface p-6">
        <h2 className="flex items-center gap-2 text-lg font-bold">
          <Eye className="h-5 w-5 text-primary" /> Accessibility (WCAG 2.2 AA)
        </h2>

        <label className="flex min-h-12 items-center justify-between gap-4 rounded-xl bg-bg px-4">
          <span className="text-sm font-medium">High-contrast mode</span>
          <input type="checkbox" checked={prefs.highContrast} onChange={(e) => prefs.setHighContrast(e.target.checked)} className="h-5 w-5" />
        </label>

        <label className="flex min-h-12 items-center justify-between gap-4 rounded-xl bg-bg px-4">
          <span className="text-sm font-medium">Dyslexia-friendly spacing & font</span>
          <input type="checkbox" checked={prefs.dyslexiaFont} onChange={(e) => prefs.setDyslexiaFont(e.target.checked)} className="h-5 w-5" />
        </label>

        <label className="flex min-h-12 items-center justify-between gap-4 rounded-xl bg-bg px-4">
          <span className="text-sm font-medium">Dark theme</span>
          <input type="checkbox" checked={prefs.dark} onChange={(e) => prefs.setDark(e.target.checked)} className="h-5 w-5" />
        </label>

        <div className="space-y-2 rounded-xl bg-bg p-4">
          <div className="flex items-center justify-between text-sm font-medium">
            <span className="flex items-center gap-1.5"><Type className="h-4 w-4 text-primary" /> Text size</span>
            <span>{Math.round(prefs.fontScale * 100)}%</span>
          </div>
          <input
            type="range"
            min="0.9"
            max="1.35"
            step="0.05"
            value={prefs.fontScale}
            onChange={(e) => prefs.setFontScale(Number(e.target.value))}
            aria-label="Adjust font size"
            className="w-full"
          />
        </div>
      </section>

      {/* Low-data mode */}
      <section className="space-y-3 rounded-3xl border border-border bg-surface p-6">
        <h2 className="flex items-center gap-2 text-lg font-bold">
          <SignalLow className="h-5 w-5 text-accent" /> Network & Low-Data Mode
        </h2>
        <label className="flex min-h-12 items-center justify-between gap-4 rounded-xl bg-bg px-4">
          <div>
            <p className="text-sm font-medium">Low-data mode (text + audio only)</p>
            <p className="text-xs text-muted">Hides images/video to save prepaid mobile data on 2G/3G phones.</p>
          </div>
          <input type="checkbox" checked={prefs.lowDataMode} onChange={(e) => prefs.setLowDataMode(e.target.checked)} className="h-5 w-5" />
        </label>
      </section>

      {/* DPDP Privacy */}
      <section className="space-y-4 rounded-3xl border border-border bg-surface p-6">
        <h2 className="flex items-center gap-2 text-lg font-bold">
          <ShieldCheck className="h-5 w-5 text-success" /> Privacy & Your Data (DPDP Act 2023)
        </h2>
        <p className="text-sm text-muted">
          We never sell personal data. Voice recordings are processed ephemerally by default unless you explicitly opt in. Export or permanently erase your records anytime.
        </p>
        <div className="flex flex-wrap gap-3">
          <button
            type="button"
            onClick={exportMyData}
            className="inline-flex min-h-11 items-center gap-2 rounded-xl border border-border bg-bg px-4 text-sm font-semibold hover:bg-surface-alt"
          >
            <Download className="h-4 w-4 text-primary" /> Export my data (JSON)
          </button>
          <button
            type="button"
            onClick={deleteMyData}
            className="inline-flex min-h-11 items-center gap-2 rounded-xl border border-danger/40 bg-danger/10 px-4 text-sm font-semibold text-danger hover:bg-danger/20"
          >
            <Trash2 className="h-4 w-4" /> Delete my data
          </button>
        </div>
      </section>
    </div>
  );
}

"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useLocale, useTranslations } from "next-intl";
import {
  CheckCircle2,
  ChevronDown,
  Download,
  HardDriveDownload,
  Mic,
  Smartphone,
  Sparkles,
  Wifi,
  WifiOff,
  Wrench,
  Code2,
} from "lucide-react";
import { usePreferences } from "@/lib/preferences";
import { cn } from "@/lib/utils";

type ModeKey = "beginner" | "intermediate" | "pro";

export function ModePreviewTabs() {
  const t = useTranslations("modes");
  const locale = useLocale();
  const [active, setActive] = useState<ModeKey>("beginner");

  const meta: Record<
    ModeKey,
    { icon: React.ElementType; badgeColor: string; touchLabel: string; steps: string[] }
  > = {
    beginner: {
      icon: Smartphone,
      badgeColor: "bg-primary/10 text-primary border-primary/30",
      touchLabel: "56px buttons • Voice on every screen",
      steps: [
        "Hear a 15-second story in your language",
        "Check if a UPI collect request is safe or fake",
        "Practice one clear action — no clutter",
      ],
    },
    intermediate: {
      icon: Wrench,
      badgeColor: "bg-accent/10 text-accent border-accent/30",
      touchLabel: "Trade scenarios • Copy-ready templates",
      steps: [
        "Pick your trade: shop, tailoring, farming, or salon",
        "Ask AI to draft polite replies or track expenses",
        "Apply directly to real daily customer work",
      ],
    },
    pro: {
      icon: Code2,
      badgeColor: "bg-success/10 text-success border-success/30",
      touchLabel: "Portfolio tasks • Interview practice",
      steps: [
        "Build prompt workflows & sales spreadsheets",
        "Complete coding mini-projects with feedback",
        "Earn a verified Skill Passport credential",
      ],
    },
  };

  const ActiveIcon = meta[active].icon;

  return (
    <div className="rounded-2xl border border-border bg-surface p-5 shadow-sm sm:p-6">
      <div
        role="tablist"
        aria-label="Preview learning modes"
        className="grid grid-cols-3 gap-2 rounded-xl bg-surface-alt p-1.5"
      >
        {(["beginner", "intermediate", "pro"] as ModeKey[]).map((key) => {
          const Icon = meta[key].icon;
          const selected = active === key;
          return (
            <button
              key={key}
              type="button"
              role="tab"
              aria-selected={selected}
              onClick={() => setActive(key)}
              className={cn(
                "flex min-h-11 items-center justify-center gap-1.5 rounded-lg px-2 text-xs font-semibold transition-all sm:text-sm",
                selected
                  ? "bg-surface text-fg shadow-sm ring-1 ring-border"
                  : "text-muted hover:text-fg"
              )}
            >
              <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span>{t(`${key}.label`)}</span>
            </button>
          );
        })}
      </div>

      <div role="tabpanel" className="mt-5 space-y-4">
        <div className="flex items-start gap-3">
          <div
            className={cn(
              "inline-flex h-12 w-12 shrink-0 items-center justify-center rounded-xl border",
              meta[active].badgeColor
            )}
          >
            <ActiveIcon className="h-6 w-6" aria-hidden="true" />
          </div>
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-muted">
              {meta[active].touchLabel}
            </p>
            <h3 className="text-lg font-bold text-fg">{t(`${active}.title`)}</h3>
          </div>
        </div>

        <ul className="space-y-2.5 text-sm text-muted">
          {meta[active].steps.map((step) => (
            <li key={step} className="flex items-start gap-2.5">
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-success" aria-hidden="true" />
              <span className="text-fg">{step}</span>
            </li>
          ))}
        </ul>

        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-border bg-bg p-3.5">
          <div className="flex items-center gap-2 text-sm font-medium text-fg">
            <Mic className="h-4 w-4 text-accent" aria-hidden="true" />
            <span>{t(`${active}.sampleAction`)}</span>
          </div>
          <Link
            href={`/${locale}/learn?mode=${active}`}
            className="inline-flex min-h-10 items-center gap-1.5 rounded-lg bg-primary px-3.5 text-xs font-semibold text-primary-fg hover:opacity-90"
          >
            <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
            {t(`${active}.cta`)}
          </Link>
        </div>
      </div>
    </div>
  );
}

export function OfflineDemoCard() {
  const t = useTranslations("offlineDemo");
  const prefs = usePreferences();
  const [savedLocal, setSavedLocal] = useState(false);

  async function saveDemoPack() {
    try {
      const samplePayload = {
        slug: "safe-upi-scam-defense-demo",
        savedAt: new Date().toISOString(),
        lessons: 5,
        sizeBytes: 1248000,
      };
      localStorage.setItem("sb_demo_pack", JSON.stringify(samplePayload));
      if ("caches" in window) {
        const cache = await caches.open("skillbridge-packs-v1");
        await cache.put(
          "/demo-pack.json",
          new Response(JSON.stringify(samplePayload), {
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      setSavedLocal(true);
    } catch {
      setSavedLocal(true);
    }
  }

  return (
    <div className="rounded-2xl border border-border bg-surface p-6 shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <span
            className={cn(
              "inline-flex h-11 w-11 items-center justify-center rounded-xl",
              prefs.isOnline ? "bg-success/10 text-success" : "bg-warning/15 text-warning"
            )}
          >
            {prefs.isOnline ? <Wifi className="h-5 w-5" /> : <WifiOff className="h-5 w-5" />}
          </span>
          <div>
            <h3 className="text-base font-bold text-fg">{t("packLabel")}</h3>
            <p className="text-xs text-muted">{t("packSize")}</p>
          </div>
        </div>

        <button
          type="button"
          onClick={() => prefs.setSimulatedOffline(!prefs.simulatedOffline)}
          className={cn(
            "inline-flex min-h-11 items-center gap-2 rounded-xl border px-4 text-sm font-semibold transition-colors",
            prefs.simulatedOffline
              ? "border-success bg-success/10 text-success"
              : "border-warning bg-warning/10 text-warning"
          )}
        >
          {prefs.simulatedOffline ? <Wifi className="h-4 w-4" /> : <WifiOff className="h-4 w-4" />}
          {prefs.simulatedOffline ? t("goOnline") : t("simulateOffline")}
        </button>
      </div>

      <p
        role="status"
        aria-live="polite"
        className="mt-4 rounded-xl bg-surface-alt px-4 py-3 text-sm font-medium text-fg"
      >
        {prefs.isOnline ? t("statusOnline") : t("statusOffline")}
      </p>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
        <button
          type="button"
          onClick={saveDemoPack}
          className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-primary px-4 text-sm font-semibold text-primary-fg hover:opacity-90"
        >
          {savedLocal ? (
            <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
          ) : (
            <HardDriveDownload className="h-4 w-4" aria-hidden="true" />
          )}
          {savedLocal ? t("saved") : t("testSave")}
        </button>
        {savedLocal && (
          <span className="text-xs font-medium text-success">{t("statusReady")}</span>
        )}
      </div>
    </div>
  );
}

export function InstallAppButton({ label }: { label: string }) {
  const prefs = usePreferences();
  const [hint, setHint] = useState(false);

  async function handleClick() {
    if (prefs.canInstall) {
      await prefs.triggerInstall();
    } else {
      setHint(true);
    }
  }

  return (
    <div className="flex flex-col items-start gap-2">
      <button
        type="button"
        onClick={handleClick}
        className="inline-flex min-h-12 items-center gap-2 rounded-xl border border-border bg-surface px-4 text-sm font-semibold text-fg hover:bg-surface-alt"
      >
        <Download className="h-4 w-4 text-primary" aria-hidden="true" />
        {label}
      </button>
      {hint && (
        <p className="text-xs text-muted">
          Use your browser menu &rarr; &ldquo;Add to Home screen&rdquo; or &ldquo;Install app&rdquo; to install this PWA offline.
        </p>
      )}
    </div>
  );
}

export function FaqAccordion({ items }: { items: { q: string; a: string }[] }) {
  const [openIndex, setOpenIndex] = useState<number | null>(0);
  return (
    <div className="divide-y divide-border rounded-2xl border border-border bg-surface">
      {items.map((item, idx) => {
        const open = openIndex === idx;
        return (
          <div key={item.q}>
            <button
              type="button"
              aria-expanded={open}
              onClick={() => setOpenIndex(open ? null : idx)}
              className="flex min-h-14 w-full items-center justify-between gap-4 px-5 py-4 text-left text-base font-semibold text-fg hover:bg-surface-alt/60"
            >
              <span>{item.q}</span>
              <ChevronDown
                className={cn(
                  "h-5 w-5 shrink-0 text-muted transition-transform",
                  open && "rotate-180"
                )}
                aria-hidden="true"
              />
            </button>
            {open && (
              <div className="px-5 pb-5 text-sm leading-relaxed text-muted">
                {item.a}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}

"use client";

import React, { Suspense, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useLocale } from "next-intl";
import {
  ArrowRight,
  Award,
  CheckCircle2,
  Code2,
  Flame,
  HardDriveDownload,
  RefreshCw,
  Smartphone,
  Sparkles,
  Wrench,
} from "lucide-react";
import { apiFetch, getAccessToken } from "@/lib/api";
import { usePreferences } from "@/lib/preferences";
import { cn, formatBytes, getLocalizedText } from "@/lib/utils";

interface SkillItem {
  id: string;
  slug: string;
  mode: "beginner" | "intermediate" | "pro";
  title_i18n: Record<string, string>;
  description_i18n: Record<string, string>;
  estimated_hours: number;
  mastery?: { p_known: number; lessons_completed: number } | null;
}

interface PackItem {
  id: string;
  slug: string;
  skill_id: string;
  skill_slug: string;
  mode: string;
  title_i18n: Record<string, string>;
  size_bytes: number;
  lesson_count: number;
  audio_format: string;
}

interface LessonSummary {
  id: string;
  slug: string;
  skill_slug: string;
  mode: string;
  duration_minutes: number;
  title_en: string;
  title_hi: string;
  summary_en: string;
}

function LearnHubInner() {
  const locale = useLocale();
  const params = useSearchParams();
  const prefs = usePreferences();

  const initialMode = (params.get("mode") as "beginner" | "intermediate" | "pro") || "beginner";
  const [mode, setMode] = useState<"beginner" | "intermediate" | "pro">(initialMode);
  const [skills, setSkills] = useState<SkillItem[]>([]);
  const [packs, setPacks] = useState<PackItem[]>([]);
  const [lessons, setLessons] = useState<LessonSummary[]>([]);
  const [savedPacks, setSavedPacks] = useState<Set<string>>(new Set());
  const [downloadingSlug, setDownloadingSlug] = useState<string | null>(null);
  const [outboxCount, setOutboxCount] = useState(0);
  const [syncMsg, setSyncMsg] = useState("");
  const [suggestedMode, setSuggestedMode] = useState<string | null>(null);
  const [streakDays, setStreakDays] = useState(0);
  const [graceDays, setGraceDays] = useState(2);
  const [loading, setLoading] = useState(true);

  const loadOfflineState = useCallback(async () => {
    const { getOfflineDB, getOutboxCount } = await import("@/lib/db");
    const db = getOfflineDB();
    if (db) {
      const saved = await db.lessonPacks.toArray();
      setSavedPacks(new Set(saved.map((p) => p.slug)));
      setOutboxCount(await getOutboxCount());
    }
  }, []);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [skRes, pkRes, lsRes] = await Promise.all([
        apiFetch<{ items: SkillItem[] }>("/api/v1/lessons/skills"),
        apiFetch<{ items: PackItem[] }>("/api/v1/lessons/packs"),
        apiFetch<{ items: LessonSummary[] }>("/api/v1/lessons?page_size=100"),
      ]);
      setSkills(skRes.items);
      setPacks(pkRes.items);
      setLessons(lsRes.items);

      if (getAccessToken()) {
        const [msRes, stRes] = await Promise.all([
          apiFetch<{ current_mode: string; suggested_mode: string | null }>("/api/v1/mastery").catch(() => null),
          apiFetch<{ streak_days: number; grace_days_remaining: number }>("/api/v1/mastery/streak").catch(() => null),
        ]);
        if (msRes?.suggested_mode && msRes.suggested_mode !== mode) {
          setSuggestedMode(msRes.suggested_mode);
        }
        if (stRes) {
          setStreakDays(stRes.streak_days);
          setGraceDays(stRes.grace_days_remaining);
        }
      }
    } catch {
      // Offline fallback: read from IndexedDB (lazy-loaded)
      const { getOfflineDB } = await import("@/lib/db");
      const db = getOfflineDB();
      if (db) {
        const localPacks = await db.lessonPacks.toArray();
        const localLessons = await db.lessons.toArray();
        setPacks(localPacks.map((p, i) => ({ ...p, id: String(i) })));
        setLessons(
          localLessons.map((l) => ({
            id: l.id,
            slug: l.slug,
            skill_slug: l.pack_slug.replace(/^pack-|-core$/g, ""),
            mode: l.mode,
            duration_minutes: l.duration_minutes,
            title_en: String(l.content_i18n?.en?.title || l.slug),
            title_hi: String(l.content_i18n?.hi?.title || l.slug),
            summary_en: String(l.content_i18n?.en?.summary || ""),
          }))
        );
      }
    } finally {
      setLoading(false);
    }
  }, [mode]);

  useEffect(() => {
    loadOfflineState();
    loadData();
  }, [loadData, loadOfflineState]);

  async function handleDownloadPack(slug: string) {
    setDownloadingSlug(slug);
    try {
      const { savePackOffline } = await import("@/lib/db");
      await savePackOffline(slug);
      setSavedPacks((prev) => new Set(prev).add(slug));
      setSyncMsg("Pack saved offline with quizzes for zero-data study.");
    } catch {
      setSyncMsg("Could not download pack while offline.");
    } finally {
      setDownloadingSlug(null);
    }
  }

  async function handleSyncNow() {
    if (!getAccessToken()) {
      setSyncMsg("Sign in to sync offline quiz progress to your Skill Passport.");
      return;
    }
    try {
      const { flushSyncOutbox } = await import("@/lib/db");
      const res = await flushSyncOutbox();
      setOutboxCount(res.pending_after);
      setSyncMsg(`Synced ${res.applied_attempts} attempts & ${res.lessons_added} lessons.`);
      loadData();
    } catch (err) {
      setSyncMsg(err instanceof Error ? err.message : "Sync failed — will retry when online.");
    }
  }

  async function handleSwitchMode(nextMode: "beginner" | "intermediate" | "pro") {
    setMode(nextMode);
    setSuggestedMode(null);
    if (getAccessToken()) {
      await apiFetch("/api/v1/mastery/mode", {
        method: "POST",
        body: JSON.stringify({ mode: nextMode }),
      }).catch(() => null);
    }
  }

  const visibleSkills = skills.filter((s) => s.mode === mode);
  const modeLessons = lessons.filter((l) => l.mode === mode);
  const modePacks = packs.filter((p) => p.mode === mode);

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-6 sm:py-8">
      {/* Header row with calm streak + sync */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-fg sm:text-3xl">Learn Hub</h1>
          <p className="text-sm text-muted">
            {mode === "beginner"
              ? "Big buttons, voice-ready steps, one clear task at a time."
              : "Download compact packs for offline study. Switch modes anytime."}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex min-h-11 items-center gap-2 rounded-xl border border-border bg-surface px-3.5 text-sm font-semibold">
            <Flame className="h-4 w-4 text-accent" aria-hidden="true" />
            <span>{streakDays}d streak</span>
            <span className="text-xs font-normal text-muted">({graceDays} grace)</span>
          </div>
          <button
            type="button"
            onClick={handleSyncNow}
            disabled={!prefs.isOnline}
            className="inline-flex min-h-11 items-center gap-2 rounded-xl border border-border bg-surface px-3.5 text-sm font-semibold hover:bg-surface-alt disabled:opacity-50"
          >
            <RefreshCw className="h-4 w-4 text-primary" aria-hidden="true" />
            <span>Sync{outboxCount > 0 ? ` (${outboxCount})` : ""}</span>
          </button>
        </div>
      </div>

      {syncMsg && (
        <div role="status" className="rounded-xl border border-primary/30 bg-primary/10 px-4 py-2.5 text-sm font-medium text-primary">
          {syncMsg}
        </div>
      )}

      {/* Adaptive BKT mode suggestion banner */}
      {suggestedMode && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-accent/40 bg-accent/10 p-4">
          <div className="flex items-center gap-2.5 text-sm font-medium text-fg">
            <Sparkles className="h-5 w-5 shrink-0 text-accent" aria-hidden="true" />
            <span>
              Based on your mastery score, we suggest trying <strong>{suggestedMode}</strong> mode. (You always stay in control!)
            </span>
          </div>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => handleSwitchMode(suggestedMode as typeof mode)}
              className="min-h-10 rounded-lg bg-accent px-4 text-xs font-semibold text-accent-fg"
            >
              Switch to {suggestedMode}
            </button>
            <button
              type="button"
              onClick={() => setSuggestedMode(null)}
              className="min-h-10 rounded-lg border border-border bg-surface px-3 text-xs font-semibold"
            >
              Stay here
            </button>
          </div>
        </div>
      )}

      {/* 3-mode switcher */}
      <div role="tablist" aria-label="Learning mode" className="grid grid-cols-3 gap-2 rounded-2xl border border-border bg-surface-alt p-1.5">
        {([
          { key: "beginner", label: "Beginner", icon: Smartphone },
          { key: "intermediate", label: "Intermediate", icon: Wrench },
          { key: "pro", label: "Pro", icon: Code2 },
        ] as const).map((m) => {
          const Icon = m.icon;
          const active = mode === m.key;
          return (
            <button
              key={m.key}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => handleSwitchMode(m.key)}
              className={cn(
                "flex min-h-13 items-center justify-center gap-2 rounded-xl text-sm font-bold transition-all sm:text-base",
                active ? "bg-surface text-primary shadow-sm ring-1 ring-border" : "text-muted hover:text-fg"
              )}
            >
              <Icon className="h-4 w-4 sm:h-5 sm:w-5" aria-hidden="true" />
              <span>{m.label}</span>
            </button>
          );
        })}
      </div>

      {/* Offline Lesson Packs strip */}
      <section aria-labelledby="packs-heading" className="space-y-3">
        <h2 id="packs-heading" className="text-lg font-bold text-fg">
          Offline lesson packs (incl. Opus audio)
        </h2>
        <div className="grid gap-3 md:grid-cols-3">
          {modePacks.map((pack) => {
            const isSaved = savedPacks.has(pack.slug);
            return (
              <div
                key={pack.slug}
                className="flex flex-col justify-between gap-3 rounded-2xl border border-border bg-surface p-4"
              >
                <div>
                  <h3 className="font-bold text-fg">{getLocalizedText(pack.title_i18n, locale)}</h3>
                  <p className="text-xs text-muted">
                    {pack.lesson_count} lessons • {formatBytes(pack.size_bytes)} • {pack.audio_format.toUpperCase()}
                  </p>
                </div>
                <button
                  type="button"
                  disabled={downloadingSlug === pack.slug}
                  onClick={() => handleDownloadPack(pack.slug)}
                  className={cn(
                    "inline-flex min-h-11 items-center justify-center gap-2 rounded-xl px-3 text-sm font-semibold",
                    isSaved
                      ? "border border-success/40 bg-success/10 text-success"
                      : "bg-primary text-primary-fg hover:opacity-90"
                  )}
                >
                  {isSaved ? <CheckCircle2 className="h-4 w-4" /> : <HardDriveDownload className="h-4 w-4" />}
                  {downloadingSlug === pack.slug ? "Saving..." : isSaved ? "Saved offline" : `Download (${formatBytes(pack.size_bytes)})`}
                </button>
              </div>
            );
          })}
        </div>
      </section>

      {/* Skills + Lessons list */}
      {loading ? (
        <div className="grid gap-4 md:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-40 animate-pulse rounded-2xl border border-border bg-surface-alt" />
          ))}
        </div>
      ) : (
        <div className="space-y-6">
          {(visibleSkills.length > 0 ? visibleSkills : [{ id: "all", slug: "", mode, title_i18n: { en: "Offline Saved Lessons" }, description_i18n: { en: "Available without network" }, estimated_hours: 1 }]).map((sk) => {
            const skLessons = sk.slug ? modeLessons.filter((l) => l.skill_slug === sk.slug) : modeLessons;
            const masteryPct = Math.round(((sk.mastery?.p_known ?? 0.2) * 100));
            return (
              <section key={sk.id} className="rounded-2xl border border-border bg-surface p-5 sm:p-6">
                <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h2 className="text-xl font-bold text-fg">{getLocalizedText(sk.title_i18n, locale)}</h2>
                    <p className="text-sm text-muted">{getLocalizedText(sk.description_i18n, locale)}</p>
                  </div>
                  <div className="flex items-center gap-2 text-xs font-semibold text-primary">
                    <Award className="h-4 w-4" aria-hidden="true" />
                    <span>BKT Mastery: {masteryPct}%</span>
                  </div>
                </div>

                <div className="mb-4 h-2 w-full overflow-hidden rounded-full bg-surface-alt">
                  <div className="h-full rounded-full bg-primary transition-all" style={{ width: `${masteryPct}%` }} />
                </div>

                <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
                  {skLessons.map((lesson) => (
                    <Link
                      key={lesson.id}
                      href={`/${locale}/learn/${lesson.slug}`}
                      className={cn(
                        "flex items-center justify-between gap-3 rounded-xl border border-border bg-bg p-3.5 hover:border-primary hover:bg-surface-alt",
                        mode === "beginner" ? "min-h-16" : "min-h-13"
                      )}
                    >
                      <div className="min-w-0">
                        <p className="truncate font-semibold text-fg">
                          {locale === "hi" ? lesson.title_hi : lesson.title_en}
                        </p>
                        <p className="text-xs text-muted">{lesson.duration_minutes} min • Audio + Quiz</p>
                      </div>
                      <ArrowRight className="h-4 w-4 shrink-0 text-primary" aria-hidden="true" />
                    </Link>
                  ))}
                </div>
              </section>
            );
          })}
        </div>
      )}
    </div>
  );
}

export default function LearnHubPage() {
  return (
    <Suspense fallback={<div className="mx-auto max-w-6xl px-4 py-12 text-muted">Loading Learn Hub...</div>}>
      <LearnHubInner />
    </Suspense>
  );
}

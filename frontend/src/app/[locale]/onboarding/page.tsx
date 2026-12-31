"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useLocale } from "next-intl";
import {
  ArrowRight,
  Briefcase,
  CheckCircle2,
  Mic,
  Rocket,
  Volume2,
  Wrench,
  SkipForward,
} from "lucide-react";
import { LANGUAGES } from "@/i18n/config";
import { apiFetch, getAccessToken } from "@/lib/api";
import { speakText } from "@/lib/speech";
import { cn, getLocalizedText } from "@/lib/utils";

interface PlacementQuestion {
  id: string;
  mode: string;
  question_i18n: Record<string, string>;
  options_i18n: Record<string, string[]>;
}

export default function OnboardingPage() {
  const locale = useLocale();
  const router = useRouter();
  const [step, setStep] = useState(1);

  const [selectedLang, setSelectedLang] = useState(locale);
  const [displayName, setDisplayName] = useState("");
  const [goal, setGoal] = useState<"get_job" | "upgrade_work" | "start_business">("get_job");
  const [trade, setTrade] = useState("shopkeeper");
  const [city, setCity] = useState("Pune");
  const [stateName, setStateName] = useState("Maharashtra");
  const [voiceOptIn, setVoiceOptIn] = useState(false);

  const [questions, setQuestions] = useState<PlacementQuestion[]>([]);
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [recommendedMode, setRecommendedMode] = useState<"beginner" | "intermediate" | "pro">("beginner");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    apiFetch<{ items: PlacementQuestion[] }>("/api/v1/quiz/placement")
      .then((res) => setQuestions(res.items.slice(0, 6)))
      .catch(() => setQuestions([]));
  }, []);

  async function finishOnboarding(modeOverride?: "beginner" | "intermediate" | "pro") {
    setSaving(true);
    const chosenMode = modeOverride || recommendedMode;
    try {
      if (getAccessToken()) {
        if (Object.keys(answers).length > 0) {
          const pRes = await apiFetch<{ recommended_mode: "beginner" | "intermediate" | "pro" }>(
            "/api/v1/quiz/placement/submit",
            {
              method: "POST",
              body: JSON.stringify({
                answers: Object.entries(answers).map(([quiz_id, selected_index]) => ({
                  quiz_id,
                  selected_index,
                })),
              }),
            }
          );
          if (!modeOverride) setRecommendedMode(pRes.recommended_mode);
        }
        await apiFetch("/api/v1/users/me/onboarding", {
          method: "POST",
          body: JSON.stringify({
            preferred_language: selectedLang,
            display_name: displayName || "Learner",
            goal,
            trade,
            city,
            state: stateName,
            current_mode: chosenMode,
            privacy_consent: true,
            voice_storage_opt_in: voiceOptIn,
          }),
        });
      } else {
        localStorage.setItem(
          "sb_guest_onboarding",
          JSON.stringify({ selectedLang, goal, trade, city, stateName, mode: chosenMode })
        );
      }
      router.push(`/${selectedLang}/learn?mode=${chosenMode}`);
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="mx-auto max-w-2xl px-4 py-8 sm:py-12">
      {/* Progress indicator */}
      <div className="mb-6 flex items-center gap-2" aria-label={`Step ${step} of 4`}>
        {[1, 2, 3, 4].map((s) => (
          <div
            key={s}
            className={cn(
              "h-2 flex-1 rounded-full transition-colors",
              s <= step ? "bg-primary" : "bg-border"
            )}
          />
        ))}
      </div>

      <div className="rounded-3xl border border-border bg-surface p-6 shadow-sm sm:p-8">
        {step === 1 && (
          <div className="space-y-6">
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-xs font-bold uppercase tracking-wider text-accent">Step 1 of 4</p>
                <h1 className="text-2xl font-bold text-fg">Choose your language</h1>
                <p className="text-sm text-muted">You can switch anytime from the top bar.</p>
              </div>
              <button
                type="button"
                onClick={() => speakText("Choose your preferred language to start learning with SkillBridge AI.", selectedLang)}
                className="inline-flex min-h-11 items-center gap-1.5 rounded-xl border border-border px-3 text-xs font-semibold hover:bg-surface-alt"
              >
                <Volume2 className="h-4 w-4 text-primary" />
                Listen
              </button>
            </div>

            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
              {LANGUAGES.map((lang) => (
                <button
                  key={lang.code}
                  type="button"
                  onClick={() => setSelectedLang(lang.code)}
                  className={cn(
                    "flex min-h-18 flex-col items-center justify-center rounded-2xl border p-3 text-center transition-all",
                    selectedLang === lang.code
                      ? "border-primary bg-primary/10 text-primary ring-2 ring-primary/30"
                      : "border-border bg-bg text-fg hover:bg-surface-alt"
                  )}
                >
                  <span className="text-lg font-bold">{lang.nativeName}</span>
                  <span className="text-xs text-muted">{lang.englishName}</span>
                </button>
              ))}
            </div>

            <button
              type="button"
              onClick={() => setStep(2)}
              className="flex min-h-13 w-full items-center justify-center gap-2 rounded-xl bg-primary text-base font-semibold text-primary-fg"
            >
              Continue <ArrowRight className="h-4 w-4" />
            </button>
          </div>
        )}

        {step === 2 && (
          <div className="space-y-6">
            <div>
              <p className="text-xs font-bold uppercase tracking-wider text-accent">Step 2 of 4</p>
              <h1 className="text-2xl font-bold text-fg">Voice setup & privacy</h1>
              <p className="text-sm text-muted">
                SkillBridge AI is voice-first. Audio is processed ephemerally and deleted immediately by default.
              </p>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <label className="space-y-1.5">
                <span className="text-sm font-medium">Your first name (optional)</span>
                <input
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  placeholder="e.g. Asha"
                  className="min-h-12 w-full rounded-xl border border-border bg-bg px-4"
                />
              </label>
              <label className="space-y-1.5">
                <span className="text-sm font-medium">City / Town</span>
                <input
                  value={city}
                  onChange={(e) => setCity(e.target.value)}
                  className="min-h-12 w-full rounded-xl border border-border bg-bg px-4"
                />
              </label>
            </div>

            <label className="flex items-start gap-3 rounded-2xl border border-border bg-bg p-4">
              <input
                type="checkbox"
                checked={voiceOptIn}
                onChange={(e) => setVoiceOptIn(e.target.checked)}
                className="mt-1 h-4 w-4"
              />
              <div className="space-y-0.5 text-sm">
                <p className="font-semibold text-fg">Optional: Save voice history to review later</p>
                <p className="text-xs text-muted">Leave unchecked for maximum privacy (ephemeral mode).</p>
              </div>
            </label>

            <button
              type="button"
              onClick={() => speakText("Voice playback is working clearly. Tap Continue to pick your goal.", selectedLang)}
              className="flex min-h-12 w-full items-center justify-center gap-2 rounded-xl border border-border bg-surface-alt text-sm font-semibold"
            >
              <Mic className="h-4 w-4 text-accent" />
              Test voice guidance
            </button>

            <div className="flex gap-3">
              <button type="button" onClick={() => setStep(1)} className="min-h-12 rounded-xl border border-border px-5 font-medium">
                Back
              </button>
              <button type="button" onClick={() => setStep(3)} className="flex min-h-12 flex-1 items-center justify-center gap-2 rounded-xl bg-primary font-semibold text-primary-fg">
                Continue <ArrowRight className="h-4 w-4" />
              </button>
            </div>
          </div>
        )}

        {step === 3 && (
          <div className="space-y-6">
            <div>
              <p className="text-xs font-bold uppercase tracking-wider text-accent">Step 3 of 4</p>
              <h1 className="text-2xl font-bold text-fg">What is your main goal?</h1>
              <p className="text-sm text-muted">We tailor lesson examples to your trade and local job board.</p>
            </div>

            <div className="grid gap-3">
              {[
                { id: "get_job", label: "Get a job or local gig", icon: Briefcase },
                { id: "upgrade_work", label: "Upgrade my current work or shop", icon: Wrench },
                { id: "start_business", label: "Start a small business", icon: Rocket },
              ].map((g) => {
                const Icon = g.icon;
                return (
                  <button
                    key={g.id}
                    type="button"
                    onClick={() => setGoal(g.id as typeof goal)}
                    className={cn(
                      "flex min-h-14 items-center gap-3 rounded-2xl border px-4 text-left font-semibold",
                      goal === g.id ? "border-primary bg-primary/10 text-primary" : "border-border bg-bg text-fg"
                    )}
                  >
                    <Icon className="h-5 w-5 shrink-0" />
                    <span>{g.label}</span>
                  </button>
                );
              })}
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <label className="space-y-1.5">
                <span className="text-sm font-medium">Your trade / background</span>
                <select
                  value={trade}
                  onChange={(e) => setTrade(e.target.value)}
                  className="min-h-12 w-full rounded-xl border border-border bg-bg px-4"
                >
                  <option value="shopkeeper">Shopkeeper / Retail</option>
                  <option value="tailor">Tailor / Craft</option>
                  <option value="farmer">Farmer / Agri</option>
                  <option value="driver">Driver / Delivery</option>
                  <option value="student">Student / First Job</option>
                  <option value="general">Other / Exploring</option>
                </select>
              </label>
              <label className="space-y-1.5">
                <span className="text-sm font-medium">State</span>
                <input
                  value={stateName}
                  onChange={(e) => setStateName(e.target.value)}
                  className="min-h-12 w-full rounded-xl border border-border bg-bg px-4"
                />
              </label>
            </div>

            <div className="flex gap-3">
              <button type="button" onClick={() => setStep(2)} className="min-h-12 rounded-xl border border-border px-5 font-medium">
                Back
              </button>
              <button type="button" onClick={() => setStep(4)} className="flex min-h-12 flex-1 items-center justify-center gap-2 rounded-xl bg-primary font-semibold text-primary-fg">
                Next: Quick check <ArrowRight className="h-4 w-4" />
              </button>
            </div>
          </div>
        )}

        {step === 4 && (
          <div className="space-y-5">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <p className="text-xs font-bold uppercase tracking-wider text-accent">Step 4 of 4 (Optional)</p>
                <h1 className="text-2xl font-bold text-fg">Quick adaptive placement check</h1>
                <p className="text-sm text-muted">Answer what you know — or skip and pick Beginner/Intermediate/Pro anytime.</p>
              </div>
              <button
                type="button"
                onClick={() => finishOnboarding("beginner")}
                className="inline-flex min-h-10 items-center gap-1.5 rounded-lg border border-border px-3 text-xs font-semibold text-muted hover:text-fg"
              >
                <SkipForward className="h-3.5 w-3.5" /> Skip test
              </button>
            </div>

            <div className="space-y-4">
              {questions.map((q, idx) => {
                const opts = q.options_i18n[selectedLang] || q.options_i18n.en || [];
                return (
                  <fieldset key={q.id} className="space-y-2 rounded-2xl border border-border bg-bg p-4">
                    <legend className="text-sm font-semibold text-fg">
                      {idx + 1}. {getLocalizedText(q.question_i18n, selectedLang)}
                    </legend>
                    <div className="grid gap-2 pt-1">
                      {opts.map((opt, oi) => (
                        <button
                          key={opt}
                          type="button"
                          onClick={() => setAnswers((prev) => ({ ...prev, [q.id]: oi }))}
                          className={cn(
                            "flex min-h-11 items-center gap-2 rounded-xl border px-3 py-2 text-left text-sm",
                            answers[q.id] === oi
                              ? "border-primary bg-primary/10 font-semibold text-primary"
                              : "border-border bg-surface text-fg hover:bg-surface-alt"
                          )}
                        >
                          {answers[q.id] === oi && <CheckCircle2 className="h-4 w-4 shrink-0" />}
                          <span>{opt}</span>
                        </button>
                      ))}
                    </div>
                  </fieldset>
                );
              })}
            </div>

            <div className="flex flex-wrap gap-3">
              <button type="button" onClick={() => setStep(3)} className="min-h-12 rounded-xl border border-border px-5 font-medium">
                Back
              </button>
              <button
                type="button"
                disabled={saving}
                onClick={() => finishOnboarding()}
                className="flex min-h-12 flex-1 items-center justify-center gap-2 rounded-xl bg-primary px-5 font-semibold text-primary-fg"
              >
                {saving ? "Saving..." : "Start my learning path"} <ArrowRight className="h-4 w-4" />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

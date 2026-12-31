"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useLocale } from "next-intl";
import {
  ArrowLeft,
  CheckCircle2,
  Square,
  Volume2,
  WifiOff,
  Award,
  Sparkles,
} from "lucide-react";
import { apiFetch, getAccessToken } from "@/lib/api";
import { getOfflineDB, queueCompletedLesson, queueOfflineAttempt } from "@/lib/db";
import { speakText, stopSpeaking } from "@/lib/speech";
import { cn } from "@/lib/utils";

interface QuizItem {
  id: string;
  skill_id?: string;
  question_i18n: Record<string, string>;
  options_i18n: Record<string, string[]>;
  correct_index?: number;
  explanation_i18n: Record<string, string>;
}

interface LessonDetail {
  id: string;
  slug: string;
  skill_id: string;
  mode: string;
  duration_minutes: number;
  content_i18n: Record<string, {
    title?: string;
    summary?: string;
    steps?: string[];
    trade_examples?: Record<string, string>;
    practical_task?: string;
  }>;
  quizzes?: QuizItem[];
}

export default function LessonPlayerPage() {
  const locale = useLocale();
  const params = useParams<{ slug: string }>();
  const slug = params.slug;

  const [lesson, setLesson] = useState<LessonDetail | null>(null);
  const [fromOffline, setFromOffline] = useState(false);
  const [tradeKey, setTradeKey] = useState("shopkeeper");
  const [taskDone, setTaskDone] = useState(false);
  const [selectedOpt, setSelectedOpt] = useState<number | null>(null);
  const [quizFeedback, setQuizFeedback] = useState<string>("");
  const [completedMsg, setCompletedMsg] = useState<string>("");

  useEffect(() => {
    async function load() {
      try {
        const res = await apiFetch<LessonDetail>(`/api/v1/lessons/${slug}`);
        setLesson(res);
        setFromOffline(false);
      } catch {
        const db = getOfflineDB();
        if (db) {
          const local = await db.lessons.where("slug").equals(slug).first();
          if (local) {
            const qz = await db.quizzes.where("lesson_id").equals(local.id).toArray();
            setLesson({
              ...local,
              content_i18n: local.content_i18n as LessonDetail["content_i18n"],
              quizzes: qz,
            });
            setFromOffline(true);
          }
        }
      }
    }
    load();
    return () => stopSpeaking();
  }, [slug]);

  if (!lesson) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-12 text-center text-muted">
        Loading lesson (checks network and offline IndexedDB cache)...
      </div>
    );
  }

  const content = lesson.content_i18n[locale] || lesson.content_i18n.en || {};
  const title = content.title || lesson.slug;
  const steps = content.steps || [];
  const examples = content.trade_examples || {};
  const quiz = lesson.quizzes?.[0];

  async function handleCheckQuiz() {
    if (!lesson || !quiz || selectedOpt === null) return;
    const clientId = `att-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;

    if (fromOffline || !getAccessToken()) {
      await queueOfflineAttempt({
        client_id: clientId,
        quiz_id: quiz.id,
        lesson_id: lesson.id,
        skill_id: lesson.skill_id,
        selected_index: selectedOpt,
        mode_at_attempt: lesson.mode,
        completed_task: taskDone,
      });
      const localOk = typeof quiz.correct_index === "number" ? selectedOpt === quiz.correct_index : null;
      setQuizFeedback(
        localOk === true
          ? "Correct! Saved offline — will sync to your Skill Passport when online."
          : "Saved offline! It will sync and update your mastery when back online."
      );
      return;
    }

    try {
      const res = await apiFetch<{
        is_correct: boolean;
        p_known: number;
        credential_issued?: string | null;
      }>("/api/v1/quiz/attempt", {
        method: "POST",
        body: JSON.stringify({
          quiz_id: quiz.id,
          lesson_id: lesson.id,
          skill_id: lesson.skill_id,
          client_id: clientId,
          selected_index: selectedOpt,
          mode_at_attempt: lesson.mode,
          completed_task: taskDone,
        }),
      });
      setQuizFeedback(
        `${res.is_correct ? "Great job! Correct answer." : "Good try — review the step above and try again later."} Mastery updated to ${Math.round(res.p_known * 100)}%.${
          res.credential_issued ? ` Verified Credential issued: ${res.credential_issued}!` : ""
        }`
      );
    } catch {
      await queueOfflineAttempt({
        client_id: clientId,
        quiz_id: quiz.id,
        lesson_id: lesson.id,
        skill_id: lesson.skill_id,
        selected_index: selectedOpt,
        mode_at_attempt: lesson.mode,
        completed_task: taskDone,
      });
      setQuizFeedback("Queued offline — will sync automatically when signal returns.");
    }
  }

  async function handleCompleteLesson() {
    if (!lesson) return;
    if (fromOffline || !getAccessToken()) {
      await queueCompletedLesson(lesson.id);
      setCompletedMsg("Lesson marked complete locally — queued for sync!");
      return;
    }
    try {
      const res = await apiFetch<{ p_known: number; credential_issued?: string | null }>(
        `/api/v1/lessons/${lesson.id}/complete`,
        { method: "POST" }
      );
      setCompletedMsg(
        `Lesson completed! BKT mastery is now ${Math.round(res.p_known * 100)}%.${
          res.credential_issued ? ` New Skill Passport credential: ${res.credential_issued}` : ""
        }`
      );
    } catch {
      await queueCompletedLesson(lesson.id);
      setCompletedMsg("Queued locally for sync when online.");
    }
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6 px-4 py-6 sm:py-8">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Link
          href={`/${locale}/learn?mode=${lesson.mode}`}
          className="inline-flex min-h-11 items-center gap-2 text-sm font-semibold text-primary hover:underline"
        >
          <ArrowLeft className="h-4 w-4" /> Back to Learn Hub
        </Link>
        {fromOffline && (
          <span className="inline-flex items-center gap-1.5 rounded-full bg-warning/15 px-3 py-1 text-xs font-semibold text-warning">
            <WifiOff className="h-3.5 w-3.5" /> Playing offline from IndexedDB
          </span>
        )}
      </div>

      <article className="space-y-6 rounded-3xl border border-border bg-surface p-6 shadow-sm sm:p-8">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-primary/10 px-3 py-1 text-xs font-bold uppercase text-primary">
              {lesson.mode} • {lesson.duration_minutes} min
            </span>
            <h1 className="text-2xl font-extrabold text-fg sm:text-3xl">{title}</h1>
            <p className="text-muted">{content.summary}</p>
          </div>
          <button
            type="button"
            onClick={() => speakText(`${title}. ${content.summary || ""}. ${steps.join(". ")}`, locale)}
            className="inline-flex min-h-12 items-center gap-2 rounded-xl bg-accent px-4 text-sm font-semibold text-accent-fg shadow-sm"
          >
            <Volume2 className="h-5 w-5" /> Listen aloud
          </button>
        </div>

        {/* Step-by-step instructions */}
        <section className="space-y-3">
          <h2 className="text-lg font-bold text-fg">Step-by-step</h2>
          <ol className="space-y-2.5">
            {steps.map((s, idx) => (
              <li
                key={idx}
                className="flex items-start gap-3 rounded-2xl border border-border bg-bg p-4 text-sm sm:text-base"
              >
                <span className="inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-primary text-xs font-bold text-primary-fg">
                  {idx + 1}
                </span>
                <span>{s}</span>
              </li>
            ))}
          </ol>
        </section>

        {/* Trade examples */}
        {Object.keys(examples).length > 0 && (
          <section className="space-y-3">
            <h2 className="text-lg font-bold text-fg">Real-life example for your trade</h2>
            <div className="flex flex-wrap gap-2">
              {Object.keys(examples).map((k) => (
                <button
                  key={k}
                  type="button"
                  onClick={() => setTradeKey(k)}
                  className={cn(
                    "min-h-10 rounded-full border px-3.5 text-xs font-semibold capitalize",
                    tradeKey === k ? "border-primary bg-primary text-primary-fg" : "border-border bg-bg text-fg"
                  )}
                >
                  {k}
                </button>
              ))}
            </div>
            <p className="rounded-2xl bg-surface-alt p-4 text-sm leading-relaxed text-fg">
              {examples[tradeKey] || Object.values(examples)[0]}
            </p>
          </section>
        )}

        {/* Practical task */}
        {content.practical_task && (
          <section className="rounded-2xl border border-accent/30 bg-accent/5 p-4">
            <button
              type="button"
              onClick={() => setTaskDone(!taskDone)}
              className="flex w-full items-start gap-3 text-left"
            >
              {taskDone ? (
                <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-success" />
              ) : (
                <Square className="mt-0.5 h-5 w-5 shrink-0 text-accent" />
              )}
              <div>
                <p className="text-sm font-bold text-fg">Practical Task (tap when done)</p>
                <p className="text-sm text-muted">{content.practical_task}</p>
              </div>
            </button>
          </section>
        )}

        {/* Short Quiz */}
        {quiz && (
          <section className="space-y-3 border-t border-border pt-6">
            <h2 className="flex items-center gap-2 text-lg font-bold text-fg">
              <Sparkles className="h-5 w-5 text-primary" /> Quick check quiz
            </h2>
            <p className="text-sm font-medium text-fg">
              {quiz.question_i18n[locale] || quiz.question_i18n.en}
            </p>
            <div className="grid gap-2">
              {(quiz.options_i18n[locale] || quiz.options_i18n.en || []).map((opt, idx) => (
                <button
                  key={idx}
                  type="button"
                  onClick={() => setSelectedOpt(idx)}
                  className={cn(
                    "min-h-12 rounded-xl border px-4 py-2.5 text-left text-sm",
                    selectedOpt === idx
                      ? "border-primary bg-primary/10 font-semibold text-primary"
                      : "border-border bg-bg text-fg hover:bg-surface-alt"
                  )}
                >
                  {opt}
                </button>
              ))}
            </div>
            <button
              type="button"
              disabled={selectedOpt === null}
              onClick={handleCheckQuiz}
              className="min-h-12 rounded-xl bg-primary px-5 text-sm font-semibold text-primary-fg disabled:opacity-50"
            >
              Check answer
            </button>
            {quizFeedback && (
              <p role="status" className="rounded-xl bg-success/10 p-3 text-sm font-medium text-success">
                {quizFeedback}
              </p>
            )}
          </section>
        )}

        {/* Complete Lesson */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border pt-5">
          <button
            type="button"
            onClick={handleCompleteLesson}
            className="inline-flex min-h-13 items-center gap-2 rounded-xl bg-success px-6 text-sm font-bold text-white hover:opacity-90"
          >
            <Award className="h-5 w-5" /> Mark lesson complete
          </button>
          <Link href={`/${locale}/tutor`} className="text-sm font-semibold text-primary hover:underline">
            Ask AI tutor about this lesson &rarr;
          </Link>
        </div>
        {completedMsg && (
          <p role="status" className="rounded-xl border border-success/30 bg-success/10 p-3 text-sm font-medium text-success">
            {completedMsg}
          </p>
        )}
      </article>
    </div>
  );
}

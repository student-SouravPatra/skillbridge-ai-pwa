"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useLocale } from "next-intl";
import { CheckCircle2, FileEdit, Shield, Sparkles } from "lucide-react";
import { apiFetch, getAccessToken } from "@/lib/api";

export default function AdminCmsPage() {
  const locale = useLocale();
  const [lessons, setLessons] = useState<{ id: string; slug: string; title_en: string; status: string; ai_drafted: boolean }[]>([]);
  const [reports, setReports] = useState<{ id: string; target_type: string; reason: string; status: string }[]>([]);
  const [topic, setTopic] = useState("");
  const [draftPreview, setDraftPreview] = useState<string>("");
  const [needsAuth, setNeedsAuth] = useState(false);

  useEffect(() => {
    if (!getAccessToken()) {
      setNeedsAuth(true);
      return;
    }
    Promise.all([
      apiFetch<{ items: typeof lessons }>("/api/v1/admin/lessons"),
      apiFetch<{ items: typeof reports }>("/api/v1/admin/reports"),
    ])
      .then(([lRes, rRes]) => {
        setLessons(lRes.items.slice(0, 12));
        setReports(rRes.items);
      })
      .catch(() => setNeedsAuth(true));
  }, []);

  async function generateDraft(e: React.FormEvent) {
    e.preventDefault();
    const res = await apiFetch<{ draft: { title_en: string; summary_en: string; steps_en: string[] } }>(
      "/api/v1/admin/lessons/ai-draft",
      {
        method: "POST",
        body: JSON.stringify({ topic, mode: "beginner", language: "en" }),
      }
    );
    setDraftPreview(`${res.draft.title_en}: ${res.draft.summary_en}\n• ${res.draft.steps_en.join("\n• ")}`);
  }

  async function approveLesson(id: string) {
    await apiFetch(`/api/v1/admin/lessons/${id}/approve`, { method: "POST" });
    setLessons((prev) => prev.map((l) => (l.id === id ? { ...l, status: "published" } : l)));
  }

  if (needsAuth) {
    return (
      <div className="mx-auto max-w-lg space-y-4 px-4 py-16 text-center">
        <Shield className="mx-auto h-12 w-12 text-primary" />
        <h1 className="text-2xl font-bold">Admin CMS & Moderation</h1>
        <p className="text-muted">Sign in as Admin or Mentor to author lessons (AI draft + mandatory human review) and resolve safety reports.</p>
        <Link href={`/${locale}/auth`} className="inline-flex min-h-12 items-center rounded-xl bg-primary px-6 font-semibold text-primary-fg">
          Sign in as Admin
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-6 sm:py-8">
      <div>
        <h1 className="text-2xl font-bold text-fg sm:text-3xl">Admin CMS & Moderation</h1>
        <p className="text-sm text-muted">Every AI-assisted lesson draft enters <strong>in_review</strong> for mandatory human approval before publication.</p>
      </div>

      <section className="space-y-3 rounded-3xl border border-border bg-surface p-6">
        <h2 className="flex items-center gap-2 text-lg font-bold">
          <Sparkles className="h-5 w-5 text-accent" /> AI-Assisted Lesson Drafter
        </h2>
        <form onSubmit={generateDraft} className="flex flex-wrap gap-2">
          <input
            required
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            placeholder="Lesson topic (e.g. Safe WhatsApp Backups)"
            className="min-h-11 flex-1 rounded-xl border border-border bg-bg px-3 text-sm"
          />
          <button type="submit" className="min-h-11 rounded-xl bg-accent px-5 text-sm font-semibold text-accent-fg">
            Generate draft (for review)
          </button>
        </form>
        {draftPreview && (
          <pre className="whitespace-pre-wrap rounded-2xl border border-border bg-bg p-4 text-xs text-fg">
            {draftPreview}
          </pre>
        )}
      </section>

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="space-y-3 rounded-3xl border border-border bg-surface p-6">
          <h2 className="flex items-center gap-2 text-base font-bold">
            <FileEdit className="h-4 w-4 text-primary" /> Lessons Queue
          </h2>
          <div className="space-y-2">
            {lessons.map((l) => (
              <div key={l.id} className="flex items-center justify-between gap-2 rounded-xl bg-bg px-3 py-2 text-sm">
                <span className="truncate font-medium">{l.title_en}</span>
                {l.status !== "published" ? (
                  <button type="button" onClick={() => approveLesson(l.id)} className="rounded-lg bg-success px-2.5 py-1 text-xs font-semibold text-white">
                    Approve
                  </button>
                ) : (
                  <span className="inline-flex items-center gap-1 text-xs font-semibold text-success">
                    <CheckCircle2 className="h-3.5 w-3.5" /> Published
                  </span>
                )}
              </div>
            ))}
          </div>
        </section>

        <section className="space-y-3 rounded-3xl border border-border bg-surface p-6">
          <h2 className="text-base font-bold">Moderation Reports ({reports.length})</h2>
          {reports.length === 0 ? (
            <p className="text-sm text-muted">No open reports right now.</p>
          ) : (
            reports.map((r) => (
              <div key={r.id} className="rounded-xl border border-border bg-bg p-3 text-sm">
                <p className="font-semibold capitalize">{r.target_type} • {r.status}</p>
                <p className="text-xs text-muted">{r.reason}</p>
              </div>
            ))
          )}
        </section>
      </div>
    </div>
  );
}

"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Briefcase, CheckCircle2, MapPin, Search, ShieldCheck, Sparkles } from "lucide-react";
import { apiFetch, getAccessToken } from "@/lib/api";

interface JobItem {
  id: string;
  title: string;
  description: string;
  job_type: string;
  city: string;
  state: string;
  remote_allowed: boolean;
  pay_min_inr: number;
  pay_max_inr: number;
  pay_period: string;
  mode_level: string;
  employer_name: string;
  employer_verified: boolean;
  match_score: number;
  match_explanation: string;
  required_skills: { id: string; slug: string; title: string }[];
}

export default function JobsPage() {
  const [jobs, setJobs] = useState<JobItem[]>([]);
  const [city, setCity] = useState("");
  const [modeFilter, setModeFilter] = useState("");
  const [remoteOnly, setRemoteOnly] = useState(false);
  const [query, setQuery] = useState("");
  const [appliedIds, setAppliedIds] = useState<Set<string>>(new Set());
  const [notice, setNotice] = useState("");
  const [loading, setLoading] = useState(true);

  const loadJobs = useCallback(async () => {
    setLoading(true);
    const qs = new URLSearchParams();
    if (city) qs.set("city", city);
    if (modeFilter) qs.set("mode", modeFilter);
    if (remoteOnly) qs.set("remote_only", "true");
    if (query) qs.set("q", query);
    try {
      const res = await apiFetch<{ items: JobItem[] }>(`/api/v1/jobs?${qs.toString()}`);
      setJobs(res.items);
    } finally {
      setLoading(false);
    }
  }, [city, modeFilter, remoteOnly, query]);

  useEffect(() => {
    loadJobs();
  }, [loadJobs]);

  async function handleApply(jobId: string, title: string) {
    if (!getAccessToken()) {
      setNotice("Please sign in first to apply with your Skill Passport.");
      return;
    }
    try {
      await apiFetch(`/api/v1/jobs/${jobId}/apply`, {
        method: "POST",
        body: JSON.stringify({ cover_note: "Applying via SkillBridge AI with verified skills." }),
      });
      setAppliedIds((prev) => new Set(prev).add(jobId));
      setNotice(`Applied to "${title}"! Track status in your profile or appeal any decision.`);
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Could not apply.");
    }
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-6 sm:py-8">
      <div>
        <h1 className="text-2xl font-bold text-fg sm:text-3xl">Local Opportunity Board</h1>
        <p className="text-sm text-muted">
          Gigs, apprenticeships, part-time & freelance roles ranked by explainable skill match (no gender/region bias features).
        </p>
      </div>

      {/* Filters */}
      <div className="grid gap-3 rounded-2xl border border-border bg-surface p-4 sm:grid-cols-2 lg:grid-cols-5">
        <label className="relative flex items-center lg:col-span-2">
          <Search className="pointer-events-none absolute left-3 h-4 w-4 text-muted" />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search roles (e.g. UPI, WhatsApp, Sheet)..."
            className="min-h-11 w-full rounded-xl border border-border bg-bg pl-9 pr-3 text-sm"
          />
        </label>
        <input
          value={city}
          onChange={(e) => setCity(e.target.value)}
          placeholder="City (e.g. Pune, Chennai)"
          className="min-h-11 rounded-xl border border-border bg-bg px-3 text-sm"
        />
        <select
          value={modeFilter}
          onChange={(e) => setModeFilter(e.target.value)}
          aria-label="Filter by mode level"
          className="min-h-11 rounded-xl border border-border bg-bg px-3 text-sm"
        >
          <option value="">All levels</option>
          <option value="beginner">Beginner</option>
          <option value="intermediate">Intermediate</option>
          <option value="pro">Pro</option>
        </select>
        <label className="flex min-h-11 items-center gap-2 rounded-xl border border-border bg-bg px-3 text-sm font-medium">
          <input type="checkbox" checked={remoteOnly} onChange={(e) => setRemoteOnly(e.target.checked)} className="h-4 w-4" />
          Remote allowed
        </label>
      </div>

      {notice && (
        <p role="status" className="rounded-xl border border-primary/30 bg-primary/10 px-4 py-2.5 text-sm font-medium text-primary">
          {notice}
        </p>
      )}

      {loading ? (
        <div className="grid gap-4 md:grid-cols-2">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-48 animate-pulse rounded-2xl bg-surface-alt" />
          ))}
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {jobs.map((job) => {
            const pct = Math.round(job.match_score * 100);
            const applied = appliedIds.has(job.id);
            return (
              <article key={job.id} className="flex flex-col justify-between gap-4 rounded-2xl border border-border bg-surface p-5 shadow-sm">
                <div className="space-y-3">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <h2 className="text-lg font-bold text-fg">{job.title}</h2>
                      <p className="flex items-center gap-1.5 text-xs font-medium text-muted">
                        <Briefcase className="h-3.5 w-3.5" /> {job.employer_name}
                        {job.employer_verified && <ShieldCheck className="h-3.5 w-3.5 text-success" aria-label="Verified employer" />}
                      </p>
                    </div>
                    <span className="rounded-full bg-primary/10 px-3 py-1 text-xs font-bold text-primary">
                      {pct}% match
                    </span>
                  </div>

                  <p className="text-sm text-muted">{job.description}</p>

                  <div className="flex flex-wrap gap-2 text-xs text-fg">
                    <span className="inline-flex items-center gap-1 rounded-lg bg-surface-alt px-2.5 py-1">
                      <MapPin className="h-3.5 w-3.5 text-accent" /> {job.city}, {job.state}
                      {job.remote_allowed ? " • Remote OK" : ""}
                    </span>
                    <span className="rounded-lg bg-surface-alt px-2.5 py-1 font-semibold">
                      ₹{job.pay_min_inr.toLocaleString("en-IN")}–₹{job.pay_max_inr.toLocaleString("en-IN")}/{job.pay_period}
                    </span>
                    <span className="rounded-lg bg-surface-alt px-2.5 py-1 capitalize">
                      {job.job_type.replace("_", " ")} • {job.mode_level}
                    </span>
                  </div>

                  <p className="flex items-start gap-1.5 rounded-xl border border-border bg-bg p-3 text-xs text-fg">
                    <Sparkles className="mt-0.5 h-3.5 w-3.5 shrink-0 text-accent" />
                    <span>{job.match_explanation}</span>
                  </p>
                </div>

                <div className="flex items-center justify-between gap-2 border-t border-border pt-3">
                  <div className="flex flex-wrap gap-1">
                    {job.required_skills.map((s) => (
                      <span key={s.id} className="rounded-full border border-border px-2 py-0.5 text-[11px] text-muted">
                        {s.title}
                      </span>
                    ))}
                  </div>
                  <button
                    type="button"
                    disabled={applied}
                    onClick={() => handleApply(job.id, job.title)}
                    className="inline-flex min-h-11 shrink-0 items-center gap-1.5 rounded-xl bg-primary px-4 text-sm font-semibold text-primary-fg disabled:bg-success"
                  >
                    {applied ? <CheckCircle2 className="h-4 w-4" /> : null}
                    {applied ? "Applied" : "Apply"}
                  </button>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}

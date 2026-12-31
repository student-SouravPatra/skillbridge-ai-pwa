"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useLocale } from "next-intl";
import { Building2, PlusCircle, ShieldCheck, Users } from "lucide-react";
import { apiFetch, getAccessToken } from "@/lib/api";

interface Candidate {
  user_id: string;
  display_name: string;
  city: string;
  state: string;
  preferred_language: string;
  verified_skills: { skill_slug: string; title: string; level: string; verification_code: string }[];
}

export default function EmployerDashboardPage() {
  const locale = useLocale();
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [myJobs, setMyJobs] = useState<{ id: string; title: string; city: string; applicants_count: number }[]>([]);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [city, setCity] = useState("Pune");
  const [stateName, setStateName] = useState("Maharashtra");
  const [payMin, setPayMin] = useState(8000);
  const [payMax, setPayMax] = useState(14000);
  const [notice, setNotice] = useState("");
  const [needsAuth, setNeedsAuth] = useState(false);

  useEffect(() => {
    if (!getAccessToken()) {
      setNeedsAuth(true);
      return;
    }
    Promise.all([
      apiFetch<{ items: Candidate[] }>("/api/v1/employer/candidates"),
      apiFetch<{ items: typeof myJobs }>("/api/v1/employer/jobs"),
    ])
      .then(([cRes, jRes]) => {
        setCandidates(cRes.items);
        setMyJobs(jRes.items);
      })
      .catch(() => setNeedsAuth(true));
  }, []);

  async function postJob(e: React.FormEvent) {
    e.preventDefault();
    try {
      await apiFetch("/api/v1/employer/jobs", {
        method: "POST",
        body: JSON.stringify({
          title,
          description,
          city,
          state: stateName,
          pay_min_inr: Number(payMin),
          pay_max_inr: Number(payMax),
          job_type: "gig",
          mode_level: "beginner",
        }),
      });
      setTitle("");
      setDescription("");
      setNotice("Job posted to the local opportunity board!");
      const jRes = await apiFetch<{ items: typeof myJobs }>("/api/v1/employer/jobs");
      setMyJobs(jRes.items);
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Could not post job.");
    }
  }

  if (needsAuth) {
    return (
      <div className="mx-auto max-w-lg space-y-4 px-4 py-16 text-center">
        <Building2 className="mx-auto h-12 w-12 text-primary" />
        <h1 className="text-2xl font-bold">Employer Dashboard</h1>
        <p className="text-muted">Sign in with an Employer or Admin account to post local opportunities and search verified Skill Passport holders.</p>
        <Link href={`/${locale}/auth`} className="inline-flex min-h-12 items-center rounded-xl bg-primary px-6 font-semibold text-primary-fg">
          Sign in as Employer
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-6 sm:py-8">
      <div>
        <h1 className="text-2xl font-bold text-fg sm:text-3xl">Employer Dashboard</h1>
        <p className="text-sm text-muted">Post local roles and discover candidates by cryptographically verified skills.</p>
      </div>

      {notice && <p role="status" className="rounded-xl bg-success/10 px-4 py-2.5 text-sm font-medium text-success">{notice}</p>}

      <div className="grid gap-6 lg:grid-cols-12">
        <form onSubmit={postJob} className="space-y-3 rounded-3xl border border-border bg-surface p-6 lg:col-span-5">
          <h2 className="flex items-center gap-2 text-lg font-bold">
            <PlusCircle className="h-5 w-5 text-primary" /> Post a Local Opportunity
          </h2>
          <input required value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Role title (e.g. Store UPI Helper)" className="min-h-11 w-full rounded-xl border border-border bg-bg px-3 text-sm" />
          <textarea required rows={3} value={description} onChange={(e) => setDescription(e.target.value)} placeholder="Clear daily tasks and timings..." className="w-full rounded-xl border border-border bg-bg p-3 text-sm" />
          <div className="grid grid-cols-2 gap-2">
            <input required value={city} onChange={(e) => setCity(e.target.value)} placeholder="City" className="min-h-11 rounded-xl border border-border bg-bg px-3 text-sm" />
            <input required value={stateName} onChange={(e) => setStateName(e.target.value)} placeholder="State" className="min-h-11 rounded-xl border border-border bg-bg px-3 text-sm" />
          </div>
          <div className="grid grid-cols-2 gap-2">
            <input type="number" value={payMin} onChange={(e) => setPayMin(Number(e.target.value))} className="min-h-11 rounded-xl border border-border bg-bg px-3 text-sm" />
            <input type="number" value={payMax} onChange={(e) => setPayMax(Number(e.target.value))} className="min-h-11 rounded-xl border border-border bg-bg px-3 text-sm" />
          </div>
          <button type="submit" className="min-h-12 w-full rounded-xl bg-primary font-semibold text-primary-fg">Publish role</button>
        </form>

        <div className="space-y-5 lg:col-span-7">
          <section className="space-y-3 rounded-3xl border border-border bg-surface p-6">
            <h2 className="flex items-center gap-2 text-lg font-bold">
              <Users className="h-5 w-5 text-accent" /> Verified Candidates ({candidates.length})
            </h2>
            <div className="space-y-3">
              {candidates.map((c) => (
                <div key={c.user_id} className="rounded-2xl border border-border bg-bg p-4">
                  <div className="flex items-center justify-between gap-2">
                    <h3 className="font-bold text-fg">{c.display_name}</h3>
                    <span className="text-xs text-muted">{c.city}, {c.state}</span>
                  </div>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {c.verified_skills.map((sk) => (
                      <Link
                        key={sk.verification_code}
                        href={`/${locale}/verify/${sk.verification_code}`}
                        className="inline-flex items-center gap-1 rounded-full bg-success/10 px-2.5 py-1 text-xs font-semibold text-success"
                      >
                        <ShieldCheck className="h-3.5 w-3.5" /> {sk.title} ({sk.verification_code})
                      </Link>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </section>

          <section className="space-y-2 rounded-3xl border border-border bg-surface p-6">
            <h2 className="text-base font-bold">My Posted Roles ({myJobs.length})</h2>
            {myJobs.map((j) => (
              <div key={j.id} className="flex items-center justify-between rounded-xl bg-bg px-4 py-2.5 text-sm">
                <span className="font-medium">{j.title} ({j.city})</span>
                <span className="text-xs font-semibold text-primary">{j.applicants_count} applicants</span>
              </div>
            ))}
          </section>
        </div>
      </div>
    </div>
  );
}

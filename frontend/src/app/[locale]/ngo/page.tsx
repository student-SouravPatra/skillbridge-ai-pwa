"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useLocale } from "next-intl";
import { HeartHandshake, BarChart3, Users, IndianRupee } from "lucide-react";
import { apiFetch, getAccessToken } from "@/lib/api";

interface Cohort {
  id: string;
  name: string;
  cohort_code: string;
  city: string;
  member_count: number;
  stipends_disbursed_inr: number;
}

interface Analytics {
  cohort_name: string;
  total_learners: number;
  total_lessons_completed: number;
  average_mastery_p_known: number;
  credentials_issued: number;
  total_stipends_inr: number;
}

export default function NgoDashboardPage() {
  const locale = useLocale();
  const [cohorts, setCohorts] = useState<Cohort[]>([]);
  const [analytics, setAnalytics] = useState<Analytics | null>(null);
  const [needsAuth, setNeedsAuth] = useState(false);

  useEffect(() => {
    if (!getAccessToken()) {
      setNeedsAuth(true);
      return;
    }
    apiFetch<{ items: Cohort[] }>("/api/v1/ngo/cohorts")
      .then((res) => {
        setCohorts(res.items);
        if (res.items[0]) {
          apiFetch<Analytics>(`/api/v1/ngo/cohorts/${res.items[0].id}/analytics`)
            .then(setAnalytics)
            .catch(() => null);
        }
      })
      .catch(() => setNeedsAuth(true));
  }, []);

  if (needsAuth) {
    return (
      <div className="mx-auto max-w-lg space-y-4 px-4 py-16 text-center">
        <HeartHandshake className="mx-auto h-12 w-12 text-primary" />
        <h1 className="text-2xl font-bold">NGO & Government Dashboard</h1>
        <p className="text-muted">Sign in as an NGO Coordinator or Admin to manage cohorts, bulk onboard learners, and view anonymized impact analytics.</p>
        <Link href={`/${locale}/auth`} className="inline-flex min-h-12 items-center rounded-xl bg-primary px-6 font-semibold text-primary-fg">
          Sign in as NGO Coordinator
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-6 sm:py-8">
      <div>
        <h1 className="text-2xl font-bold text-fg sm:text-3xl">NGO / Government Impact Dashboard</h1>
        <p className="text-sm text-muted">Anonymized cohort analytics (zero PII exposed) and mock UPI learning stipend tracking.</p>
      </div>

      {analytics && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[
            { label: "Total Learners", value: analytics.total_learners, icon: Users },
            { label: "Lessons Completed", value: analytics.total_lessons_completed, icon: BarChart3 },
            { label: "Avg BKT Mastery", value: `${Math.round(analytics.average_mastery_p_known * 100)}%`, icon: HeartHandshake },
            { label: "Mock Stipends (INR)", value: `₹${analytics.total_stipends_inr}`, icon: IndianRupee },
          ].map((stat) => {
            const Icon = stat.icon;
            return (
              <div key={stat.label} className="rounded-2xl border border-border bg-surface p-5">
                <Icon className="mb-2 h-5 w-5 text-primary" />
                <p className="text-xs font-medium text-muted">{stat.label}</p>
                <p className="text-2xl font-extrabold text-fg">{stat.value}</p>
              </div>
            );
          })}
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-2">
        {cohorts.map((c) => (
          <button
            key={c.id}
            type="button"
            onClick={() => apiFetch<Analytics>(`/api/v1/ngo/cohorts/${c.id}/analytics`).then(setAnalytics)}
            className="rounded-2xl border border-border bg-surface p-5 text-left hover:border-primary"
          >
            <p className="font-mono text-xs text-accent">{c.cohort_code}</p>
            <h2 className="text-lg font-bold text-fg">{c.name}</h2>
            <p className="mt-1 text-sm text-muted">
              {c.city} • {c.member_count} enrolled • ₹{c.stipends_disbursed_inr} stipends (mock UPI)
            </p>
          </button>
        ))}
      </div>
    </div>
  );
}

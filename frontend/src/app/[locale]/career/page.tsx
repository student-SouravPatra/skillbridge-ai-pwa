"use client";

import React, { useState } from "react";
import { Award, Download, Mic, MicOff, MessageSquare, FileText, Sparkles } from "lucide-react";
import { useLocale } from "next-intl";
import { API_BASE, apiFetch, getAccessToken } from "@/lib/api";
import { listenOnce, speakText } from "@/lib/speech";

export default function CareerCoachPage() {
  const locale = useLocale();
  const [summary, setSummary] = useState("Friendly, reliable local professional skilled in safe digital payments and customer care.");
  const [experience, setExperience] = useState("2 years managing shop sales and UPI soundbox reconciliation.");
  const [project, setProject] = useState("Built a daily Cash vs UPI expense log saving 20 minutes every evening.");
  const [savedMsg, setSavedMsg] = useState("");
  const [listening, setListening] = useState(false);

  const [roleTitle, setRoleTitle] = useState("WhatsApp Customer Support Associate");
  const [questions, setQuestions] = useState<string[]>([]);
  const [activeQ, setActiveQ] = useState(0);
  const [answer, setAnswer] = useState("");
  const [feedback, setFeedback] = useState<{ score: number; strength: string; tips: string[] } | null>(null);

  function dictateSummary() {
    if (listening) return;
    setListening(true);
    listenOnce(
      locale,
      (txt) => {
        setSummary((prev) => `${prev} ${txt}`.trim());
        setListening(false);
      },
      () => setListening(false),
      () => setListening(false)
    );
  }

  async function saveResume() {
    if (!getAccessToken()) {
      setSavedMsg("Sign in to save your CV profile and attach verified credentials.");
      return;
    }
    await apiFetch("/api/v1/career/resume-turn", {
      method: "POST",
      body: JSON.stringify({ summary, experience_item: experience, project_item: project }),
    });
    setSavedMsg("Resume saved! Tap Download PDF CV to export.");
  }

  async function downloadPdf() {
    const token = getAccessToken();
    if (!token) {
      setSavedMsg("Please sign in first to generate your personalized PDF CV.");
      return;
    }
    const res = await fetch(`${API_BASE}/api/v1/career/resume/pdf`, {
      headers: { Authorization: `Bearer ${token}` },
      credentials: "include",
    });
    if (!res.ok) {
      setSavedMsg("Could not generate PDF CV right now.");
      return;
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "skillbridge-cv.pdf";
    a.click();
    URL.revokeObjectURL(url);
  }

  async function startInterview() {
    const res = await apiFetch<{ questions: string[] }>("/api/v1/career/interview/start", {
      method: "POST",
      body: JSON.stringify({ role_title: roleTitle, mode: "intermediate" }),
    });
    setQuestions(res.questions);
    setActiveQ(0);
    setFeedback(null);
    if (res.questions[0]) speakText(res.questions[0], locale);
  }

  async function scoreAnswer() {
    if (!questions[activeQ] || !answer.trim()) return;
    const res = await apiFetch<{ score: number; strength: string; tips: string[] }>(
      "/api/v1/career/interview/answer",
      {
        method: "POST",
        body: JSON.stringify({ question: questions[activeQ], answer }),
      }
    );
    setFeedback(res);
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-6 sm:py-8">
      <div>
        <h1 className="text-2xl font-bold text-fg sm:text-3xl">AI Career Coach</h1>
        <p className="text-sm text-muted">Build a simple resume by voice, export a clean PDF CV, and practice mock interviews.</p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Resume builder */}
        <section className="space-y-4 rounded-3xl border border-border bg-surface p-6 shadow-sm">
          <div className="flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-lg font-bold text-fg">
              <FileText className="h-5 w-5 text-primary" /> Voice Resume Builder
            </h2>
            <button
              type="button"
              onClick={dictateSummary}
              className="inline-flex min-h-10 items-center gap-1.5 rounded-xl bg-accent/15 px-3 text-xs font-semibold text-accent"
            >
              {listening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
              {listening ? "Listening..." : "Speak summary"}
            </button>
          </div>

          <label className="block space-y-1">
            <span className="text-xs font-semibold text-muted">About me (Summary)</span>
            <textarea rows={3} value={summary} onChange={(e) => setSummary(e.target.value)} className="w-full rounded-xl border border-border bg-bg p-3 text-sm" />
          </label>
          <label className="block space-y-1">
            <span className="text-xs font-semibold text-muted">Work / shop experience</span>
            <input value={experience} onChange={(e) => setExperience(e.target.value)} className="min-h-11 w-full rounded-xl border border-border bg-bg px-3 text-sm" />
          </label>
          <label className="block space-y-1">
            <span className="text-xs font-semibold text-muted">Practical task / project</span>
            <input value={project} onChange={(e) => setProject(e.target.value)} className="min-h-11 w-full rounded-xl border border-border bg-bg px-3 text-sm" />
          </label>

          <div className="flex flex-wrap gap-2">
            <button type="button" onClick={saveResume} className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-primary px-4 text-sm font-semibold text-primary-fg">
              <Sparkles className="h-4 w-4" /> Save profile
            </button>
            <button type="button" onClick={downloadPdf} className="inline-flex min-h-11 items-center gap-2 rounded-xl border border-border bg-bg px-4 text-sm font-semibold hover:bg-surface-alt">
              <Download className="h-4 w-4 text-primary" /> Download PDF CV
            </button>
          </div>
          {savedMsg && <p role="status" className="text-xs font-medium text-primary">{savedMsg}</p>}
        </section>

        {/* Mock Interview */}
        <section className="space-y-4 rounded-3xl border border-border bg-surface p-6 shadow-sm">
          <h2 className="flex items-center gap-2 text-lg font-bold text-fg">
            <MessageSquare className="h-5 w-5 text-accent" /> Mock Interview Practice
          </h2>

          <div className="flex gap-2">
            <input
              value={roleTitle}
              onChange={(e) => setRoleTitle(e.target.value)}
              className="min-h-11 flex-1 rounded-xl border border-border bg-bg px-3 text-sm"
              placeholder="Target role..."
            />
            <button type="button" onClick={startInterview} className="min-h-11 rounded-xl bg-accent px-4 text-sm font-semibold text-accent-fg">
              Start
            </button>
          </div>

          {questions.length > 0 && (
            <div className="space-y-3 rounded-2xl border border-border bg-bg p-4">
              <p className="text-xs font-bold uppercase text-muted">Question {activeQ + 1} of {questions.length}</p>
              <p className="font-semibold text-fg">{questions[activeQ]}</p>
              <textarea
                rows={3}
                value={answer}
                onChange={(e) => setAnswer(e.target.value)}
                placeholder="Type or speak your answer using the STAR method..."
                className="w-full rounded-xl border border-border bg-surface p-3 text-sm"
              />
              <div className="flex flex-wrap gap-2">
                <button type="button" onClick={scoreAnswer} className="min-h-10 rounded-lg bg-primary px-4 text-xs font-semibold text-primary-fg">
                  Get feedback
                </button>
                {activeQ < questions.length - 1 && (
                  <button
                    type="button"
                    onClick={() => { setActiveQ(activeQ + 1); setAnswer(""); setFeedback(null); }}
                    className="min-h-10 rounded-lg border border-border px-3 text-xs font-semibold"
                  >
                    Next question
                  </button>
                )}
              </div>
              {feedback && (
                <div className="space-y-1.5 rounded-xl bg-success/10 p-3 text-xs">
                  <p className="flex items-center gap-1.5 font-bold text-success">
                    <Award className="h-4 w-4" /> Score: {feedback.score}/100 — {feedback.strength}
                  </p>
                  <ul className="list-disc space-y-0.5 pl-4 text-fg">
                    {feedback.tips.map((t) => (
                      <li key={t}>{t}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}

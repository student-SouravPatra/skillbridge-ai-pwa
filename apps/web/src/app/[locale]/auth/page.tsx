"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { useLocale } from "next-intl";
import { Mail, Phone, ShieldCheck, ArrowRight, CheckCircle2 } from "lucide-react";
import { apiFetch, saveAuthSession } from "@/lib/api";

export default function AuthPage() {
  const locale = useLocale();
  const router = useRouter();
  const [tab, setTab] = useState<"otp" | "email">("otp");
  const [emailMode, setEmailMode] = useState<"login" | "register">("login");

  const [phone, setPhone] = useState("+919876543210");
  const [otpSent, setOtpSent] = useState(false);
  const [otpHint, setOtpHint] = useState("");
  const [otpCode, setOtpCode] = useState("");

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [role, setRole] = useState<"learner" | "mentor" | "employer" | "ngo_admin">("learner");
  const [isMinor, setIsMinor] = useState(false);
  const [guardianOk, setGuardianOk] = useState(false);
  const [privacyOk, setPrivacyOk] = useState(true);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function handleRequestOtp(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await apiFetch<{ status: string; dev_hint?: string }>("/api/v1/auth/otp/request", {
        method: "POST",
        body: JSON.stringify({ phone_e164: phone }),
      });
      setOtpSent(true);
      setOtpHint(res.dev_hint || "");
      setSuccess("OTP sent! (Mock provider active in dev)");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not send OTP");
    } finally {
      setLoading(false);
    }
  }

  async function handleVerifyOtp(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await apiFetch<Parameters<typeof saveAuthSession>[0]>("/api/v1/auth/otp/verify", {
        method: "POST",
        body: JSON.stringify({
          phone_e164: phone,
          code: otpCode,
          preferred_language: locale,
          is_minor: isMinor,
          guardian_consent_verified: guardianOk,
        }),
      });
      saveAuthSession(res);
      router.push(res.onboarding_completed ? `/${locale}/learn` : `/${locale}/onboarding`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "OTP verification failed");
    } finally {
      setLoading(false);
    }
  }

  async function handleEmailSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const path = emailMode === "login" ? "/api/v1/auth/login" : "/api/v1/auth/register";
      const body =
        emailMode === "login"
          ? { email, password }
          : {
              email,
              password,
              display_name: displayName || "Learner",
              preferred_language: locale,
              role,
              is_minor: isMinor,
              guardian_consent_verified: guardianOk,
              privacy_consent: privacyOk,
            };
      const res = await apiFetch<Parameters<typeof saveAuthSession>[0]>(path, {
        method: "POST",
        body: JSON.stringify(body),
      });
      saveAuthSession(res);
      if (res.role === "employer") router.push(`/${locale}/employer`);
      else if (res.role === "ngo_admin") router.push(`/${locale}/ngo`);
      else if (res.role === "admin") router.push(`/${locale}/admin`);
      else router.push(res.onboarding_completed ? `/${locale}/learn` : `/${locale}/onboarding`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto max-w-md px-4 py-10">
      <div className="rounded-3xl border border-border bg-surface p-6 shadow-sm sm:p-8">
        <div className="mb-6 space-y-2 text-center">
          <div className="mx-auto inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-primary/10 text-primary">
            <ShieldCheck className="h-6 w-6" aria-hidden="true" />
          </div>
          <h1 className="text-2xl font-bold text-fg">Sign in to SkillBridge AI</h1>
          <p className="text-sm text-muted">
            Save progress across devices, earn QR micro-credentials, and apply to local work.
          </p>
        </div>

        <div role="tablist" className="mb-6 grid grid-cols-2 gap-2 rounded-xl bg-surface-alt p-1">
          <button
            type="button"
            role="tab"
            aria-selected={tab === "otp"}
            onClick={() => { setTab("otp"); setError(""); }}
            className={`flex min-h-11 items-center justify-center gap-2 rounded-lg text-sm font-semibold ${
              tab === "otp" ? "bg-surface text-fg shadow-sm" : "text-muted"
            }`}
          >
            <Phone className="h-4 w-4" aria-hidden="true" />
            Phone OTP
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={tab === "email"}
            onClick={() => { setTab("email"); setError(""); }}
            className={`flex min-h-11 items-center justify-center gap-2 rounded-lg text-sm font-semibold ${
              tab === "email" ? "bg-surface text-fg shadow-sm" : "text-muted"
            }`}
          >
            <Mail className="h-4 w-4" aria-hidden="true" />
            Email
          </button>
        </div>

        {error && (
          <div role="alert" className="mb-4 rounded-xl border border-danger/30 bg-danger/10 p-3 text-sm text-danger">
            {error}
          </div>
        )}
        {success && (
          <div role="status" className="mb-4 flex items-center gap-2 rounded-xl bg-success/10 p-3 text-sm text-success">
            <CheckCircle2 className="h-4 w-4 shrink-0" />
            <span>{success} {otpHint && <strong>(Dev OTP: {otpHint})</strong>}</span>
          </div>
        )}

        {tab === "otp" ? (
          <form onSubmit={otpSent ? handleVerifyOtp : handleRequestOtp} className="space-y-4">
            <label className="block space-y-1.5">
              <span className="text-sm font-medium text-fg">Mobile number (+91...)</span>
              <input
                type="tel"
                required
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                disabled={otpSent}
                className="min-h-12 w-full rounded-xl border border-border bg-bg px-4 text-base text-fg"
              />
            </label>

            {otpSent && (
              <>
                <label className="block space-y-1.5">
                  <span className="text-sm font-medium text-fg">Enter 6-digit OTP</span>
                  <input
                    type="text"
                    required
                    inputMode="numeric"
                    value={otpCode}
                    onChange={(e) => setOtpCode(e.target.value)}
                    placeholder="123456"
                    className="min-h-12 w-full rounded-xl border border-border bg-bg px-4 text-lg tracking-widest text-fg"
                  />
                </label>

                <label className="flex items-start gap-2.5 text-sm text-muted">
                  <input type="checkbox" checked={isMinor} onChange={(e) => setIsMinor(e.target.checked)} className="mt-1 h-4 w-4" />
                  <span>I am under 18 years old (DPDP Act minor protection applies)</span>
                </label>
                {isMinor && (
                  <label className="flex items-start gap-2.5 text-sm text-muted">
                    <input type="checkbox" checked={guardianOk} onChange={(e) => setGuardianOk(e.target.checked)} className="mt-1 h-4 w-4" />
                    <span>My parent or guardian has verified consent for learning</span>
                  </label>
                )}
              </>
            )}

            <button
              type="submit"
              disabled={loading}
              className="flex min-h-12 w-full items-center justify-center gap-2 rounded-xl bg-primary px-5 text-base font-semibold text-primary-fg hover:opacity-90 disabled:opacity-60"
            >
              <span>{otpSent ? "Verify & continue" : "Send OTP"}</span>
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </button>
            {otpSent && (
              <button
                type="button"
                onClick={() => { setOtpSent(false); setOtpCode(""); }}
                className="w-full text-sm font-medium text-primary hover:underline"
              >
                Use a different phone number
              </button>
            )}
          </form>
        ) : (
          <form onSubmit={handleEmailSubmit} className="space-y-4">
            <div className="flex justify-center gap-4 text-sm font-medium">
              <button type="button" onClick={() => setEmailMode("login")} className={emailMode === "login" ? "text-primary underline" : "text-muted"}>
                Existing account
              </button>
              <button type="button" onClick={() => setEmailMode("register")} className={emailMode === "register" ? "text-primary underline" : "text-muted"}>
                Create account
              </button>
            </div>

            {emailMode === "register" && (
              <label className="block space-y-1.5">
                <span className="text-sm font-medium">Your name</span>
                <input
                  type="text"
                  required
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  className="min-h-12 w-full rounded-xl border border-border bg-bg px-4 text-fg"
                />
              </label>
            )}

            <label className="block space-y-1.5">
              <span className="text-sm font-medium">Email</span>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="min-h-12 w-full rounded-xl border border-border bg-bg px-4 text-fg"
              />
            </label>

            <label className="block space-y-1.5">
              <span className="text-sm font-medium">Password</span>
              <input
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="min-h-12 w-full rounded-xl border border-border bg-bg px-4 text-fg"
              />
            </label>

            {emailMode === "register" && (
              <>
                <label className="block space-y-1.5">
                  <span className="text-sm font-medium">I am joining as</span>
                  <select
                    value={role}
                    onChange={(e) => setRole(e.target.value as typeof role)}
                    className="min-h-12 w-full rounded-xl border border-border bg-bg px-4 text-fg"
                  >
                    <option value="learner">Learner</option>
                    <option value="mentor">Mentor</option>
                    <option value="employer">Local Employer</option>
                    <option value="ngo_admin">NGO / Govt Coordinator</option>
                  </select>
                </label>

                <label className="flex items-start gap-2.5 text-sm text-muted">
                  <input type="checkbox" checked={privacyOk} onChange={(e) => setPrivacyOk(e.target.checked)} required className="mt-1 h-4 w-4" />
                  <span>I consent to minimal data processing to save my learning progress (DPDP Act 2023).</span>
                </label>
              </>
            )}

            <button
              type="submit"
              disabled={loading}
              className="flex min-h-12 w-full items-center justify-center gap-2 rounded-xl bg-primary px-5 text-base font-semibold text-primary-fg hover:opacity-90"
            >
              <span>{emailMode === "login" ? "Sign in" : "Create free account"}</span>
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </button>
          </form>
        )}

        <p className="mt-6 text-center text-xs text-muted">
          No credit card ever required. Demo accounts are listed in README.md.
        </p>
      </div>
    </div>
  );
}

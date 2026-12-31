"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useLocale } from "next-intl";
import { ExternalLink, Lock, ShieldCheck, AlertCircle } from "lucide-react";
import { apiFetch, getAccessToken } from "@/lib/api";
import { getLocalizedText } from "@/lib/utils";

interface CredentialItem {
  id: string;
  verification_code: string;
  title_i18n: Record<string, string>;
  level: string;
  mastery_score: number;
  issued_at: string;
  payload_hash: string;
  qr_payload: string;
  signature_valid: boolean;
  appeal_status: string;
}

interface PassportData {
  holder_name: string;
  city: string;
  state: string;
  share_enabled: boolean;
  credentials: CredentialItem[];
}

export default function PassportPage() {
  const locale = useLocale();
  const [data, setData] = useState<PassportData | null>(null);
  const [qrMap, setQrMap] = useState<Record<string, string>>({});
  const [message, setMessage] = useState("");
  const [guest, setGuest] = useState(false);

  useEffect(() => {
    if (!getAccessToken()) {
      setGuest(true);
      return;
    }
    apiFetch<PassportData>("/api/v1/passport/me")
      .then(async (res) => {
        setData(res);
        // Dynamic-import qrcode so landing/learn bundles stay tiny
        const QRCode = (await import("qrcode")).default;
        const map: Record<string, string> = {};
        for (const c of res.credentials) {
          const url = `${window.location.origin}/${locale}/verify/${c.verification_code}`;
          map[c.id] = await QRCode.toDataURL(url, { width: 148, margin: 1 });
        }
        setQrMap(map);
      })
      .catch(() => setGuest(true));
  }, [locale]);

  async function toggleShare() {
    if (!data) return;
    const next = !data.share_enabled;
    await apiFetch("/api/v1/passport/me/share", {
      method: "PATCH",
      body: JSON.stringify({ share_enabled: next }),
    });
    setData({ ...data, share_enabled: next });
    setMessage(next ? "Public QR verification enabled." : "Public sharing paused — QR links will show private.");
  }

  async function submitAppeal(credId: string) {
    await apiFetch(`/api/v1/passport/credentials/${credId}/appeal`, {
      method: "POST",
      body: JSON.stringify({ note: "Requesting human review of credential status." }),
    });
    setMessage("Appeal submitted for human review.");
  }

  if (guest) {
    return (
      <div className="mx-auto max-w-lg space-y-4 px-4 py-16 text-center">
        <ShieldCheck className="mx-auto h-12 w-12 text-primary" />
        <h1 className="text-2xl font-bold">Your Skill Passport</h1>
        <p className="text-muted">
          Sign in to view your tamper-evident QR micro-credentials, mastery history, and sharing controls.
        </p>
        <Link href={`/${locale}/auth`} className="inline-flex min-h-12 items-center rounded-xl bg-primary px-6 font-semibold text-primary-fg">
          Sign in to view passport
        </Link>
      </div>
    );
  }

  if (!data) {
    return <div className="mx-auto max-w-4xl px-4 py-12 text-muted">Loading Skill Passport...</div>;
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-6 sm:py-8">
      <div className="flex flex-wrap items-start justify-between gap-4 rounded-3xl border border-border bg-surface p-6">
        <div className="space-y-1">
          <p className="text-xs font-bold uppercase tracking-wider text-primary">Tamper-Evident Skill Passport</p>
          <h1 className="text-2xl font-extrabold text-fg sm:text-3xl">{data.holder_name}</h1>
          <p className="text-sm text-muted">
            {[data.city, data.state].filter(Boolean).join(", ") || "India"} • SHA-256 + HMAC signed micro-credentials
          </p>
        </div>
        <button
          type="button"
          onClick={toggleShare}
          className="inline-flex min-h-11 items-center gap-2 rounded-xl border border-border bg-bg px-4 text-sm font-semibold hover:bg-surface-alt"
        >
          <Lock className="h-4 w-4 text-primary" />
          {data.share_enabled ? "Public sharing ON" : "Public sharing PAUSED"}
        </button>
      </div>

      {message && (
        <p role="status" className="rounded-xl bg-primary/10 px-4 py-2.5 text-sm font-medium text-primary">
          {message}
        </p>
      )}

      {data.credentials.length === 0 ? (
        <div className="rounded-2xl border border-border bg-surface p-8 text-center">
          <p className="text-muted">Complete lessons & quizzes in the Learn Hub to unlock your first verified QR credential.</p>
          <Link href={`/${locale}/learn`} className="mt-4 inline-flex min-h-11 items-center rounded-xl bg-primary px-5 text-sm font-semibold text-primary-fg">
            Go to Learn Hub
          </Link>
        </div>
      ) : (
        <div className="grid gap-5 md:grid-cols-2">
          {data.credentials.map((cred) => (
            <article key={cred.id} className="flex flex-col justify-between gap-4 rounded-2xl border border-border bg-surface p-5 shadow-sm">
              <div className="flex items-start justify-between gap-4">
                <div className="space-y-1.5">
                  <span className="inline-flex items-center gap-1 rounded-full bg-success/10 px-2.5 py-0.5 text-xs font-bold text-success">
                    <ShieldCheck className="h-3.5 w-3.5" />
                    {cred.signature_valid ? "Signature Verified" : "Check Required"}
                  </span>
                  <h2 className="text-lg font-bold text-fg">{getLocalizedText(cred.title_i18n, locale)}</h2>
                  <p className="text-xs capitalize text-muted">
                    Level: {cred.level} • Mastery: {Math.round(cred.mastery_score * 100)}%
                  </p>
                  <p className="font-mono text-xs text-fg">{cred.verification_code}</p>
                  <p className="truncate font-mono text-[10px] text-muted" title={cred.payload_hash}>
                    SHA-256: {cred.payload_hash.slice(0, 20)}...
                  </p>
                </div>
                {qrMap[cred.id] && (
                  <img
                    src={qrMap[cred.id]}
                    alt={`QR code for ${cred.verification_code}`}
                    className="h-28 w-28 shrink-0 rounded-lg border border-border bg-white p-1"
                  />
                )}
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 border-t border-border pt-3">
                <Link
                  href={`/${locale}/verify/${cred.verification_code}`}
                  className="inline-flex items-center gap-1.5 text-sm font-semibold text-primary hover:underline"
                >
                  Open public verifier <ExternalLink className="h-3.5 w-3.5" />
                </Link>
                <button
                  type="button"
                  onClick={() => submitAppeal(cred.id)}
                  className="inline-flex items-center gap-1 text-xs font-medium text-muted hover:text-fg"
                >
                  <AlertCircle className="h-3.5 w-3.5" />
                  {cred.appeal_status === "pending" ? "Appeal pending" : "Request review"}
                </button>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}

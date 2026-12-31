"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { useLocale } from "next-intl";
import { ShieldCheck, ShieldX } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { getLocalizedText } from "@/lib/utils";

interface VerifyResult {
  valid: boolean;
  reason?: string;
  verification_code: string;
  holder_name?: string;
  title_i18n?: Record<string, string>;
  level?: string;
  mastery_score?: number;
  issued_at?: string;
  payload_hash?: string;
  tamper_check?: string;
}

export default function PublicVerifyPage() {
  const params = useParams<{ code: string }>();
  const locale = useLocale();
  const [result, setResult] = useState<VerifyResult | null>(null);

  useEffect(() => {
    apiFetch<VerifyResult>(`/api/v1/passport/verify/${encodeURIComponent(params.code)}`)
      .then(setResult)
      .catch(() =>
        setResult({
          valid: false,
          reason: "Unable to reach verification server.",
          verification_code: params.code,
        })
      );
  }, [params.code]);

  if (!result) {
    return <div className="mx-auto max-w-lg px-4 py-16 text-center text-muted">Verifying cryptographic signature...</div>;
  }

  return (
    <div className="mx-auto max-w-lg px-4 py-12">
      <div className="space-y-5 rounded-3xl border border-border bg-surface p-6 text-center shadow-sm sm:p-8">
        {result.valid ? (
          <>
            <div className="mx-auto inline-flex h-16 w-16 items-center justify-center rounded-2xl bg-success/15 text-success">
              <ShieldCheck className="h-9 w-9" />
            </div>
            <div>
              <p className="text-xs font-bold uppercase tracking-wider text-success">Authentic Credential</p>
              <h1 className="text-2xl font-extrabold text-fg">
                {getLocalizedText(result.title_i18n, locale)}
              </h1>
              <p className="text-muted">Awarded to {result.holder_name}</p>
            </div>
            <dl className="space-y-2 rounded-2xl bg-bg p-4 text-left text-sm">
              <div className="flex justify-between gap-2">
                <dt className="text-muted">Code</dt>
                <dd className="font-mono font-semibold">{result.verification_code}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-muted">Level</dt>
                <dd className="capitalize font-medium">{result.level}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-muted">Mastery</dt>
                <dd className="font-medium">{Math.round((result.mastery_score || 0) * 100)}%</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-muted">Tamper Check</dt>
                <dd className="font-semibold text-success">{result.tamper_check}</dd>
              </div>
              <div className="pt-1">
                <dt className="text-xs text-muted">SHA-256 Digest</dt>
                <dd className="break-all font-mono text-[11px] text-fg">{result.payload_hash}</dd>
              </div>
            </dl>
          </>
        ) : (
          <>
            <div className="mx-auto inline-flex h-16 w-16 items-center justify-center rounded-2xl bg-danger/15 text-danger">
              <ShieldX className="h-9 w-9" />
            </div>
            <h1 className="text-2xl font-bold text-fg">Verification Failed</h1>
            <p className="text-muted">{result.reason}</p>
            <p className="font-mono text-xs text-muted">{result.verification_code}</p>
          </>
        )}
      </div>
    </div>
  );
}

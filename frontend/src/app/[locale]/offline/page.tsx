import Link from "next/link";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { WifiOff, BookOpen } from "lucide-react";

export default async function OfflineFallbackPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("offlinePage");

  return (
    <div className="mx-auto flex max-w-lg flex-col items-center justify-center gap-5 px-4 py-20 text-center">
      <div className="inline-flex h-16 w-16 items-center justify-center rounded-2xl bg-warning/15 text-warning">
        <WifiOff className="h-8 w-8" aria-hidden="true" />
      </div>
      <h1 className="text-2xl font-bold text-fg">{t("title")}</h1>
      <p className="text-muted">{t("desc")}</p>
      <Link
        href={`/${locale}/learn`}
        className="inline-flex min-h-12 items-center gap-2 rounded-xl bg-primary px-5 text-sm font-semibold text-primary-fg"
      >
        <BookOpen className="h-4 w-4" aria-hidden="true" />
        {t("cta")}
      </Link>
    </div>
  );
}

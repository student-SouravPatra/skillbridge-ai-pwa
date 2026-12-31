import Link from "next/link";
import { getTranslations, setRequestLocale } from "next-intl/server";
import {
  ArrowRight,
  Mic,
  ShieldCheck,
  Smartphone,
  Wrench,
  Code2,
  WifiOff,
  Lock,
  Sparkles,
} from "lucide-react";
import {
  FaqAccordion,
  InstallAppButton,
  ModePreviewTabs,
  OfflineDemoCard,
} from "@/components/LandingInteractive";

export default async function LandingPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  setRequestLocale(locale);

  const t = await getTranslations();

  const faqItems = [
    { q: t("faq.q1"), a: t("faq.a1") },
    { q: t("faq.q2"), a: t("faq.a2") },
    { q: t("faq.q3"), a: t("faq.a3") },
    { q: t("faq.q4"), a: t("faq.a4") },
  ];

  return (
    <div className="mx-auto max-w-6xl space-y-16 px-4 py-8 sm:space-y-24 sm:py-12">
      {/* Asymmetric warm hero */}
      <section className="grid items-center gap-10 lg:grid-cols-12">
        <div className="space-y-6 lg:col-span-7">
          <div className="inline-flex items-center gap-2 rounded-full border border-border bg-surface px-3.5 py-1.5 text-xs font-semibold text-primary">
            <WifiOff className="h-3.5 w-3.5 text-accent" aria-hidden="true" />
            <span>{t("hero.badge")}</span>
          </div>

          <h1 className="text-3xl font-extrabold leading-tight tracking-tight text-fg sm:text-5xl">
            {t("hero.title")}
          </h1>

          <p className="max-w-2xl text-base leading-relaxed text-muted sm:text-lg">
            {t("hero.subtitle")}
          </p>

          <div className="flex flex-wrap items-center gap-3">
            <Link
              href={`/${locale}/onboarding`}
              className="inline-flex min-h-13 items-center gap-2 rounded-xl bg-primary px-6 text-base font-semibold text-primary-fg shadow-sm hover:opacity-90"
            >
              <span>{t("hero.ctaPrimary")}</span>
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>

            <Link
              href={`/${locale}/tutor`}
              className="inline-flex min-h-13 items-center gap-2 rounded-xl border border-border bg-surface px-5 text-base font-semibold text-fg hover:bg-surface-alt"
            >
              <Mic className="h-5 w-5 text-accent" aria-hidden="true" />
              <span>{t("hero.ctaSecondary")}</span>
            </Link>
          </div>

          <InstallAppButton label={t("hero.installPrompt")} />

          <p className="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-muted">
            <Lock className="h-3.5 w-3.5 text-primary" aria-hidden="true" />
            <span>{t("hero.trustLine")}</span>
          </p>
        </div>

        <div className="lg:col-span-5">
          <ModePreviewTabs />
        </div>
      </section>

      {/* Three-mode progression strip */}
      <section aria-labelledby="modes-heading" className="space-y-6">
        <div className="max-w-2xl space-y-2">
          <h2 id="modes-heading" className="text-2xl font-bold tracking-tight sm:text-3xl">
            {t("modes.heading")}
          </h2>
          <p className="text-muted">{t("modes.subheading")}</p>
        </div>

        <div className="grid gap-5 md:grid-cols-3">
          {[
            {
              key: "beginner",
              step: "01",
              icon: Smartphone,
              accent: "border-l-primary",
              pill: "bg-primary/10 text-primary",
            },
            {
              key: "intermediate",
              step: "02",
              icon: Wrench,
              accent: "border-l-accent",
              pill: "bg-accent/10 text-accent",
            },
            {
              key: "pro",
              step: "03",
              icon: Code2,
              accent: "border-l-success",
              pill: "bg-success/10 text-success",
            },
          ].map((mode) => {
            const Icon = mode.icon;
            return (
              <article
                key={mode.key}
                className={`flex flex-col justify-between gap-5 rounded-2xl border border-l-4 border-border ${mode.accent} bg-surface p-6`}
              >
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <span className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-bold ${mode.pill}`}>
                      <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                      {t(`modes.${mode.key}.label`)}
                    </span>
                    <span className="font-mono text-xs text-muted">{mode.step}</span>
                  </div>
                  <h3 className="text-lg font-bold text-fg">{t(`modes.${mode.key}.title`)}</h3>
                  <p className="text-sm leading-relaxed text-muted">{t(`modes.${mode.key}.desc`)}</p>
                </div>
                <Link
                  href={`/${locale}/learn?mode=${mode.key}`}
                  className="inline-flex min-h-11 items-center gap-1.5 text-sm font-semibold text-primary hover:underline"
                >
                  <span>{t(`modes.${mode.key}.cta`)}</span>
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Link>
              </article>
            );
          })}
        </div>
      </section>

      {/* Offline resilience demo */}
      <section aria-labelledby="offline-heading" className="grid items-center gap-8 lg:grid-cols-12">
        <div className="space-y-3 lg:col-span-5">
          <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-accent">
            <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
            Offline-first PWA
          </span>
          <h2 id="offline-heading" className="text-2xl font-bold tracking-tight sm:text-3xl">
            {t("offlineDemo.title")}
          </h2>
          <p className="text-sm leading-relaxed text-muted sm:text-base">
            {t("offlineDemo.subtitle")}
          </p>
        </div>
        <div className="lg:col-span-7">
          <OfflineDemoCard />
        </div>
      </section>

      {/* Impact numbers (explicitly labeled pilot targets) */}
      <section
        aria-labelledby="impact-heading"
        className="rounded-3xl border border-border bg-surface-alt p-6 sm:p-10"
      >
        <div className="mb-6 flex flex-wrap items-center justify-between gap-2">
          <h2 id="impact-heading" className="text-xl font-bold sm:text-2xl">
            {t("impact.heading")}
          </h2>
          <span className="inline-flex items-center gap-1 rounded-full bg-surface px-3 py-1 text-xs font-medium text-muted">
            <ShieldCheck className="h-3.5 w-3.5 text-primary" aria-hidden="true" />
            Placeholder pilot metrics
          </span>
        </div>
        <dl className="grid grid-cols-2 gap-6 lg:grid-cols-4">
          {[
            { label: t("impact.learners"), value: "100,000+" },
            { label: t("impact.languages"), value: "6" },
            { label: t("impact.bundle"), value: "< 150 KB" },
            { label: t("impact.free"), value: "₹0" },
          ].map((stat) => (
            <div key={stat.label} className="space-y-1">
              <dt className="text-xs font-medium text-muted sm:text-sm">{stat.label}</dt>
              <dd className="text-2xl font-extrabold tracking-tight text-primary sm:text-4xl">
                {stat.value}
              </dd>
            </div>
          ))}
        </dl>
      </section>

      {/* FAQ */}
      <section aria-labelledby="faq-heading" className="mx-auto max-w-3xl space-y-5">
        <h2 id="faq-heading" className="text-2xl font-bold tracking-tight sm:text-3xl">
          {t("faq.heading")}
        </h2>
        <FaqAccordion items={faqItems} />
      </section>

      {/* Footer */}
      <footer className="flex flex-wrap items-center justify-between gap-4 border-t border-border pt-6 text-sm text-muted">
        <p>{t("footer.rights")}</p>
        <div className="flex flex-wrap items-center gap-4">
          <Link href={`/${locale}/settings`} className="hover:text-fg hover:underline">
            {t("footer.privacy")}
          </Link>
          <Link href={`/${locale}/passport`} className="hover:text-fg hover:underline">
            {t("nav.passport")}
          </Link>
          <Link href={`/${locale}/community`} className="hover:text-fg hover:underline">
            {t("nav.community")}
          </Link>
        </div>
      </footer>
    </div>
  );
}

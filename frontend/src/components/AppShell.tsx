"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useLocale, useTranslations } from "next-intl";
import {
  BookOpen,
  Briefcase,
  Compass,
  Globe,
  Menu,
  MessageCircle,
  Moon,
  ShieldCheck,
  SignalLow,
  Sun,
  Users,
  Wifi,
  WifiOff,
  X,
  Building2,
  HeartHandshake,
  Settings,
  UserCheck,
} from "lucide-react";
import { LANGUAGES } from "@/i18n/config";
import { usePreferences } from "@/lib/preferences";
import { cn } from "@/lib/utils";

export function BrandMark() {
  return (
    <span
      className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-primary text-primary-fg shadow-sm"
      aria-hidden="true"
    >
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
        <path
          d="M4 17h16M6 17v-2a6 6 0 0 1 12 0v2"
          stroke="currentColor"
          strokeWidth="2.2"
          strokeLinecap="round"
        />
        <circle cx="12" cy="5.5" r="2.2" fill="#F08A4B" />
      </svg>
    </span>
  );
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const t = useTranslations("nav");
  const locale = useLocale();
  const pathname = usePathname();
  const router = useRouter();
  const prefs = usePreferences();
  const [drawerOpen, setDrawerOpen] = useState(false);

  const navItems = [
    { href: `/${locale}/learn`, label: t("learn"), icon: BookOpen },
    { href: `/${locale}/tutor`, label: t("tutor"), icon: MessageCircle },
    { href: `/${locale}/jobs`, label: t("jobs"), icon: Briefcase },
    { href: `/${locale}/passport`, label: t("passport"), icon: ShieldCheck },
  ];

  const moreItems = [
    { href: `/${locale}/career`, label: t("career"), icon: Compass },
    { href: `/${locale}/community`, label: t("community"), icon: Users },
    { href: `/${locale}/employer`, label: t("employer"), icon: Building2 },
    { href: `/${locale}/ngo`, label: t("ngo"), icon: HeartHandshake },
    { href: `/${locale}/admin`, label: t("admin"), icon: UserCheck },
    { href: `/${locale}/settings`, label: t("settings"), icon: Settings },
  ];

  function switchLocale(nextLocale: string) {
    const rest = pathname.replace(new RegExp(`^/${locale}`), "") || "";
    router.push(`/${nextLocale}${rest}`);
  }

  return (
    <div className="flex min-h-screen flex-col bg-bg text-fg">
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>

      {/* Offline banner when disconnected */}
      {!prefs.isOnline && (
        <div
          role="status"
          aria-live="polite"
          className="flex items-center justify-center gap-2 bg-warning px-4 py-2 text-sm font-medium text-white"
        >
          <WifiOff className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{t("offline")} — downloaded lessons stay available and progress queues locally.</span>
        </div>
      )}

      {/* Top header */}
      <header className="sticky top-0 z-40 border-b border-border bg-surface/95 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-2 px-4">
          <Link
            href={`/${locale}`}
            className="flex min-h-11 items-center gap-2.5 font-bold tracking-tight text-fg"
          >
            <BrandMark />
            <span className="text-base sm:text-lg">SkillBridge AI</span>
          </Link>

          {/* Desktop primary nav */}
          <nav aria-label="Primary navigation" className="hidden items-center gap-1 md:flex">
            {navItems.map((item) => {
              const Icon = item.icon;
              const active = pathname.startsWith(item.href);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={cn(
                    "flex min-h-11 items-center gap-2 rounded-lg px-3 text-sm font-medium transition-colors",
                    active
                      ? "bg-primary text-primary-fg"
                      : "text-fg hover:bg-surface-alt"
                  )}
                >
                  <Icon className="h-4 w-4" aria-hidden="true" />
                  <span>{item.label}</span>
                </Link>
              );
            })}
          </nav>

          {/* Compact utility controls */}
          <div className="flex items-center gap-1.5">
            <span
              className={cn(
                "hidden items-center gap-1 rounded-full border border-border px-2.5 py-1 text-xs font-medium lg:inline-flex",
                prefs.isOnline ? "text-success" : "text-warning"
              )}
              aria-live="polite"
            >
              {prefs.isOnline ? (
                <Wifi className="h-3.5 w-3.5" aria-hidden="true" />
              ) : (
                <WifiOff className="h-3.5 w-3.5" aria-hidden="true" />
              )}
              {prefs.isOnline ? t("online") : t("offline")}
            </span>

            <label className="relative inline-flex items-center">
              <Globe className="pointer-events-none absolute left-2.5 h-4 w-4 text-muted" aria-hidden="true" />
              <span className="sr-only">Language</span>
              <select
                value={locale}
                onChange={(e) => switchLocale(e.target.value)}
                className="min-h-10 cursor-pointer rounded-lg border border-border bg-surface py-1.5 pl-8 pr-2 text-xs font-medium text-fg sm:text-sm"
                aria-label="Choose language"
              >
                {LANGUAGES.map((lang) => (
                  <option key={lang.code} value={lang.code}>
                    {lang.nativeName}
                  </option>
                ))}
              </select>
            </label>

            <button
              type="button"
              onClick={() => prefs.setLowDataMode(!prefs.lowDataMode)}
              aria-pressed={prefs.lowDataMode}
              title={t("lowData")}
              className={cn(
                "hidden min-h-10 items-center gap-1 rounded-lg border px-2.5 text-xs font-medium sm:inline-flex",
                prefs.lowDataMode
                  ? "border-accent bg-accent text-accent-fg"
                  : "border-border bg-surface text-fg hover:bg-surface-alt"
              )}
            >
              <SignalLow className="h-4 w-4" aria-hidden="true" />
              <span className="hidden xl:inline">{t("lowData")}</span>
            </button>

            <button
              type="button"
              onClick={() => prefs.setDark(!prefs.dark)}
              aria-label={prefs.dark ? "Switch to light mode" : "Switch to dark mode"}
              className="inline-flex min-h-10 min-w-10 items-center justify-center rounded-lg border border-border bg-surface text-fg hover:bg-surface-alt"
            >
              {prefs.dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>

            <Link
              href={`/${locale}/auth`}
              className="hidden min-h-10 items-center rounded-lg bg-primary px-3.5 text-sm font-semibold text-primary-fg hover:opacity-90 sm:inline-flex"
            >
              {t("signIn")}
            </Link>

            <button
              type="button"
              onClick={() => setDrawerOpen(!drawerOpen)}
              aria-expanded={drawerOpen}
              aria-label={t("menu")}
              className="inline-flex min-h-10 min-w-10 items-center justify-center rounded-lg border border-border bg-surface text-fg hover:bg-surface-alt"
            >
              {drawerOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </div>

        {/* Slide-down accessible menu */}
        {drawerOpen && (
          <div className="border-t border-border bg-surface px-4 py-4 shadow-lg">
            <div className="mx-auto grid max-w-6xl grid-cols-2 gap-2 sm:grid-cols-3 md:grid-cols-4">
              {[...navItems, ...moreItems].map((item) => {
                const Icon = item.icon;
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    onClick={() => setDrawerOpen(false)}
                    className="flex min-h-12 items-center gap-2.5 rounded-xl border border-border bg-bg px-3 text-sm font-medium text-fg hover:bg-surface-alt"
                  >
                    <Icon className="h-4 w-4 text-primary" aria-hidden="true" />
                    <span>{item.label}</span>
                  </Link>
                );
              })}
              <Link
                href={`/${locale}/onboarding`}
                onClick={() => setDrawerOpen(false)}
                className="flex min-h-12 items-center gap-2.5 rounded-xl bg-accent px-3 text-sm font-semibold text-accent-fg"
              >
                <Compass className="h-4 w-4" aria-hidden="true" />
                <span>{t("start")}</span>
              </Link>
              <Link
                href={`/${locale}/auth`}
                onClick={() => setDrawerOpen(false)}
                className="flex min-h-12 items-center gap-2.5 rounded-xl bg-primary px-3 text-sm font-semibold text-primary-fg sm:hidden"
              >
                <UserCheck className="h-4 w-4" aria-hidden="true" />
                <span>{t("signIn")}</span>
              </Link>
            </div>
          </div>
        )}
      </header>

      <main id="main-content" className="flex-1 pb-20 md:pb-8">
        {children}
      </main>

      {/* Mobile thumb-zone bottom navigation */}
      <nav
        aria-label="Mobile navigation"
        className="fixed bottom-0 left-0 right-0 z-40 grid grid-cols-5 border-t border-border bg-surface/95 backdrop-blur md:hidden"
      >
        {navItems.map((item) => {
          const Icon = item.icon;
          const active = pathname.startsWith(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "flex min-h-14 flex-col items-center justify-center gap-0.5 text-[11px] font-medium",
                active ? "text-primary" : "text-muted"
              )}
            >
              <Icon className="h-5 w-5" aria-hidden="true" />
              <span>{item.label}</span>
            </Link>
          );
        })}
        <button
          type="button"
          onClick={() => setDrawerOpen(!drawerOpen)}
          className="flex min-h-14 flex-col items-center justify-center gap-0.5 text-[11px] font-medium text-muted"
        >
          <Menu className="h-5 w-5" aria-hidden="true" />
          <span>{t("menu")}</span>
        </button>
      </nav>
    </div>
  );
}

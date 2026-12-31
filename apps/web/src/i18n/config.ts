/**
 * Config-driven language registry.
 * Adding a new language requires only:
 * 1. Adding an entry to LANGUAGES below
 * 2. Creating frontend/messages/<code>.json
 * 3. Adding a matching row in backend/app/db/seed.py
 */
export interface LanguageConfig {
  code: string;
  nativeName: string;
  englishName: string;
  script: string;
  speechLocale: string;
  rtl?: boolean;
  enabled: boolean;
}

export const LANGUAGES: readonly LanguageConfig[] = [
  { code: "en", nativeName: "English", englishName: "English", script: "Latin", speechLocale: "en-IN", enabled: true },
  { code: "hi", nativeName: "हिन्दी", englishName: "Hindi", script: "Devanagari", speechLocale: "hi-IN", enabled: true },
  { code: "ta", nativeName: "தமிழ்", englishName: "Tamil", script: "Tamil", speechLocale: "ta-IN", enabled: true },
  { code: "te", nativeName: "తెలుగు", englishName: "Telugu", script: "Telugu", speechLocale: "te-IN", enabled: true },
  { code: "bn", nativeName: "বাংলা", englishName: "Bengali", script: "Bengali", speechLocale: "bn-IN", enabled: true },
  { code: "mr", nativeName: "मराठी", englishName: "Marathi", script: "Devanagari", speechLocale: "mr-IN", enabled: true },
] as const;

export const LOCALES = LANGUAGES.filter((l) => l.enabled).map((l) => l.code);
export type Locale = (typeof LOCALES)[number];
export const DEFAULT_LOCALE: Locale = "en";

export function getLanguageConfig(code: string): LanguageConfig {
  return LANGUAGES.find((l) => l.code === code) ?? LANGUAGES[0];
}

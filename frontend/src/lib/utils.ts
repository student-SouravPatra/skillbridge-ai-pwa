import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function getLocalizedText(
  map: Record<string, string> | undefined | null,
  locale: string,
  fallback = ""
): string {
  if (!map) return fallback;
  return map[locale] || map.en || Object.values(map)[0] || fallback;
}

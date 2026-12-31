"use client";

import Dexie, { type Table } from "dexie";
import { apiFetch } from "./api";

export interface OfflinePackRecord {
  slug: string;
  skill_id: string;
  skill_slug: string;
  mode: string;
  title_i18n: Record<string, string>;
  size_bytes: number;
  lesson_count: number;
  audio_format: string;
  downloaded_at: string;
}

export interface OfflineLessonRecord {
  id: string;
  slug: string;
  skill_id: string;
  pack_slug: string;
  mode: string;
  order_index: number;
  duration_minutes: number;
  content_i18n: Record<string, Record<string, unknown>>;
  audio_urls: Record<string, string>;
}

export interface OfflineQuizRecord {
  id: string;
  lesson_id: string;
  skill_id: string;
  question_i18n: Record<string, string>;
  options_i18n: Record<string, string[]>;
  correct_index: number;
  explanation_i18n: Record<string, string>;
}

export interface OutboxAttemptRecord {
  client_id: string;
  quiz_id: string | null;
  lesson_id: string | null;
  skill_id: string;
  selected_index: number;
  mode_at_attempt: string;
  completed_task: boolean;
  created_at: string;
}

export interface OutboxLessonRecord {
  lesson_id: string;
  completed_at: string;
}

export interface LocalProfileFieldRecord {
  field: string;
  value: unknown;
  ts: string;
}

class SkillBridgeDB extends Dexie {
  lessonPacks!: Table<OfflinePackRecord, string>;
  lessons!: Table<OfflineLessonRecord, string>;
  quizzes!: Table<OfflineQuizRecord, string>;
  attemptsOutbox!: Table<OutboxAttemptRecord, string>;
  completedLessonsOutbox!: Table<OutboxLessonRecord, string>;
  profileFields!: Table<LocalProfileFieldRecord, string>;

  constructor() {
    super("skillbridge_offline_v1");
    this.version(1).stores({
      lessonPacks: "slug, skill_id, mode",
      lessons: "id, slug, skill_id, pack_slug, mode",
      quizzes: "id, lesson_id, skill_id",
      attemptsOutbox: "client_id, skill_id, created_at",
      completedLessonsOutbox: "lesson_id",
      profileFields: "field",
    });
  }
}

let dbInstance: SkillBridgeDB | null = null;

export function getOfflineDB(): SkillBridgeDB | null {
  if (typeof window === "undefined") return null;
  if (!dbInstance) {
    dbInstance = new SkillBridgeDB();
  }
  return dbInstance;
}

export async function savePackOffline(packSlug: string): Promise<OfflinePackRecord> {
  const bundle = await apiFetch<{
    pack: {
      slug: string;
      skill_id: string;
      skill_slug: string;
      mode: string;
      title_i18n: Record<string, string>;
      size_bytes: number;
      audio_format: string;
      downloaded_at: string;
    };
    lessons: Omit<OfflineLessonRecord, "pack_slug">[];
    quizzes: OfflineQuizRecord[];
  }>(`/api/v1/lessons/packs/${packSlug}/download`);

  const db = getOfflineDB();
  const packRecord: OfflinePackRecord = {
    ...bundle.pack,
    lesson_count: bundle.lessons.length,
  };

  if (db) {
    await db.transaction("rw", db.lessonPacks, db.lessons, db.quizzes, async () => {
      await db.lessonPacks.put(packRecord);
      for (const l of bundle.lessons) {
        await db.lessons.put({ ...l, pack_slug: packSlug });
      }
      for (const q of bundle.quizzes) {
        await db.quizzes.put(q);
      }
    });
  }

  // Tell service worker to cache the pack URL as well
  if ("serviceWorker" in navigator && navigator.serviceWorker.controller) {
    navigator.serviceWorker.controller.postMessage({
      type: "CACHE_PACK_URLS",
      urls: [`/api/v1/lessons/packs/${packSlug}/download`],
    });
  }

  return packRecord;
}

export async function queueOfflineAttempt(attempt: Omit<OutboxAttemptRecord, "created_at">): Promise<void> {
  const db = getOfflineDB();
  if (!db) return;
  await db.attemptsOutbox.put({
    ...attempt,
    created_at: new Date().toISOString(),
  });
}

export async function queueCompletedLesson(lessonId: string): Promise<void> {
  const db = getOfflineDB();
  if (!db) return;
  await db.completedLessonsOutbox.put({
    lesson_id: lessonId,
    completed_at: new Date().toISOString(),
  });
}

export async function getOutboxCount(): Promise<number> {
  const db = getOfflineDB();
  if (!db) return 0;
  const [a, l] = await Promise.all([
    db.attemptsOutbox.count(),
    db.completedLessonsOutbox.count(),
  ]);
  return a + l;
}

export async function flushSyncOutbox(): Promise<{
  applied_attempts: number;
  lessons_added: number;
  pending_after: number;
}> {
  const db = getOfflineDB();
  if (!db) return { applied_attempts: 0, lessons_added: 0, pending_after: 0 };

  const [attempts, lessons, fields] = await Promise.all([
    db.attemptsOutbox.toArray(),
    db.completedLessonsOutbox.toArray(),
    db.profileFields.toArray(),
  ]);

  if (attempts.length === 0 && lessons.length === 0 && fields.length === 0) {
    return { applied_attempts: 0, lessons_added: 0, pending_after: 0 };
  }

  const profileMap: Record<string, { value: unknown; ts: string }> = {};
  for (const f of fields) {
    profileMap[f.field] = { value: f.value, ts: f.ts };
  }

  const res = await apiFetch<{
    applied_attempts: number;
    lessons_added: number;
  }>("/api/v1/sync/push", {
    method: "POST",
    body: JSON.stringify({
      attempts,
      completed_lesson_ids: lessons.map((l) => l.lesson_id),
      profile_fields: profileMap,
    }),
  });

  await db.transaction("rw", db.attemptsOutbox, db.completedLessonsOutbox, db.profileFields, async () => {
    await db.attemptsOutbox.clear();
    await db.completedLessonsOutbox.clear();
    await db.profileFields.clear();
  });

  return {
    applied_attempts: res.applied_attempts || 0,
    lessons_added: res.lessons_added || 0,
    pending_after: 0,
  };
}

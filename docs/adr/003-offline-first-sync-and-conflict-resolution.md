# ADR-003: Offline-First Storage & Per-Field LWW Conflict Resolution

- **Status**: Accepted
- **Date**: 2026-12-31

## Context
Rural and low-income learners frequently lose mobile signal mid-lesson or switch devices (shared family phones). Naive full-record overwrites destroy offline quiz attempts or settings changed elsewhere.

## Decision
- Cache app shell, icons, and downloadable lesson packs using a clean versioned Workbox-compatible service worker (`apps/web/public/sw.js`).
- Persist downloaded packs, lessons, quizzes, and mutation outboxes in **Dexie IndexedDB** (`apps/web/src/lib/db.ts`).
- Resolve sync conflicts on `POST /api/v1/sync/push` by data type:
  - **Quiz attempts**: Append-only, idempotent via unique `client_id`.
  - **Completed lessons**: Set union merge.
  - **Profile / a11y settings**: **Per-field Last-Write-Wins (LWW)** tracked via `profiles.version_map`.
  - **Mastery (`p_known`)**: Server deterministically updates/recomputes BKT state from merged events.

## Consequences
- **Positive**: Zero data loss during flaky reconnects; retrying a sync request never double-counts quiz attempts; concurrent edits to unrelated profile fields both survive.
- **Negative**: Relies on client clocks for LWW tie-breaking on profile preferences (acceptable for non-financial settings).

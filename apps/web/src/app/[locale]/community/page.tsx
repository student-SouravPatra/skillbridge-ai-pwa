"use client";

import React, { useEffect, useState } from "react";
import { Flag, MessageCircle, Repeat, Send, Users } from "lucide-react";
import { apiFetch, getAccessToken } from "@/lib/api";
import { cn } from "@/lib/utils";

interface GroupItem {
  id: string;
  name: string;
  description: string;
  language_code: string;
  city: string;
  is_skill_swap: boolean;
  member_count: number;
}

interface MsgItem {
  id: string;
  sender_name: string;
  body: string;
  created_at: string;
}

export default function CommunityPage() {
  const [groups, setGroups] = useState<GroupItem[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [messages, setMessages] = useState<MsgItem[]>([]);
  const [draft, setDraft] = useState("");
  const [status, setStatus] = useState("");
  const [swapOnly, setSwapOnly] = useState(false);

  useEffect(() => {
    apiFetch<{ items: GroupItem[] }>(`/api/v1/community/groups?skill_swap_only=${swapOnly}`)
      .then((res) => {
        setGroups(res.items);
        if (res.items[0] && !selectedId) setSelectedId(res.items[0].id);
      })
      .catch(() => null);
  }, [swapOnly, selectedId]);

  useEffect(() => {
    if (!selectedId) return;
    apiFetch<{ items: MsgItem[] }>(`/api/v1/community/groups/${selectedId}/messages`)
      .then((res) => setMessages(res.items))
      .catch(() => null);
  }, [selectedId]);

  async function postMessage(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedId || !draft.trim()) return;
    if (!getAccessToken()) {
      setStatus("Sign in to post in community study groups.");
      return;
    }
    const res = await apiFetch<{ status: string }>(`/api/v1/community/groups/${selectedId}/messages`, {
      method: "POST",
      body: JSON.stringify({ body: draft }),
    });
    setDraft("");
    setStatus(
      res.status === "held_for_moderation"
        ? "Message held by automated safety filter for moderator review."
        : "Message posted!"
    );
    const refreshed = await apiFetch<{ items: MsgItem[] }>(`/api/v1/community/groups/${selectedId}/messages`);
    setMessages(refreshed.items);
  }

  async function reportMsg(msgId: string) {
    if (!getAccessToken()) {
      setStatus("Sign in to report harmful content.");
      return;
    }
    await apiFetch("/api/v1/community/report", {
      method: "POST",
      body: JSON.stringify({ target_type: "message", target_id: msgId, reason: "Flagged by community member for review." }),
    });
    setStatus("Thank you — report sent to human moderators.");
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-6 sm:py-8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-fg sm:text-3xl">Community & Skill Swap</h1>
          <p className="text-sm text-muted">Moderated study groups, mentor Q&A, and peer-to-peer skill swaps.</p>
        </div>
        <button
          type="button"
          onClick={() => setSwapOnly(!swapOnly)}
          className={cn(
            "inline-flex min-h-11 items-center gap-2 rounded-xl border px-4 text-sm font-semibold",
            swapOnly ? "border-accent bg-accent text-accent-fg" : "border-border bg-surface text-fg"
          )}
        >
          <Repeat className="h-4 w-4" /> Skill Swap Circles
        </button>
      </div>

      {status && <p role="status" className="rounded-xl bg-primary/10 px-4 py-2 text-sm text-primary">{status}</p>}

      <div className="grid gap-5 lg:grid-cols-12">
        <div className="space-y-3 lg:col-span-5">
          {groups.map((g) => (
            <button
              key={g.id}
              type="button"
              onClick={() => setSelectedId(g.id)}
              className={cn(
                "w-full rounded-2xl border p-4 text-left transition-all",
                selectedId === g.id ? "border-primary bg-primary/10" : "border-border bg-surface hover:bg-surface-alt"
              )}
            >
              <div className="flex items-center justify-between gap-2">
                <h2 className="font-bold text-fg">{g.name}</h2>
                {g.is_skill_swap && (
                  <span className="rounded-full bg-accent/15 px-2 py-0.5 text-[11px] font-bold text-accent">
                    Skill Swap
                  </span>
                )}
              </div>
              <p className="mt-1 text-xs text-muted">{g.description}</p>
              <p className="mt-2 flex items-center gap-2 text-xs text-muted">
                <Users className="h-3.5 w-3.5" /> {g.member_count} members • {g.city || "India"} • {g.language_code.toUpperCase()}
              </p>
            </button>
          ))}
        </div>

        <section className="flex min-h-[380px] flex-col justify-between rounded-3xl border border-border bg-surface p-5 lg:col-span-7">
          <div className="space-y-3 overflow-y-auto">
            <h2 className="flex items-center gap-2 border-b border-border pb-3 text-base font-bold">
              <MessageCircle className="h-5 w-5 text-primary" /> Group Q&A
            </h2>
            {messages.length === 0 ? (
              <p className="py-10 text-center text-sm text-muted">No messages yet. Say hello or ask a mentor question!</p>
            ) : (
              messages.map((m) => (
                <div key={m.id} className="rounded-2xl border border-border bg-bg p-3.5 text-sm">
                  <div className="mb-1 flex items-center justify-between gap-2">
                    <span className="font-semibold text-primary">{m.sender_name}</span>
                    <button type="button" onClick={() => reportMsg(m.id)} aria-label="Report message" className="text-muted hover:text-danger">
                      <Flag className="h-3.5 w-3.5" />
                    </button>
                  </div>
                  <p className="text-fg">{m.body}</p>
                </div>
              ))
            )}
          </div>

          <form onSubmit={postMessage} className="mt-4 flex gap-2 border-t border-border pt-3">
            <input
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              placeholder="Write a helpful question or tip..."
              className="min-h-11 flex-1 rounded-xl border border-border bg-bg px-3 text-sm"
            />
            <button type="submit" className="inline-flex min-h-11 items-center gap-1.5 rounded-xl bg-primary px-4 text-sm font-semibold text-primary-fg">
              <Send className="h-4 w-4" /> Post
            </button>
          </form>
        </section>
      </div>
    </div>
  );
}

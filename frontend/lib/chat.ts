// The shape of a chat, and the calls to the backend.
import type { Lang } from "./words";

export type Urgency = "now" | "soon" | "routine" | "none" | "unknown";
export type Source = { text: string; document: string; page: string };
export type Reply = { reply_id?: string; urgency: Urgency; answer: string; sources: Source[] };
export type Turn = { question: string; spoken?: boolean; hearing?: boolean; reply: Reply | "waiting" | "failed" };
export type Chat = { id: string; turns: Turn[]; translate?: boolean }; // translate: she switched language after this chat began

/** A random id for this browser, so that only it can open its saved chats. */
function owner(): string {
  try {
    let id = localStorage.getItem("mama-guide-owner");
    if (!id) localStorage.setItem("mama-guide-owner", (id = crypto.randomUUID()));
    return id;
  } catch {
    return ""; // private browsing: nothing is saved
  }
}

export async function loadChats(): Promise<Chat[]> {
  try {
    const response = await fetch("/api/chats", { headers: { "X-Owner": owner() }, signal: AbortSignal.timeout(15_000) });
    return response.ok ? (await response.json()).chats : [];
  } catch {
    return [];
  }
}

export async function askAgent(chatId: string, message: string, spoken = false): Promise<Reply | "failed"> {
  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Owner": owner() },
      body: JSON.stringify({ chat_id: chatId, message, spoken }),
      signal: AbortSignal.timeout(45_000),
    });
    return response.ok ? await response.json() : "failed";
  } catch {
    return "failed"; // the screen then shows the fixed safety message
  }
}

export type Heard = { text: string; urgent: boolean };

/** Send her recording to be turned into text. */
export async function listenTo(recording: Blob): Promise<Heard | "failed"> {
  try {
    const response = await fetch("/api/listen", {
      method: "POST",
      headers: { "Content-Type": recording.type },
      body: recording,
      signal: AbortSignal.timeout(45_000),
    });
    return response.ok ? await response.json() : "failed";
  } catch {
    return "failed";
  }
}

/** The spoken version of one of our answers, or null if voice is not available. */
export async function fetchSpeech(chatId: string, replyId: string): Promise<Blob | null> {
  try {
    const response = await fetch("/api/speak", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Owner": owner() },
      body: JSON.stringify({ chat_id: chatId, reply_id: replyId }),
      signal: AbortSignal.timeout(30_000),
    });
    return response.ok ? await response.blob() : null;
  } catch {
    return null;
  }
}

/** The texts in the other language, in the same order, or null if it did not work. */
export async function translateTexts(chatId: string, texts: string[], to: Lang): Promise<string[] | null> {
  try {
    const response = await fetch("/api/translate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ chat_id: chatId, texts, to }),
      signal: AbortSignal.timeout(45_000),
    });
    return response.ok ? (await response.json()).texts : null;
  } catch {
    return null;
  }
}

export function deleteChats(chats: Chat[]) {
  for (const chat of chats) fetch(`/api/chat/${chat.id}`, { method: "DELETE", headers: { "X-Owner": owner() } }).catch(() => {});
  fetch("/api/chats", { method: "DELETE", headers: { "X-Owner": owner() } }).catch(() => {}); // saved ones too
}

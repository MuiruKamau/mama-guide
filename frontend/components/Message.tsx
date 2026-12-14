"use client";
import { useState } from "react";

import type { Reply, Turn } from "@/lib/chat";
import type { Lang, Words } from "@/lib/words";
import { Answer } from "./Answer";

type Show = (chatId: string, text: string) => string;
type Props = { chatId: string; turn: Turn; lang: Lang; words: Words; show: Show };

/** Only the words change. The urgency, and so the red panel, always comes from the original answer. */
function translateReply(reply: Reply, chatId: string, lang: Lang, show: Show): Reply {
  const answer = show(chatId, reply.answer);
  return {
    ...reply,
    answer,
    reply_id: answer === reply.answer ? reply.reply_id : `${reply.reply_id}-${lang}`, // Listen reads what is shown
    sources: reply.sources.map((source) => ({ ...source, text: show(chatId, source.text) })),
  };
}

/** Her question and our answer, translated if we have a translation, with a way back to the original. */
export function Message({ chatId, turn, lang, words, show }: Props) {
  const [original, setOriginal] = useState(false);

  const translated: Turn = {
    ...turn,
    question: show(chatId, turn.question),
    reply: typeof turn.reply === "string" ? turn.reply : translateReply(turn.reply, chatId, lang, show),
  };
  const changed = JSON.stringify(translated) !== JSON.stringify(turn);
  const { question, spoken, hearing, reply } = original ? turn : translated;

  return (
    <div>
      <div className="mine">{spoken && !hearing && <small>{words.heard}</small>}{question}</div>
      <Answer chatId={chatId} reply={reply} words={words} />
      {changed && (
        <p className="translated">
          {!original && <>{words.translated} · </>}
          <button type="button" onClick={() => setOriginal(!original)}>{original ? words.showTranslation : words.showOriginal}</button>
        </p>
      )}
    </div>
  );
}

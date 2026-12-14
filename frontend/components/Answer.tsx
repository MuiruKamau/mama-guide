"use client";
import { useState } from "react";

import type { Reply, Turn } from "@/lib/chat";
import type { Words } from "@/lib/words";
import { Icon } from "./Icon";
import { Listen } from "./Listen";

/** One answer: waiting, a danger sign in red, or ordinary advice with a label. */
export function Answer({ chatId, reply, words }: { chatId: string; reply: Turn["reply"]; words: Words }) {
  const [showSources, setShowSources] = useState(false);

  if (reply === "waiting") {
    return (
      <div className="wait">
        <i /><i /><i />
        <span>{words.checking}</span>
      </div>
    );
  }

  const { urgency, answer, sources, reply_id }: Reply =
    reply === "failed" ? { urgency: "unknown", answer: words.systemError, sources: [] } : reply;
  // The answer is shown as plain text, so nothing the model writes can run as code.
  const paragraphs = answer.split(/\n+/).map((line, n) => <p key={n}>{line}</p>);

  return (
    <article className="reply">
      {urgency === "now" ? (
        <div className="urgent">
          <h3><Icon name="alert" />{words.now}</h3>
          {paragraphs}
        </div>
      ) : (
        <>
          {urgency !== "unknown" && <div className={`tag ${urgency}`}>{words[urgency]}</div>}
          {paragraphs}
        </>
      )}
      <div className="acts">
        <Listen key={answer} chatId={chatId} replyId={reply_id} text={answer} words={words} />
        {sources.length > 0 && (
          <button type="button" aria-expanded={showSources} onClick={() => setShowSources(!showSources)}>
            <Icon name="book" />{words.sources}
          </button>
        )}
      </div>
      {showSources && (
        <ul className="sources">
          {sources.map((source) => (
            <li key={source.text}>
              {source.text}
              <span>{source.document}, {words.page} {source.page}</span>
            </li>
          ))}
        </ul>
      )}
    </article>
  );
}

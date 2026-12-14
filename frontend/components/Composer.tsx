"use client";
import { useEffect, useRef, useState } from "react";

import type { Words } from "@/lib/words";
import { Icon } from "./Icon";
import { Recorder } from "./Recorder";

/** The message box. `busy` stops a second message while she waits for an answer. */
type Props = { words: Words; busy: boolean; onSend: (text: string) => void; onVoice: (recording: Blob, preview: string) => void };

export function Composer({ words, busy, onSend, onVoice }: Props) {
  const [text, setText] = useState("");
  const [voice, setVoice] = useState(false);
  const box = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    if (!box.current) return;
    box.current.style.height = "auto";
    box.current.style.height = `${box.current.scrollHeight}px`; // grow with the message
  }, [text, voice]);

  function send() {
    if (busy || !text.trim()) return;
    onSend(text.trim());
    setText("");
  }

  if (voice) {
    return (
      <Recorder
        words={words}
        onSend={(recording, preview) => { setVoice(false); onVoice(recording, preview); }}
        onType={() => setVoice(false)}
      />
    );
  }
  return (
    <form className="box" onSubmit={(event) => { event.preventDefault(); send(); }}>
      <textarea
        ref={box} rows={1} maxLength={1000} value={text} placeholder={words.type} aria-label={words.type}
        onChange={(event) => setText(event.target.value)}
        onKeyDown={(event) => {
          if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
            event.preventDefault();
            send();
          }
        }}
      />
      <button className="icon-btn" type="button" aria-label={words.speak} disabled={busy} onClick={() => setVoice(true)}><Icon name="mic" /></button>
      <button className="icon-btn send" aria-label={words.send} disabled={busy || !text.trim()}><Icon name="up" /></button>
    </form>
  );
}

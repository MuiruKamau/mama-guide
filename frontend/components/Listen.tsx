"use client";
import { useEffect, useRef, useState } from "react";

import { fetchSpeech } from "@/lib/chat";
import { languageOf, type Words } from "@/lib/words";
import { Icon } from "./Icon";

// Only one answer is read aloud at a time, so a new one stops the last.
let stopCurrent = () => {};

type Props = { chatId: string; replyId?: string; text: string; words: Words };

export function Listen({ chatId, replyId, text, words }: Props) {
  const [stage, setStage] = useState<"idle" | "loading" | "playing">("idle");
  const stopMine = useRef(() => {});
  useEffect(() => () => stopMine.current(), []); // stop when she leaves the chat

  async function play() {
    stopCurrent();
    let stopped = false;
    let audio: HTMLAudioElement | undefined;
    let address = "";
    const stop = () => {
      if (stopped) return;
      stopped = true;
      audio?.pause();
      URL.revokeObjectURL(address);
      speechSynthesis.cancel();
      setStage("idle");
    };
    stopCurrent = stopMine.current = stop;
    setStage("loading");

    const sound = replyId ? await fetchSpeech(chatId, replyId) : null;
    if (stopped) return;
    setStage("playing");
    if (sound) {
      address = URL.createObjectURL(sound);
      audio = new Audio(address);
      audio.onended = stop;
      try {
        return await audio.play();
      } catch {
        if (stopped) return;
      }
    }
    // Our voice is not available: use the one built into her phone.
    const speech = new SpeechSynthesisUtterance(text);
    speech.lang = languageOf(text) === "sw" ? "sw-KE" : "en-KE";
    speech.onend = speech.onerror = stop;
    speechSynthesis.speak(speech);
  }

  return (
    <button type="button" onClick={stage === "idle" ? play : () => stopMine.current()}>
      <Icon name="sound" />
      {stage === "idle" ? words.listen : stage === "loading" ? words.gettingSound : words.stop}
    </button>
  );
}

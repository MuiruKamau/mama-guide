"use client";
import { useEffect, useRef, useState } from "react";

import { previewSpeech } from "@/lib/preview";
import type { Words } from "@/lib/words";

const LIMIT = 60_000; // one minute
const TYPES = ["audio/webm;codecs=opus", "audio/mp4", "audio/ogg;codecs=opus"]; // phones differ

type Stage = { name: "asking" | "recording" } | { name: "problem"; problem: "denied" | "noMic" };

type Props = { words: Words; onSend: (recording: Blob, preview: string) => void; onType: () => void };

/** Record until she presses Send. The recording goes straight to the chat. */
export function Recorder({ words, onSend, onType }: Props) {
  const [stage, setStage] = useState<Stage>({ name: "asking" });
  const [attempt, setAttempt] = useState(1);
  const [quiet, setQuiet] = useState(false); // true when the microphone has picked up nothing
  const recorder = useRef<MediaRecorder | null>(null);
  const bars = useRef<HTMLDivElement>(null);
  const [preview, setPreview] = useState(""); // her words as she speaks
  const latest = useRef("");
  const send = useRef(onSend);
  useEffect(() => { send.current = onSend; });

  useEffect(() => {
    let left = false; // true once she has closed this panel
    let microphone: MediaStream | undefined;
    let timer: ReturnType<typeof setTimeout>;
    let sound: AudioContext | undefined;
    let frame = 0;
    let stopPreview = () => {};
    const release = () => {
      stopPreview();
      cancelAnimationFrame(frame);
      sound?.close();
      sound = undefined;
      microphone?.getTracks().forEach((track) => track.stop());
    };

    /** The bars rise with her voice, so she can see she is being heard. */
    function showLevel(stream: MediaStream) {
      sound = new AudioContext();
      sound.resume();
      const meter = sound.createAnalyser();
      meter.fftSize = 512;
      sound.createMediaStreamSource(stream).connect(meter);
      const wave = new Uint8Array(meter.fftSize);
      const started = performance.now();
      let heard = false;
      const draw = () => {
        meter.getByteTimeDomainData(wave);
        const level = Math.min(1, Math.max(...wave.map((value) => Math.abs(value - 128))) / 40);
        heard ||= level > 0.15;
        setQuiet(!heard && performance.now() - started > 3000);
        bars.current?.childNodes.forEach((bar, n) => {
          (bar as HTMLElement).style.transform = `scaleY(${0.15 + level * (n % 2 ? 0.6 : 0.85)})`;
        });
        frame = requestAnimationFrame(draw);
      };
      draw();
    }

    async function record() {
      setStage({ name: "asking" });
      setQuiet(false);
      setPreview("");
      latest.current = "";
      try {
        microphone = await navigator.mediaDevices.getUserMedia({ audio: true });
      } catch (error) {
        const denied = error instanceof DOMException && error.name === "NotAllowedError";
        if (!left) setStage({ name: "problem", problem: denied ? "denied" : "noMic" });
        return;
      }
      if (left) return release();

      const pieces: Blob[] = [];
      const machine = new MediaRecorder(microphone, { mimeType: TYPES.find((type) => MediaRecorder.isTypeSupported(type)) });
      machine.ondataavailable = (event) => pieces.push(event.data);
      machine.onstop = () => {
        clearTimeout(timer);
        release();
        if (!left) send.current(new Blob(pieces, { type: machine.mimeType }), latest.current);
      };
      machine.start();
      recorder.current = machine;
      timer = setTimeout(() => machine.state === "recording" && machine.stop(), LIMIT);
      setStage({ name: "recording" });
      showLevel(microphone);
      stopPreview = previewSpeech((text) => setPreview((latest.current = text)));
    }

    record();
    return () => {
      left = true;
      clearTimeout(timer);
      release();
    };
  }, [attempt]);

  return (
    <>
    {stage.name === "recording" && preview && <div className="mine">{preview}</div>}
    <div className="voice" role="status">
      {stage.name === "asking" && <p>{words.allowMic}</p>}
      {stage.name === "recording" && (
        <>
          <div className="bars" ref={bars} aria-hidden="true">{Array.from({ length: 9 }, (_, n) => <i key={n} />)}</div>
          <p>{quiet ? words.quiet : words.listening}</p>
        </>
      )}
      {stage.name === "problem" && <p>{words[stage.problem]}</p>}

      <button className="btn" type="button" onClick={onType}>{words.typeInstead}</button>
      {stage.name === "recording" && <button className="btn main" type="button" onClick={() => recorder.current?.stop()}>{words.send}</button>}
      {stage.name === "problem" && <button className="btn main" type="button" onClick={() => setAttempt(attempt + 1)}>{words.tryAgain}</button>}
    </div>
    </>
  );
}

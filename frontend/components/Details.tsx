"use client";
import { useEffect, useRef, useState } from "react";

import type { Words } from "@/lib/words";

type Props = {
  words: Words;
  name: string;
  due: string;
  onSave: (name: string, due: string) => void;
  onForget: () => void;
  onClose: () => void;
};

/** Her name and due date. Both are optional. */
export function Details({ words, onSave, onForget, onClose, ...saved }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [name, setName] = useState(saved.name);
  const [due, setDue] = useState(saved.due);

  useEffect(() => {
    if (!dialog.current?.open) dialog.current?.showModal();
  }, []);

  return (
    <dialog ref={dialog} onClose={onClose} aria-labelledby="details-title">
      <form onSubmit={(event) => { event.preventDefault(); onSave(name.trim(), due); }}>
        <h2 id="details-title">{words.myDetails}</h2>
        <p>{words.detailsHelp}</p>
        <p>{words.savedNote}</p>
        <label>{words.name}<input value={name} maxLength={30} autoComplete="off" onChange={(event) => setName(event.target.value)} /></label>
        <label>{words.due}<input type="date" value={due} onChange={(event) => setDue(event.target.value)} /></label>
        <div className="row">
          <button className="btn bad" type="button" onClick={onForget}>{words.forget}</button>
          <button className="btn main">{words.save}</button>
        </div>
      </form>
    </dialog>
  );
}

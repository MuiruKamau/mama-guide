// Words on screen while she is still speaking, using the browser's own speech reader (Chrome, Edge).
// It is only a preview: the message is written down properly after she presses Send.
type Reader = {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  onresult: (event: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void;
  onend: () => void;
  start: () => void;
  abort: () => void;
};

/** Call `show` with what has been heard so far. Returns a function that stops listening. */
export function previewSpeech(show: (text: string) => void): () => void {
  const browser = window as unknown as { SpeechRecognition?: new () => Reader; webkitSpeechRecognition?: new () => Reader };
  const Speech = browser.SpeechRecognition ?? browser.webkitSpeechRecognition;
  // Android phones often allow only one listener, and the recording matters more than the preview.
  if (!Speech || /Android/i.test(navigator.userAgent)) return () => {};

  const reader = new Speech();
  let stopped = false;
  let before = ""; // heard before the browser last paused
  let shown = "";
  reader.lang = document.documentElement.lang === "sw" ? "sw-KE" : "en-KE";
  reader.continuous = true;
  reader.interimResults = true;
  reader.onresult = (event) => {
    shown = [before, ...Array.from(event.results, (result) => result[0].transcript.trim())].join(" ").trim();
    show(shown);
  };
  reader.onend = () => {
    before = shown;
    if (!stopped) try { reader.start(); } catch {} // it pauses after silence
  };
  try { reader.start(); } catch {}
  return () => {
    stopped = true;
    reader.abort();
  };
}

// Every word on the screen, in both languages. The Kiswahili needs checking by a fluent speaker.
export type Lang = "en" | "sw";

const en = {
  newChat: "New chat",
  search: "Search chats",
  recents: "Recents",
  noChats: "Your chats appear here.",
  savedNote: "Your chats are saved online so you can come back to them. Anyone using this browser can read them. Your voice is sent to Google to be written down.",
  note: "Mama Guide gives information, not a diagnosis. In an emergency, go to a health facility.",
  type: "Ask about your pregnancy",
  myDetails: "My details",
  detailsHelp: "Kept on this device only, to greet you and work out your week.",
  name: "What should I call you?",
  due: "When is your baby due?",
  save: "Save",
  forget: "Delete my details and chats",
  addDue: "Add your due date",
  addDueHelp: "See your week and clinic visits",
  week: "Week",
  next: "Next clinic visit: week",
  listen: "Listen",
  sources: "Where this comes from",
  page: "page",
  checking: "Checking trusted health information",
  now: "Go to a health facility now",
  soon: "See a health worker soon",
  routine: "Everyday advice",
  none: "Ask a health worker",
  allowMic: "Please allow the microphone.",
  listening: "Listening. Press Send when you finish.",
  quiet: "I can't hear you yet. Check your microphone.",
  stop: "Stop",
  writing: "Writing down what you said",
  heard: "I heard:",
  typeInstead: "Type instead",
  tryAgain: "Try again",
  denied: "The microphone is blocked. Allow it in your browser settings, or type your question.",
  noMic: "I can't find a microphone. Please type your question.",
  nothingHeard: "I didn't hear anything. Try again, or type your question.",
  voiceFailed: "Voice isn't working right now. Please type your question. If you feel in danger, go to a health facility now.",
  gettingSound: "Getting the sound",
  translating: "Translating...",
  translateFailed: "Some messages could not be translated, so you see the original.",
  translated: "Translated",
  showOriginal: "Show original",
  showTranslation: "Show translation",
  speak: "Speak",
  send: "Send",
  sidebar: "Show or hide chats",
  language: "Language",
  night: "Hello",
  morning: "Good morning",
  afternoon: "Good afternoon",
  evening: "Good evening",
  how: "How are you and the baby today?",
  awake: "Awake late? I'm here to help.",
  // Same text as system_error in backend/knowledge/fixed_replies.json, for when the backend is down.
  systemError:
    "Sorry, I can't answer right now. If you have bleeding, a bad headache, fits, or your baby is moving less, go to a health facility now. Otherwise, please ask a health worker.",
};

const sw: typeof en = {
  newChat: "Mazungumzo mapya",
  search: "Tafuta mazungumzo",
  recents: "Ya hivi karibuni",
  noChats: "Mazungumzo yako yataonekana hapa.",
  savedNote: "Mazungumzo yako yanahifadhiwa mtandaoni ili uweze kuyarudia. Yeyote anayetumia kivinjari hiki anaweza kuyasoma. Sauti yako inatumwa kwa Google ili iandikwe.",
  note: "Mama Guide inatoa taarifa, si utambuzi wa ugonjwa. Kwa dharura, nenda kituo cha afya.",
  type: "Uliza kuhusu ujauzito wako",
  myDetails: "Maelezo yangu",
  detailsHelp: "Yanabaki kwenye kifaa hiki tu, ili kukusalimu na kuhesabu wiki zako.",
  name: "Nikuite nani?",
  due: "Unatarajia kujifungua lini?",
  save: "Hifadhi",
  forget: "Futa maelezo na mazungumzo yangu",
  addDue: "Weka tarehe ya kujifungua",
  addDueHelp: "Uone wiki yako na ziara za kliniki",
  week: "Wiki ya",
  next: "Ziara ijayo ya kliniki: wiki ya",
  listen: "Sikiliza",
  sources: "Taarifa hii imetoka wapi",
  page: "ukurasa",
  checking: "Naangalia taarifa za afya zinazoaminika",
  now: "Nenda kituo cha afya sasa",
  soon: "Muone mhudumu wa afya hivi karibuni",
  routine: "Ushauri wa kila siku",
  none: "Muulize mhudumu wa afya",
  allowMic: "Tafadhali ruhusu maikrofoni.",
  listening: "Nakusikiliza. Bonyeza Tuma ukimaliza.",
  quiet: "Bado sikusikii. Angalia maikrofoni yako.",
  stop: "Simamisha",
  writing: "Naandika ulichosema",
  heard: "Nimesikia:",
  typeInstead: "Andika badala yake",
  tryAgain: "Jaribu tena",
  denied: "Maikrofoni imezuiwa. Iruhusu kwenye mipangilio ya kivinjari, au andika swali lako.",
  noMic: "Sioni maikrofoni. Tafadhali andika swali lako.",
  nothingHeard: "Sikusikia chochote. Jaribu tena, au andika swali lako.",
  voiceFailed: "Sauti haifanyi kazi sasa hivi. Tafadhali andika swali lako. Ukihisi uko hatarini, nenda kituo cha afya sasa.",
  gettingSound: "Naandaa sauti",
  translating: "Inatafsiri...",
  translateFailed: "Baadhi ya ujumbe haukuweza kutafsiriwa, kwa hivyo unaona ule wa awali.",
  translated: "Imetafsiriwa",
  showOriginal: "Onyesha ya awali",
  showTranslation: "Onyesha tafsiri",
  speak: "Ongea",
  send: "Tuma",
  sidebar: "Onyesha au ficha mazungumzo",
  language: "Lugha",
  night: "Habari",
  morning: "Habari za asubuhi",
  afternoon: "Habari za mchana",
  evening: "Habari za jioni",
  how: "Wewe na mtoto mnaendeleaje leo?",
  awake: "Bado uko macho? Niko hapa kukusaidia.",
  systemError:
    "Samahani, siwezi kujibu sasa hivi. Ikiwa unatokwa na damu, una maumivu makali ya kichwa, degedege, au mtoto hachezi kama kawaida, nenda kituo cha afya sasa. La sivyo, tafadhali muulize mhudumu wa afya.",
};

export type Words = typeof en;
export const WORDS: Record<Lang, Words> = { en, sw };

export const SUGGESTIONS: Record<Lang, string[]> = {
  en: [
    "My baby is moving less today",
    "I feel like vomiting in the mornings",
    "When are my clinic visits?",
    "What should I eat?",
    "My feet are swollen",
    "It burns when I pass urine",
  ],
  sw: ["Mtoto hachezi kama kawaida", "Niende kliniki mara ngapi?", "Natokwa na damu kidogo"],
};

const SWAHILI = /\b(ni|na|ya|wa|za|kwa|je|nina|niko|sana|mtoto|mtoi|mimba|damu|kliniki|kituo|nenda)\b/i;
const ENGLISH = /\b(the|is|are|am|i|my|you|your|it|to|and|of|in|for|what|when|how|have|can|should|this|every|during|not|no|with|if|do|eat|feel|from|or|under)\b/i;

/** A quick guess from common words. Sheng counts as Kiswahili. */
export function languageOf(text: string): Lang | "unknown" {
  return SWAHILI.test(text) ? "sw" : ENGLISH.test(text) ? "en" : "unknown";
}

/** The greeting depends on the time on her phone. */
export function greeting(words: Words, hour: number): { hello: string; ask: string } {
  if (hour < 5) return { hello: words.night, ask: words.awake };
  const hello = hour < 12 ? words.morning : hour < 17 ? words.afternoon : words.evening;
  return { hello, ask: words.how };
}

const VISIT_WEEKS = [12, 20, 26, 30, 34, 36, 38, 40]; // Kenya Mother and Child Health Handbook, page 10
const DAY = 24 * 60 * 60 * 1000;

/** Her week of pregnancy from the due date, or null if the date is missing or has passed. */
export function pregnancyWeek(due: string): { week: number; nextVisit: number } | null {
  if (!due) return null;
  const daysLeft = Math.ceil((new Date(`${due}T00:00`).getTime() - Date.now()) / DAY);
  const week = 40 - Math.ceil(daysLeft / 7);
  const nextVisit = VISIT_WEEKS.find((visit) => visit >= week);
  return week >= 1 && daysLeft >= 0 && nextVisit ? { week, nextVisit } : null;
}

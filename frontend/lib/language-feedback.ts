import { LANGUAGES, type Language } from "./types.ts";

// A possible label is a manual shortcut, never an automatic confirmation.
export function languageFeedback(result: {
  language: Language | null;
  needs_manual_selection?: boolean;
}) {
  const match = LANGUAGES.find((item) => item.code === result.language);
  if (!match) {
    return {
      suggestion: null,
      message:
        "I could not reliably identify a supported language. Try another short phrase, or choose your language below.",
    };
  }
  if (result.needs_manual_selection) {
    return {
      suggestion: match.code,
      message: `Possibly ${match.name}. The detector is unsure; confirm only if this is your language, or choose another below.`,
    };
  }
  return { suggestion: match.code, message: null };
}

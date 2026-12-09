// Figma onset helpers. Wording is English; typed text then goes through the
// normal interpretation and the patient's confirmation.
export const ONSET_RANGES: [label: string, sentence: string][] = [
  ["Just now (< 15 mins)", "It just started."],
  ["15 – 60 mins ago", "It started 15 to 60 minutes ago."],
  ["1 – 3 hours ago", "It started 1 to 3 hours ago."],
];

export function rangeFor(minutesAgo: number): string {
  if (minutesAgo < 0) return "In the future";
  if (minutesAgo < 15) return ONSET_RANGES[0][0];
  if (minutesAgo < 60) return ONSET_RANGES[1][0];
  if (minutesAgo < 180) return ONSET_RANGES[2][0];
  return "More than 3 hours ago";
}

export function exactSentence(local: string): string {
  const when = new Date(local);
  return `It started at ${when.toLocaleString("en-SG", { dateStyle: "long", timeStyle: "short" })}.`;
}

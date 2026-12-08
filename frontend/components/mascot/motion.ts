import type { UiState } from "@/lib/types";

export type Motion = {
  speed: number;
  wobble: number;
  glow: number;
  scale: number;
};

const calm = { speed: 0.8, wobble: 0.035, glow: 0.8, scale: 1 };
const thinking = { speed: 2.6, wobble: 0.04, glow: 0.8, scale: 0.92 };
const waiting = { speed: 0.6, wobble: 0.04, glow: 0.7, scale: 0.96 };

export const MOTION: Record<UiState, Motion> = {
  idle: calm,
  confirming: waiting,
  awaiting_answer_confirmation: waiting,
  correcting: waiting,
  manual_input: waiting,
  listening: { speed: 1.6, wobble: 0.05, glow: 1, scale: 1.08 },
  speaking: { speed: 3.2, wobble: 0.07, glow: 1, scale: 1.02 },
  detecting: thinking,
  processing: thinking,
  clarifying: { speed: 1.2, wobble: 0.04, glow: 0.9, scale: 1 },
  retry: { speed: 0.5, wobble: 0.03, glow: 0.45, scale: 0.9 },
  error: { speed: 0.3, wobble: 0.02, glow: 0.3, scale: 0.88 },
  complete: { speed: 0.5, wobble: 0.02, glow: 1, scale: 1.05 },
};

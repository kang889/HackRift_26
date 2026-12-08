// Drawn over both the 3D and the 2D orb, so the expression survives the fallback.
import type { UiState } from "@/lib/types";

type Mood =
  "warm" | "attentive" | "talking" | "thinking" | "curious" | "sorry" | "happy";

const MOOD: Record<UiState, Mood> = {
  idle: "warm",
  confirming: "warm",
  awaiting_answer_confirmation: "warm",
  correcting: "warm",
  manual_input: "warm",
  listening: "attentive",
  speaking: "talking",
  detecting: "thinking",
  processing: "thinking",
  clarifying: "curious",
  retry: "sorry",
  error: "sorry",
  complete: "happy",
};

const INK = "#0b1430";

const MOUTH: Record<Mood, string> = {
  warm: "M41 63 Q50 71 59 63",
  attentive: "M43 63 Q50 69 57 63",
  talking: "",
  thinking: "M45 66 Q50 64 55 66",
  curious: "M44 65 Q51 69 58 63",
  sorry: "M43 67 Q50 63 57 67",
  happy: "M39 61 Q50 77 61 61",
};

const BROWS: Partial<Record<Mood, [string, string]>> = {
  curious: ["M31 38 Q37 36 43 39", "M57 35 Q63 31 69 34"],
  sorry: ["M31 40 Q38 38 43 34", "M57 34 Q62 38 69 40"],
};

function Eye({ x, mood }: { x: number; mood: Mood }) {
  if (mood === "happy") {
    return (
      <path
        d={`M${x - 6} 52 Q${x} 43 ${x + 6} 52`}
        fill="none"
        stroke={INK}
        strokeWidth="3.5"
        strokeLinecap="round"
      />
    );
  }
  const big = mood === "attentive" ? 1.15 : 1;
  const lift = mood === "thinking" ? -3 : 0;
  return (
    <g className="eye">
      <ellipse cx={x} cy={50 + lift} rx={6 * big} ry={8 * big} fill={INK} />
      <circle cx={x + 2} cy={46.5 + lift} r={2.4 * big} fill="#fff" />
      <circle cx={x - 2} cy={53 + lift} r={1.1} fill="#fff" />
    </g>
  );
}

export function Face({ state }: { state: UiState }) {
  const mood = MOOD[state];
  return (
    <svg className="face" viewBox="0 0 100 100" data-mood={mood}>
      <Eye x={37} mood={mood} />
      <Eye x={63} mood={mood} />
      {BROWS[mood]?.map((d) => (
        <path
          key={d}
          d={d}
          fill="none"
          stroke={INK}
          strokeWidth="2.2"
          strokeLinecap="round"
        />
      ))}
      <g fill="#ff9ecb" opacity="0.55">
        <ellipse cx="28" cy="61" rx="6" ry="3.5" />
        <ellipse cx="72" cy="61" rx="6" ry="3.5" />
      </g>
      {mood === "talking" ? (
        <ellipse className="talk" cx="50" cy="66" rx="6" ry="5" fill={INK} />
      ) : (
        <path
          d={MOUTH[mood]}
          fill="none"
          stroke={INK}
          strokeWidth="3"
          strokeLinecap="round"
        />
      )}
    </svg>
  );
}

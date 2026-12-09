// Mirrors BUILD section 7 and backend/app/main.py. Change both together.
export const LANGUAGES = [
  { code: "en", name: "English" },
  { code: "zh", name: "中文" },
  { code: "ms", name: "Bahasa Melayu" },
  { code: "ta", name: "தமிழ்" },
  { code: "bn", name: "বাংলা" },
  { code: "tl", name: "Tagalog" },
  { code: "id", name: "Bahasa Indonesia" },
] as const;

export type Language = (typeof LANGUAGES)[number]["code"];
export type Respondent = "patient" | "helper";
export type PainEntry = {
  regions: string[];
  location_unknown: boolean;
  severity: number | null;
  severity_unknown: boolean;
};

export type UiState =
  | "idle"
  | "detecting"
  | "confirming"
  | "speaking"
  | "listening"
  | "processing"
  | "clarifying"
  | "retry"
  | "complete"
  | "error"
  | "awaiting_answer_confirmation"
  | "correcting"
  | "manual_input";

export type Reply = { text: string; language: Language; prompt_id: string };

export type Question = {
  id: string;
  text: string;
  type: string;
  reply: Reply;
  revision: number;
};

export type Progress = { answered: number; total: number };

export type PendingAnswer = {
  id: string;
  revision: number;
  question_id: string;
  native_transcript: string;
  confirmation_text: string;
  pain_entry?: PainEntry;
};

export type AnswerStatus =
  | "saved"
  | "retry"
  | "clarify"
  | "unresolved"
  | "pending_confirmation"
  | "rejected";

export type AnswerResponse = {
  status: AnswerStatus;
  next_question: Question | null;
  reply: Reply;
  progress: Progress;
  pending_answer: PendingAnswer | null;
  question_revision: number;
};

export type PendingAction =
  "confirm" | "reject" | "unsure" | "skip" | "decline" | "unresolved";
export type QuestionAction = "skip" | "decline" | "unresolved" | "none";

export type SessionView = {
  status: "active" | "complete" | "stopped";
  language: Language | null;
  question: Question | null;
  pending_answer: PendingAnswer | null;
  progress: Progress;
  reply: Reply | null;
  needs_respondent?: boolean;
  respondent?: Respondent | null;
};

// status 0 means the request never got an answer.
export class ApiFailure extends Error {
  status: number;
  constructor(status: number) {
    super(`request_failed_${status}`);
    this.status = status;
  }
}

// Implemented by lib/http.ts (backend) and lib/mock.ts (offline).
export type Api = {
  review(): Promise<import("./review").SessionReview>;
  createSession(intake?: boolean): Promise<Reply | null>;
  detectLanguage(audio: Blob): Promise<{
    language: Language | null;
    needs_manual_selection?: boolean;
    score?: number;
    runner_up_score?: number | null;
    score_margin?: number | null;
  }>;
  confirmLanguage(language: Language): Promise<{ question: Question | null }>;
  selectRespondent(respondent: Respondent): Promise<SessionView>;
  submitPain(revision: number, entry: PainEntry): Promise<AnswerResponse>;
  answer(questionId: string, audio: Blob): Promise<AnswerResponse>;
  // Typed instead of spoken; interpreted the same way, then confirmed.
  answerText(
    questionId: string,
    revision: number,
    nativeText: string,
  ): Promise<AnswerResponse>;
  decide(
    pendingId: string,
    revision: number,
    action: PendingAction,
  ): Promise<AnswerResponse>;
  correct(
    pendingId: string,
    revision: number,
    nativeText: string,
  ): Promise<AnswerResponse>;
  decideQuestion(
    questionId: string,
    revision: number,
    action: QuestionAction,
  ): Promise<AnswerResponse>;
  // Paramedic bedside question, translated for the patient and spoken as a prompt.
  bedside(question: string): Promise<{
    reply: Reply;
    labels: Record<"yes" | "no" | "not_sure", string>;
    machine_translated: boolean;
  }>;
  view(): Promise<SessionView>;
  promptAudio(promptId: string, signal?: AbortSignal): Promise<Blob>;
  stop(): Promise<void>;
};

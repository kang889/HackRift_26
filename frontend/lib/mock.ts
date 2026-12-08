// Demo stand-in for the backend: no audio leaves the browser, nothing is stored.
// Question translations are Fuzzook's unreviewed drafts; English otherwise.
import {
  REVIEW_LABELS,
  type ReviewAnswer,
  type ReviewStatus,
} from "./review.ts";
import type {
  AnswerResponse,
  Api,
  Language,
  PendingAnswer,
  Question,
} from "./types";

const QUESTIONS: {
  id: string;
  text: string;
  clarification?: string;
  drafts?: Partial<Record<Language, string>>;
}[] = [
  {
    id: "chief_complaint",
    text: "What is bothering you the most today?",
    drafts: {
      zh: "您现在最不舒服的是什么？",
      ms: "Apakah yang paling mengganggu anda sekarang?",
      ta: "இப்போது உங்களுக்கு மிகவும் தொந்தரவாக இருப்பது என்ன?",
    },
  },
  {
    id: "medications",
    text: "Are you taking any medication?",
    clarification: "What is the name of the medicine?",
  },
  {
    id: "allergies",
    text: "Are you aware of any allergies?",
    drafts: {
      zh: "您知道自己有什么过敏吗？",
      ms: "Adakah anda tahu jika anda mempunyai sebarang alahan?",
      ta: "உங்களுக்கு ஏதேனும் ஒவ்வாமை இருப்பது தெரியுமா?",
    },
  },
];

export function createMockApi(delayMs = 700): Api {
  let index = 0;
  let revision = 0;
  let pending: PendingAnswer | null = null;
  let clarified = false;
  let language: Language = "en";
  let stopped = false;
  const createdAt = new Date().toISOString();
  const recorded = new Map<string, ReviewAnswer>();

  function reviewAnswer(i: number, status: ReviewStatus): ReviewAnswer {
    const q = QUESTIONS[i];
    const transcript =
      pending?.question_id === q.id && !["skipped", "declined"].includes(status)
        ? pending.native_transcript
        : null;
    return {
      question_id: q.id,
      title: q.id.replaceAll("_", " "),
      question: q.text,
      status,
      fields: [
        {
          name: "answer",
          label: "Demo answer",
          assertion: transcript ? "present" : "insufficient_detail",
          value: transcript,
          evidence: transcript ?? "",
        },
      ],
      transcript,
      english_translation: transcript,
      source_language: language,
      contributor: {
        source: "patient",
        entered_by: "patient",
        relationship: null,
      },
      uncertainty: { explicit: status === "unsure", evidence: "" },
      validation_issues: [],
      decided_at: recorded.has(q.id) ? recorded.get(q.id)!.decided_at : null,
      revision: pending?.question_id === q.id ? pending.revision : null,
      verification: "not_reviewed",
      needs_verification: true,
      helper_accounts: [],
    };
  }

  function remember(status: ReviewStatus) {
    recorded.set(QUESTIONS[index].id, {
      ...reviewAnswer(index, status),
      decided_at: new Date().toISOString(),
    });
  }

  const wait = () => new Promise<void>((done) => setTimeout(done, delayMs));
  const english = (text: string) => ({
    text,
    language: "en" as const,
    prompt_id: "mock",
  });

  function question(): Question | null {
    const q = QUESTIONS[index];
    if (!q) return null;
    const draft = q.drafts?.[language];
    const reply = draft
      ? { text: draft, language, prompt_id: "mock" }
      : english(q.text);
    return {
      id: q.id,
      text: reply.text,
      type: "free_text",
      reply,
      revision,
    };
  }

  function respond(
    status: AnswerResponse["status"],
    text: string,
    advanced = false,
  ): AnswerResponse {
    return {
      status,
      reply: english(text),
      next_question: advanced ? question() : null,
      progress: { answered: index, total: QUESTIONS.length },
      pending_answer: pending,
      question_revision: revision,
    };
  }

  function advance(status: "saved" | "unresolved") {
    index += 1;
    revision += 1;
    pending = null;
    clarified = false;
    return respond(status, QUESTIONS[index]?.text ?? "Thank you.", true);
  }

  function draft(transcript: string) {
    revision += 1;
    pending = {
      id: pending?.id ?? `pending-${index}-${revision}`,
      revision: (pending?.revision ?? 0) + 1,
      question_id: QUESTIONS[index].id,
      native_transcript: transcript,
      confirmation_text: `I understood: “${transcript}” Is that correct?`,
    };
    return respond("pending_confirmation", pending.confirmation_text);
  }

  function requirePending(id: string, rev: number) {
    if (pending?.id !== id || pending.revision !== rev) {
      throw new Error("stale_answer_revision");
    }
  }

  return {
    async createSession() {
      await wait();
    },
    async detectLanguage() {
      await wait();
      return { language: "en" };
    },
    async confirmLanguage(chosen) {
      await wait();
      language = chosen;
      pending = null;
      revision += 1;
      return { question: question()! };
    },
    async answer(questionId) {
      await wait();
      const q = QUESTIONS[index];
      if (q?.id !== questionId) throw new Error("stale_question");
      if (q.clarification && !clarified) {
        clarified = true;
        revision += 1;
        return respond("clarify", q.clarification);
      }
      return draft(`Demo answer, not from your voice (${language}).`);
    },
    async decide(id, rev, action) {
      await wait();
      requirePending(id, rev);
      if (action === "reject") {
        pending = null;
        revision += 1;
        return respond("rejected", "Okay, please answer again.");
      }
      remember(
        action === "confirm"
          ? "patient_confirmed"
          : action === "skip"
            ? "skipped"
            : action === "decline"
              ? "declined"
              : action,
      );
      return advance(
        action === "unsure" || action === "unresolved" ? "unresolved" : "saved",
      );
    },
    async correct(id, rev, nativeText) {
      await wait();
      requirePending(id, rev);
      return draft(nativeText);
    },
    async decideQuestion(questionId, rev, action) {
      await wait();
      if (QUESTIONS[index]?.id !== questionId || rev !== revision) {
        throw new Error("stale_question");
      }
      remember(
        action === "skip"
          ? "skipped"
          : action === "decline"
            ? "declined"
            : "unresolved",
      );
      return advance(action === "unresolved" ? "unresolved" : "saved");
    },
    async view() {
      return {
        status: stopped ? "stopped" : QUESTIONS[index] ? "active" : "complete",
        language,
        question: question(),
        pending_answer: pending,
        progress: { answered: index, total: QUESTIONS.length },
        reply: question()?.reply ?? null,
      };
    },
    async promptAudio() {
      throw new Error("mock_has_no_audio");
    },
    async review() {
      await wait();
      const answers = QUESTIONS.map(
        (q, i) =>
          recorded.get(q.id) ??
          reviewAnswer(
            i,
            pending?.question_id === q.id
              ? "pending_confirmation"
              : clarified && i === index
                ? "incomplete"
                : i === index && revision > 0
                  ? "not_answered"
                  : "not_asked",
          ),
      );
      return {
        session_id: "browser-demo",
        status: stopped ? "stopped" : QUESTIONS[index] ? "active" : "complete",
        language,
        created_at: createdAt,
        completed_at: null,
        survey_version: "browser-demo",
        clinically_reviewed: false,
        answers,
        not_asked: [],
        summary_en:
          "Browser demo only. Answers are simulated; not from your voice.\n" +
          answers
            .map(
              (a) =>
                `${a.question}: ${REVIEW_LABELS[a.status]}${a.transcript ? ` · ${a.transcript}` : ""} [paramedic review pending]`,
            )
            .join("\n"),
      };
    },
    async stop() {
      stopped = true;
    },
  };
}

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
  PainEntry,
  PendingAnswer,
  Question,
  Respondent,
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

export function createMockApi(delayMs = 700) {
  let questions = QUESTIONS;
  let intake = false;
  let respondent: Respondent | null = null;
  let index = 0;
  let revision = 0;
  let pending: PendingAnswer | null = null;
  let clarified = false;
  let language: Language = "en";
  let stopped = false;
  const createdAt = new Date().toISOString();
  const recorded = new Map<string, ReviewAnswer>();

  function reviewAnswer(i: number, status: ReviewStatus): ReviewAnswer {
    const q = questions[i];
    const transcript =
      pending?.question_id === q.id && !["skipped", "declined"].includes(status)
        ? pending.native_transcript
        : null;
    return {
      question_id: q.id,
      title: q.id.replaceAll("_", " "),
      question: q.text,
      status,
      fields: pending?.pain_entry
        ? [
            {
              name: "pain_location",
              label: "Pain location",
              assertion: pending.pain_entry.location_unknown
                ? "unknown"
                : pending.pain_entry.regions.length
                  ? "present"
                  : "absent",
              value:
                pending.pain_entry.regions.join(", ").replaceAll("_", " ") ||
                null,
              evidence: "",
            },
            {
              name: "pain_severity",
              label: "Pain severity",
              assertion: pending.pain_entry.severity_unknown
                ? "unknown"
                : "present",
              value:
                pending.pain_entry.severity === null
                  ? null
                  : `${pending.pain_entry.severity}/10`,
              evidence: "",
            },
          ]
        : [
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
        entered_by: respondent ?? "patient",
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
    recorded.set(questions[index].id, {
      ...reviewAnswer(index, status),
      decided_at: new Date().toISOString(),
    });
  }

  const wait = () => new Promise<void>((done) => setTimeout(done, delayMs));
  const english = (text: string) => ({
    text,
    language: "en" as const,
    prompt_id: `mock-${revision}`,
  });

  function question(): Question | null {
    const q = questions[index];
    if (!q || (intake && !respondent)) return null;
    const draft = q.drafts?.[language];
    const reply = draft
      ? { text: draft, language, prompt_id: "mock" }
      : english(q.text);
    return {
      id: q.id,
      text: reply.text,
      type: q.id === "pain_location_severity" ? "pain_map" : "free_text",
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
      progress: { answered: index, total: questions.length },
      pending_answer: pending,
      question_revision: revision,
    };
  }

  function advance(status: "saved" | "unresolved") {
    index += 1;
    revision += 1;
    pending = null;
    clarified = false;
    return respond(status, questions[index]?.text ?? "Thank you.", true);
  }

  function draft(transcript: string, pain?: PainEntry) {
    revision += 1;
    pending = {
      id: pending?.id ?? `pending-${index}-${revision}`,
      revision: (pending?.revision ?? 0) + 1,
      question_id: questions[index].id,
      native_transcript: transcript,
      confirmation_text: `I understood: “${transcript}” Is that correct?`,
      ...(pain && {
        pain_entry: pain,
        confirmation_text: "Check your selections",
      }),
    };
    return respond("pending_confirmation", pending.confirmation_text);
  }

  function requirePending(id: string, rev: number) {
    if (pending?.id !== id || pending.revision !== rev) {
      throw new Error("stale_answer_revision");
    }
  }

  function view() {
    return {
      status: (stopped
        ? "stopped"
        : questions[index]
          ? "active"
          : "complete") as "stopped" | "active" | "complete",
      language,
      question: question(),
      pending_answer: pending,
      progress: { answered: index, total: questions.length },
      reply:
        question()?.reply ??
        (intake && !respondent ? english("Who is answering?") : null),
      ...(intake && { respondent, needs_respondent: !respondent }),
    };
  }

  return {
    async createSession(useIntake = false) {
      await wait();
      intake = useIntake;
      if (intake)
        questions = [
          QUESTIONS[0],
          { id: "onset", text: "When did this start?" },
          {
            id: "pain_location_severity",
            text: "Where does it hurt, and how severe is the pain?",
          },
          {
            id: "past_medical_history",
            text: "Do you have any existing medical conditions?",
          },
          ...QUESTIONS.slice(1),
        ];
      return intake
        ? english("Welcome to Lantern. Choose your language.")
        : null;
    },
    async detectLanguage() {
      await wait();
      return { language: null, needs_manual_selection: true };
    },
    async confirmLanguage(chosen) {
      await wait();
      language = chosen;
      pending = null;
      revision += 1;
      return { question: question()! };
    },
    async selectRespondent(chosen) {
      await wait();
      respondent = chosen;
      revision += 1;
      return view();
    },
    async submitPain(rev, entry) {
      await wait();
      if (question()?.type !== "pain_map" || revision !== rev || pending)
        throw new Error("stale_question");
      return draft("", entry);
    },
    async answer(questionId, audio) {
      await wait();
      if (!audio.size) throw new Error("empty_audio");
      const q = questions[index];
      if (q?.id !== questionId) throw new Error("stale_question");
      if (q.clarification && !clarified) {
        clarified = true;
        revision += 1;
        return respond("clarify", q.clarification);
      }
      const fictional: Record<string, string> = {
        chief_complaint: "I have a headache.",
        onset: "It started this morning.",
        medications: "I took one tablet of acetaminophen.",
        allergies: "I don’t know of any allergies.",
      };
      return draft(fictional[q.id] ?? "I’m not sure.");
    },
    async answerText(questionId, rev, nativeText) {
      await wait();
      const q = questions[index];
      if (q?.id !== questionId || rev !== revision || pending)
        throw new Error("stale_question");
      if (!nativeText.trim()) throw new Error("empty_answer");
      return draft(nativeText.trim());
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
      if (questions[index]?.id !== questionId || rev !== revision) {
        throw new Error("stale_question");
      }
      if (action === "none") return draft("None reported");
      remember(
        action === "skip"
          ? "skipped"
          : action === "decline"
            ? "declined"
            : "unresolved",
      );
      return advance(action === "unresolved" ? "unresolved" : "saved");
    },
    async bedside(question) {
      await wait();
      return {
        reply: { text: question, language: "en", prompt_id: "mock-bedside" },
        labels: { yes: "Yes", no: "No", not_sure: "Not sure" },
        machine_translated: false,
      };
    },
    async view() {
      return view();
    },
    async promptAudio() {
      throw new Error("mock_has_no_audio");
    },
    async review() {
      await wait();
      const answers = questions.map(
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
        status: stopped ? "stopped" : questions[index] ? "active" : "complete",
        language,
        created_at: createdAt,
        completed_at: null,
        survey_version: "browser-demo",
        clinically_reviewed: false,
        respondent,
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
  } satisfies Api;
}

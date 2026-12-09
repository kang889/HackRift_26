"use client";

import { useEffect, useRef, useState } from "react";
import {
  fieldText,
  needsAttention,
  REVIEW_LABELS,
  type ReviewAnswer,
  type SessionReview,
} from "@/lib/review";
import { LANGUAGES } from "@/lib/types";
import { Mascot } from "./mascot/Mascot";

const time = (value: string) =>
  new Date(value).toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });

export function AnswerCard({
  answer,
  index,
}: {
  answer: ReviewAnswer;
  index: number;
}) {
  const confirmed = answer.status === "patient_confirmed";
  const draft = [
    "pending_confirmation",
    "incomplete",
    "unsure",
    "unresolved",
  ].includes(answer.status);
  return (
    <section
      id={`review-${answer.question_id}`}
      className="review-card scroll-mt-24"
      aria-labelledby={`heading-${answer.question_id}`}
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <span
            className="bg-lavender/10 text-lavender flex size-10 shrink-0 items-center justify-center rounded-2xl text-sm font-bold"
            aria-hidden="true"
          >
            {String(index + 1).padStart(2, "0")}
          </span>
          <h2
            id={`heading-${answer.question_id}`}
            className="text-xl font-bold"
          >
            {answer.title}
          </h2>
        </div>
        <span
          className={`review-badge ${confirmed ? "bg-green/10 text-green" : "bg-amber/10 text-amber"}`}
        >
          {confirmed && answer.contributor.entered_by === "helper"
            ? "Confirmed by helper"
            : REVIEW_LABELS[answer.status]}
        </span>
      </div>
      <p className="text-muted mt-4 text-sm leading-relaxed">
        {answer.question}
      </p>
      {draft && (
        <p className="text-amber mt-4 rounded-xl border border-amber/25 bg-amber/5 px-4 py-3 text-sm">
          Provisional interpretation only. These details have not been accepted
          as confirmed facts.
        </p>
      )}
      {confirmed || draft ? (
        <dl className="mt-5 grid gap-3 sm:grid-cols-2">
          {answer.fields.map((field) => (
            <div
              key={field.name}
              className="bg-navy/60 rounded-2xl border border-white/5 px-4 py-3"
            >
              <dt className="text-muted text-xs font-semibold tracking-wide">
                {field.label}
              </dt>
              <dd
                className={`mt-1.5 whitespace-pre-wrap break-words text-base leading-relaxed ${field.assertion === "insufficient_detail" ? "text-muted" : "text-ink"}`}
              >
                {fieldText(field)}
              </dd>
            </div>
          ))}
        </dl>
      ) : (
        <p className="text-muted mt-5 rounded-2xl border border-dashed border-white/15 p-4 text-sm">
          {answer.status === "declined"
            ? "The patient chose not to share this information."
            : answer.status === "skipped"
              ? "This question was skipped. No negative answer is assumed."
              : "No answer was recorded for this question."}
        </p>
      )}
      {answer.uncertainty.explicit && (
        <p className="text-amber mt-4 text-sm">
          <strong>Patient expressed uncertainty.</strong>{" "}
          {answer.uncertainty.evidence}
        </p>
      )}
      {answer.validation_issues.length > 0 && (
        <div className="text-amber mt-4 text-sm">
          <p className="font-semibold">Checks to resolve</p>
          <ul className="mt-1 list-disc space-y-1 pl-5">
            {answer.validation_issues.map((issue, i) => (
              <li key={i} className="break-words">
                {issue.replaceAll("_", " ").replaceAll(":", ": ")}
              </li>
            ))}
          </ul>
        </div>
      )}
      <div className="text-muted mt-5 flex flex-wrap items-center justify-between gap-2 border-t border-white/10 pt-4 text-xs leading-relaxed">
        <span>
          {answer.contributor.entered_by === "helper"
            ? `Patient answer relayed by helper${answer.contributor.relationship ? ` (${answer.contributor.relationship})` : ""}`
            : "Patient interview"}
          {answer.decided_at ? ` · ${time(answer.decided_at)}` : ""}
        </span>
        <span
          className={
            answer.verification === "verified" ? "text-teal" : "text-amber"
          }
        >
          {answer.verification === "verified"
            ? "Paramedic verified"
            : answer.verification === "needs_correction"
              ? "Paramedic requested correction"
              : "Paramedic review pending"}
        </span>
      </div>
      {(answer.transcript ||
        answer.english_translation ||
        answer.fields.some((f) => f.evidence) ||
        answer.helper_accounts.length > 0) && (
        <details className="review-source mt-4 rounded-xl border border-white/10">
          <summary className="text-muted min-h-14 cursor-pointer px-4 py-4 text-sm font-semibold">
            Original words & supporting evidence
          </summary>
          <div className="space-y-4 border-t border-white/10 p-4 text-sm leading-relaxed">
            {answer.transcript && (
              <div>
                <p className="text-muted text-xs">Original transcript</p>
                <p
                  className="mt-1 whitespace-pre-wrap break-words"
                  lang={answer.source_language ?? undefined}
                >
                  {answer.transcript}
                </p>
              </div>
            )}
            {answer.english_translation && (
              <div>
                <p className="text-muted text-xs">English translation</p>
                <p lang="en" className="mt-1 whitespace-pre-wrap break-words">
                  {answer.english_translation}
                </p>
              </div>
            )}
            {answer.fields
              .filter((f) => f.evidence)
              .map((f) => (
                <div key={f.name}>
                  <p className="text-muted text-xs">Evidence · {f.label}</p>
                  <p className="mt-1 whitespace-pre-wrap break-words">
                    “{f.evidence}”
                  </p>
                </div>
              ))}
            {answer.helper_accounts.map((account, i) => (
              <div key={i} className="border-lavender/40 border-l-2 pl-3">
                <p className="text-lavender text-xs">
                  Separate helper account · {account.relationship} ·{" "}
                  {account.disputed ? "Disputed" : "Not patient confirmed"} ·{" "}
                  {account.paramedic_verification_status.replaceAll("_", " ")}
                </p>
                <p
                  lang={account.source_language}
                  className="mt-1 whitespace-pre-wrap break-words"
                >
                  {account.native_text}
                </p>
                {account.english_translation && (
                  <p
                    lang="en"
                    className="text-muted mt-1 whitespace-pre-wrap break-words"
                  >
                    English translation (AI): {account.english_translation}
                  </p>
                )}
              </div>
            ))}
            {answer.revision !== null && (
              <p className="text-muted text-xs">
                Answer revision {answer.revision}
              </p>
            )}
          </div>
        </details>
      )}
    </section>
  );
}

export function ReviewForm({
  review,
  busy,
  error,
  onBack,
  onRetry,
}: {
  review: SessionReview | null;
  busy: boolean;
  error: string | null;
  onBack: () => void;
  onRetry: () => void;
}) {
  const [tab, setTab] = useState<"answers" | "summary">("answers");
  const [attentionOnly, setAttentionOnly] = useState(false);
  const [copyStatus, setCopyStatus] = useState("");
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    heading.current?.focus();
  }, []);
  const confirmed =
    review?.answers.filter((a) => a.status === "patient_confirmed").length ?? 0;
  const attention = review?.answers.filter(needsAttention).length ?? 0;
  const lang =
    LANGUAGES.find((l) => l.code === review?.language)?.name ?? "Not selected";

  async function copySummary() {
    if (!review) return;
    try {
      await navigator.clipboard.writeText(review.summary_en);
      setCopyStatus("Summary copied. Share only with the intended reviewer.");
    } catch {
      setCopyStatus(
        "Copy is unavailable. Select the summary text, or use Print / save PDF.",
      );
    }
  }

  return (
    <div className="review-page min-h-dvh">
      <header className="review-toolbar border-b border-white/10 bg-navy/90">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-3 px-5 py-4 sm:px-8">
          <div className="flex items-center gap-2.5">
            <span
              aria-hidden="true"
              className="size-3 rounded-full bg-teal shadow-[0_0_18px_#2dd4bf80]"
            />
            <span className="font-bold tracking-tight">Lantern</span>
            <span className="text-muted ml-2 border-l border-white/15 pl-3 text-xs">
              Interview review
            </span>
          </div>
          <button
            onClick={onBack}
            className="btn-quiet min-h-14 rounded-2xl px-4 text-sm font-semibold"
          >
            ← Back to interview
          </button>
        </div>
      </header>
      <main
        className="mx-auto max-w-5xl px-5 pb-14 pt-8 sm:px-8 sm:pt-12"
        data-screen="review"
        lang="en"
        aria-busy={busy}
      >
        <div className="review-hero relative mb-8 flex items-center gap-3 overflow-hidden rounded-3xl border border-lavender/20 p-6 sm:gap-7 sm:p-8">
          <div className="min-w-0 flex-1">
            <p className="text-lavender mb-3 text-xs font-bold tracking-[0.18em] uppercase">
              A little clarity, together
            </p>
            <h1
              ref={heading}
              tabIndex={-1}
              className="text-3xl font-bold leading-tight tracking-tight sm:text-4xl"
            >
              Your answers,
              <br />
              all together.
            </h1>
            <p className="text-muted mt-4 max-w-md text-sm leading-relaxed">
              A gentle handover for your paramedic. Check what was recorded and
              what still needs a little care.
            </p>
          </div>
          <div className="review-orb shrink-0">
            <Mascot state="complete" forceStatic />
          </div>
        </div>
        {busy && (
          <p role="status" className="review-card text-muted">
            Gathering your recorded answers…
          </p>
        )}
        {error && (
          <div role="alert" className="review-card border-amber/40">
            <p>{error}</p>
            <button
              onClick={onRetry}
              disabled={busy}
              className="btn btn-quiet mt-4"
            >
              Try loading again
            </button>
          </div>
        )}
        {review && !busy && !error && (
          <>
            <section
              aria-label="Interview overview"
              className="mb-7 grid grid-cols-3 gap-2 sm:gap-4"
            >
              {[
                {
                  value: `${confirmed}/${review.answers.length}`,
                  label:
                    review.respondent === "helper"
                      ? "Confirmed by helper"
                      : "Patient confirmed",
                  color: "text-green",
                },
                {
                  value: String(attention),
                  label: "Need review",
                  color: "text-amber",
                },
                {
                  value:
                    review.status === "complete"
                      ? "Finished"
                      : review.status === "stopped"
                        ? "Stopped"
                        : "In progress",
                  label: "Interview",
                  color: "text-lavender",
                },
              ].map((item) => (
                <div
                  key={item.label}
                  className="rounded-2xl border border-white/10 bg-surface/50 px-3 py-4 sm:px-5"
                >
                  <p className={`text-xl font-bold sm:text-2xl ${item.color}`}>
                    {item.value}
                  </p>
                  <p className="text-muted mt-1 text-xs leading-relaxed">
                    {item.label}
                  </p>
                </div>
              ))}
            </section>
            <div className="grid items-start gap-6 md:grid-cols-[220px_minmax(0,1fr)]">
              <aside className="review-sidebar space-y-5 md:sticky md:top-6">
                <section className="review-card">
                  <p className="text-xs font-bold tracking-widest text-lavender uppercase">
                    This interview
                  </p>
                  <dl className="mt-4 space-y-4 text-sm">
                    {review.respondent && (
                      <div>
                        <dt className="text-muted text-xs">Answered by</dt>
                        <dd className="mt-1 font-semibold">
                          {review.respondent === "helper"
                            ? "Helper relaying patient answers"
                            : "Patient"}
                        </dd>
                      </div>
                    )}
                    <div>
                      <dt className="text-muted text-xs">Session language</dt>
                      <dd className="mt-1 font-semibold">{lang}</dd>
                    </div>
                    <div>
                      <dt className="text-muted text-xs">Started</dt>
                      <dd className="mt-1">{time(review.created_at)}</dd>
                    </div>
                    <div>
                      <dt className="text-muted text-xs">Reference</dt>
                      <dd className="mt-1 font-mono text-xs break-all">
                        {review.session_id}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-muted text-xs">Questionnaire</dt>
                      <dd className="mt-1">v{review.survey_version}</dd>
                    </div>
                  </dl>
                </section>
                <div className="rounded-2xl border border-amber/25 bg-amber/5 p-4 text-sm leading-relaxed">
                  <p className="text-amber font-semibold">
                    A human checks next
                  </p>
                  <p className="text-muted mt-2">
                    Patient confirmation and paramedic verification are
                    separate. Drafts and missing details are never treated as
                    confirmed facts.
                  </p>
                </div>
                <div className="review-actions flex flex-col gap-2">
                  <button
                    onClick={() => window.print()}
                    className="btn btn-quiet text-sm"
                  >
                    Print / save PDF ↗
                  </button>
                  <button
                    onClick={copySummary}
                    className="btn btn-quiet text-sm"
                  >
                    Copy English summary
                  </button>
                  <p
                    role="status"
                    className="text-muted text-xs leading-relaxed"
                  >
                    {copyStatus}
                  </p>
                </div>
              </aside>
              <div className="min-w-0">
                <div
                  className="review-controls mb-5 flex gap-2 rounded-2xl border border-white/10 bg-surface/40 p-1.5"
                  aria-label="Review view"
                >
                  {(
                    [
                      ["answers", "Answer form"],
                      ["summary", "English summary"],
                    ] as const
                  ).map(([value, label]) => (
                    <button
                      key={value}
                      aria-pressed={tab === value}
                      onClick={() => setTab(value)}
                      className={`min-h-14 flex-1 rounded-xl px-3 text-sm font-semibold ${tab === value ? "bg-lavender text-navy shadow-sm" : "text-muted"}`}
                    >
                      {label}
                    </button>
                  ))}
                </div>
                {!review.clinically_reviewed && (
                  <p className="mb-5 text-sm leading-relaxed text-muted">
                    Fictional-data prototype · This questionnaire has not been
                    clinically reviewed. This English handover is not a
                    diagnosis.
                  </p>
                )}
                <div
                  className={`review-answers space-y-5 ${tab === "summary" ? "review-hidden" : ""}`}
                >
                  <div className="review-controls flex items-center justify-between gap-3">
                    <p className="text-muted text-sm">
                      {review.answers.length} questionnaire sections
                    </p>
                    <label className="flex min-h-14 cursor-pointer items-center gap-2 text-sm">
                      <input
                        type="checkbox"
                        checked={attentionOnly}
                        onChange={(e) => setAttentionOnly(e.target.checked)}
                        className="size-5 accent-teal"
                      />
                      Needs review only
                    </label>
                  </div>
                  {review.answers.map((answer, index) => (
                    <div
                      key={answer.question_id}
                      className={
                        attentionOnly && !needsAttention(answer)
                          ? "review-filtered"
                          : ""
                      }
                    >
                      <AnswerCard answer={answer} index={index} />
                    </div>
                  ))}
                  {attentionOnly && attention === 0 && (
                    <p role="status" className="review-card text-muted">
                      No sections are awaiting review.
                    </p>
                  )}
                </div>
                <section
                  className={`review-summary review-card ${tab === "answers" ? "review-hidden" : ""}`}
                  aria-label="English history summary"
                >
                  <p className="text-lavender text-xs font-bold tracking-widest uppercase">
                    English handover
                  </p>
                  <h2 className="mt-2 text-xl font-bold">The recorded story</h2>
                  <p className="mt-5 whitespace-pre-wrap break-words text-sm leading-7">
                    {review.summary_en}
                  </p>
                </section>
                {review.not_asked.length > 0 && (
                  <section className="mt-5 rounded-2xl border border-dashed border-white/15 p-5">
                    <h2 className="text-sm font-bold">
                      Outside this questionnaire
                    </h2>
                    <p className="text-muted mt-2 text-sm leading-relaxed">
                      Not asked: {review.not_asked.join(", ")}. No negative
                      answer is assumed.
                    </p>
                  </section>
                )}
                <p className="text-muted mt-6 text-xs leading-relaxed">
                  Read-only review · To clarify or correct a recorded answer,
                  tell the paramedic. Opening, printing or copying this form
                  does not confirm answers or mark them clinically verified.
                </p>
              </div>
            </div>
          </>
        )}
      </main>
      <footer className="mx-auto max-w-5xl border-t border-white/10 px-5 py-6 text-center text-xs text-muted">
        Made with a little light. Shared with care.
      </footer>
    </div>
  );
}

import Link from "next/link";
import { Suspense } from "react";
import { AnswerCard } from "@/components/ReviewForm";
import type { ReviewAnswer, SessionReview } from "@/lib/review";
import { LANGUAGES } from "@/lib/types";
import { login, logout, verify } from "./actions";
import { currentStaff, isSessionId, staffApi } from "./server";

export const metadata = {
  title: "Lantern · Paramedic dashboard",
  robots: { index: false, follow: false },
};
type Query = Record<string, string | string[] | undefined>;
type StaffAnswer = ReviewAnswer & {
  flags: string[];
  staff_review: {
    version: string;
    reviewer: string | null;
    note: string | null;
    reviewed_at: string | null;
    prior_decisions: {
      status: string;
      reviewer: string | null;
      note: string | null;
      reviewed_at: string;
    }[];
  } | null;
};
type Interview = Pick<
  SessionReview,
  "session_id" | "created_at" | "status" | "language"
> & { flags: string[] };
const messages: Record<string, string> = {
  config: "Staff sign-in needs to be configured by the project owner.",
  denied: "That staff access code was not recognized.",
  expired: "Sign in again to continue.",
  invalid:
    "The submitted review was invalid. Reopen the interview and try again.",
  note: "Describe the correction before submitting.",
  saved: "Staff decision saved.",
  changed:
    "This answer changed. Read the latest evidence before submitting again.",
  failed:
    "The decision could not be saved. Reopen the interview and check its latest status.",
};
const date = (value: string) =>
  new Intl.DateTimeFormat("en-SG", {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone: "Asia/Singapore",
  }).format(new Date(value)) + " SGT";
const language = (code: string | null) =>
  LANGUAGES.find((item) => item.code === code)?.name || "Language pending";
const inputClass =
  "w-full rounded-xl border border-white/25 bg-navy px-4 py-3 text-ink";
const linkClass = "text-teal underline underline-offset-4";
const buttonClass =
  "min-h-11 rounded-xl border border-white/25 px-4 py-2 font-semibold";

function Flags({ flags }: { flags: string[] }) {
  return (
    <div className="flex flex-wrap gap-2">
      {flags.map((flag) => (
        <span className="review-badge bg-amber/10 text-amber" key={flag}>
          {flag}
        </span>
      ))}
    </div>
  );
}

async function Interviews({ query }: { query: Query }) {
  const queue = query.view === "queue";
  const page = Math.min(
    500,
    Math.max(1, Number.parseInt(String(query.page), 10) || 1),
  );
  const href = (p: number, filtered = queue) =>
    "/paramedic?view=" + (filtered ? "queue" : "all") + "&page=" + p;
  const result = await staffApi(
    "interviews?limit=12&offset=" +
      (page - 1) * 12 +
      "&attention_only=" +
      queue,
  );
  if (!result.ok)
    return (
      <p role="alert">
        Interview records are unavailable. Check the backend connection and
        staff configuration.
      </p>
    );
  const {
    interviews,
    has_more,
  }: { interviews: Interview[]; has_more: boolean } = await result.json();
  return (
    <>
      <h1 className="text-3xl font-bold">Interview history</h1>
      <nav className="flex flex-wrap gap-2" aria-label="Filter interviews">
        {[false, true].map((filtered) => (
          <Link
            key={String(filtered)}
            prefetch={false}
            href={href(1, filtered)}
            aria-current={queue === filtered ? "page" : undefined}
            className={
              buttonClass + (queue === filtered ? " bg-teal text-navy" : "")
            }
          >
            {filtered ? "Unresolved queue" : "All interviews"}
          </Link>
        ))}
      </nav>
      {interviews.length === 0 && (
        <p className="review-card">
          {queue
            ? "No interviews on this page need follow-up."
            : "No interviews on this page."}
        </p>
      )}
      <ul className="grid gap-3">
        {interviews.map((item) => (
          <li
            key={item.session_id}
            className="review-card flex flex-wrap items-center justify-between gap-4"
          >
            <div className="space-y-2">
              <Link
                prefetch={false}
                className={linkClass + " text-lg font-semibold"}
                href={"/paramedic?session=" + item.session_id}
              >
                Interview {item.session_id.slice(0, 8)}
              </Link>
              <p className="text-sm text-muted">
                {date(item.created_at)} · {language(item.language)} ·{" "}
                {item.status}
              </p>
            </div>
            <Flags flags={item.flags} />
          </li>
        ))}
      </ul>
      <nav className="flex items-center gap-5" aria-label="Interview pages">
        {page > 1 && (
          <Link prefetch={false} className={linkClass} href={href(page - 1)}>
            Previous
          </Link>
        )}
        <span>Page {page}</span>
        {has_more && (
          <Link prefetch={false} className={linkClass} href={href(page + 1)}>
            Next
          </Link>
        )}
      </nav>
    </>
  );
}

function Decision({
  answer,
  session,
}: {
  answer: StaffAnswer;
  session: string;
}) {
  const previous = answer.staff_review;
  if (!previous) return null;
  return (
    <form
      id={"decision-" + answer.question_id}
      action={verify}
      aria-label={answer.title + " staff decision"}
      className="mt-2 space-y-3 rounded-2xl border border-white/15 p-4"
    >
      <input type="hidden" name="session" value={session} />
      <input type="hidden" name="question" value={answer.question_id} />
      <input type="hidden" name="version" value={previous.version} />
      {previous.reviewer && (
        <p className="text-sm text-muted">
          Last reviewed by {previous.reviewer}
          {previous.reviewed_at && " · " + date(previous.reviewed_at)}
        </p>
      )}
      {previous.note && (
        <p className="whitespace-pre-wrap break-words">
          Latest note · {previous.note}
        </p>
      )}
      {previous.prior_decisions.length > 0 && (
        <details className="text-sm">
          <summary className="cursor-pointer">
            Previous staff decisions ({previous.prior_decisions.length})
          </summary>
          <ol className="mt-3 space-y-2">
            {previous.prior_decisions.map((decision, index) => (
              <li key={index}>
                <p>
                  {date(decision.reviewed_at)} · {decision.reviewer} ·{" "}
                  {decision.status === "verified"
                    ? "Verified"
                    : "Correction requested"}
                </p>
                {decision.note && (
                  <p className="whitespace-pre-wrap break-words text-muted">
                    {decision.note}
                  </p>
                )}
              </li>
            ))}
          </ol>
        </details>
      )}
      <label className="block text-sm font-semibold">
        Review note{" "}
        <span className="font-normal text-muted">
          (required for a correction)
        </span>
        <textarea
          name="note"
          maxLength={1000}
          rows={2}
          className={inputClass + " mt-2"}
        />
      </label>
      <div className="flex flex-wrap gap-2">
        {answer.status === "patient_confirmed" && (
          <button
            name="status"
            value="verified"
            className={buttonClass + " bg-teal text-navy"}
          >
            Mark answer verified
          </button>
        )}
        <button name="status" value="needs_correction" className={buttonClass}>
          Request correction
        </button>
      </div>
    </form>
  );
}

async function Detail({ session }: { session: string }) {
  const result = isSessionId(session)
    ? await staffApi("sessions/" + session + "/review")
    : null;
  if (!result?.ok)
    return (
      <>
        <Link className={linkClass} href="/paramedic">
          Back to interviews
        </Link>
        <p role="alert">
          {!result || result.status === 404
            ? "Interview not found."
            : "This interview could not be loaded."}
        </p>
      </>
    );
  const data: Omit<SessionReview, "answers"> & { answers: StaffAnswer[] } =
    await result.json();
  const flagged = data.answers.filter((a) => a.flags.length);
  return (
    <>
      <Link prefetch={false} className={linkClass} href="/paramedic">
        ← Interview history
      </Link>
      <div>
        <h1 className="text-3xl font-bold">Interview {session.slice(0, 8)}</h1>
        <p className="mt-2 text-muted">
          {date(data.created_at)} · {language(data.language)} · {data.status}
        </p>
        {data.respondent && (
          <p className="mt-1 text-muted">
            {data.respondent === "helper"
              ? "Helper relaying patient answers"
              : "Patient answered directly"}
          </p>
        )}
      </div>
      {flagged.length > 0 && (
        <nav
          aria-label="Questions needing follow-up"
          className="review-card space-y-3"
        >
          <h2 className="text-xl font-bold">Follow-up questions</h2>
          {flagged.map((a) => (
            <div
              key={a.question_id}
              className="flex flex-wrap items-center gap-3"
            >
              <a className={linkClass} href={"#review-" + a.question_id}>
                {a.title}
              </a>
              <Flags flags={a.flags} />
            </div>
          ))}
        </nav>
      )}
      <details className="review-card">
        <summary className="cursor-pointer font-semibold">
          English handover summary
        </summary>
        <p className="mt-3 whitespace-pre-wrap break-words">
          {data.summary_en}
        </p>
      </details>
      {data.answers.map((answer, index) => (
        <div key={answer.question_id}>
          <AnswerCard answer={answer} index={index} />
          <Decision answer={answer} session={session} />
        </div>
      ))}
    </>
  );
}

async function Dashboard({ searchParams }: { searchParams: Promise<Query> }) {
  const [name, query] = await Promise.all([currentStaff(), searchParams]);
  const notice =
    typeof query.notice === "string" && Object.hasOwn(messages, query.notice)
      ? messages[query.notice]
      : null;
  return (
    <main className="mx-auto w-full max-w-4xl space-y-5 px-4 py-6 sm:px-8">
      <header className="flex flex-wrap items-center justify-between gap-3 border-b border-white/15 pb-4">
        <span className="text-lg font-bold text-lavender">
          Lantern · Paramedic dashboard
        </span>
        {name && (
          <form action={logout} className="flex items-center gap-3">
            <span className="text-sm text-muted">{name}</span>
            <button className={buttonClass}>Sign out</button>
          </form>
        )}
      </header>
      {notice && (
        <p
          role="status"
          className="rounded-xl border border-white/20 px-4 py-3"
        >
          {notice}
        </p>
      )}
      {!name ? (
        <form
          action={login}
          className="review-card mx-auto mt-12 max-w-md space-y-5"
        >
          <h1 className="text-2xl font-bold">Staff sign-in</h1>
          <label className="block">
            Staff access code
            <input
              name="code"
              type="password"
              autoComplete="current-password"
              required
              maxLength={256}
              className={inputClass + " mt-2"}
            />
          </label>
          <button className="btn btn-action">Sign in</button>
        </form>
      ) : typeof query.session === "string" ? (
        <Detail session={query.session} />
      ) : (
        <Interviews query={query} />
      )}
    </main>
  );
}
export default function Page({
  searchParams,
}: {
  searchParams: Promise<Query>;
}) {
  return (
    <Suspense fallback={<p className="p-6">Loading staff dashboard…</p>}>
      <Dashboard searchParams={searchParams} />
    </Suspense>
  );
}

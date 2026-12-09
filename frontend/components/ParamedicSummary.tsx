"use client";

import { useState } from "react";
import { alertsFor, severityOf } from "@/lib/alerts";
import { fieldText, type ReviewAnswer, type SessionReview } from "@/lib/review";
import { LANGUAGES, type Api } from "@/lib/types";
import { BedsideMode } from "./BedsideMode";

type History =
  | { kind: "none" | "unsure" | "empty" }
  | { kind: "details"; values: string[]; draft: boolean };

function history(answer?: ReviewAnswer): History {
  if (
    !answer ||
    ["skipped", "declined", "not_answered", "not_asked"].includes(answer.status)
  )
    return { kind: "empty" };
  const present = answer.fields.filter((f) => f.assertion === "present");
  if (present.length)
    return {
      kind: "details",
      values: present.map(fieldText),
      draft: answer.status !== "patient_confirmed",
    };
  if (
    answer.status === "patient_confirmed" &&
    answer.fields.length &&
    answer.fields.every((f) => f.assertion === "absent")
  )
    return { kind: "none" };
  return { kind: "unsure" };
}

function summaryText(answer?: ReviewAnswer) {
  if (!answer) return "Not recorded";
  const present = answer.fields.filter((f) => f.assertion === "present");
  return (
    answer.english_translation ||
    present.map((f) => f.value).join(". ") ||
    "Not recorded"
  );
}

function Section({
  index,
  title,
  answer,
}: {
  index: string;
  title: string;
  answer?: ReviewAnswer;
}) {
  const state = history(answer);
  return (
    <section className="summary-card">
      <h2>
        <span>{index}</span>
        {title}
      </h2>
      {state.kind === "none" && (
        <p className="summary-status" data-tone="none">
          Confirmed None
        </p>
      )}
      {state.kind === "unsure" && (
        <p className="summary-status" data-tone="unsure">
          Not Sure / Don&apos;t Know
        </p>
      )}
      {state.kind === "empty" && <p>Not recorded</p>}
      {state.kind === "details" && (
        <>
          <div className="summary-tags">
            {state.values.map((value) => (
              <span key={value}>{value}</span>
            ))}
          </div>
          {state.draft && (
            <p className="summary-status" data-tone="unsure">
              Unconfirmed draft
            </p>
          )}
        </>
      )}
    </section>
  );
}

export function ParamedicSummary({
  review,
  api,
  onBack,
}: {
  review: SessionReview | null;
  api: () => Api;
  onBack: () => void;
}) {
  const [bedside, setBedside] = useState(false);
  if (!review)
    return (
      <div className="voice-shell">
        <main className="screen voice-screen">
          <p role="status">Gathering the answers…</p>
        </main>
      </div>
    );
  const find = (id: string) => review.answers.find((a) => a.question_id === id);
  const pins = alertsFor(review.answers);
  const severity = severityOf(review.answers);
  const location = find("pain_location_severity")?.fields.find(
    (f) => f.name === "pain_location" && f.assertion === "present",
  )?.value;
  const language =
    LANGUAGES.find((l) => l.code === review.language)?.name ?? "Not recorded";
  const role =
    review.respondent === "helper"
      ? "Helper"
      : review.respondent === "patient"
        ? "Patient"
        : "Not recorded";
  return (
    <div className="voice-shell" lang="en">
      <main className="screen voice-screen">
        <p className="voice-eyebrow">For paramedics · English summary</p>
        <h1 className="voice-heading">Paramedic summary</h1>
        <div className="summary-pair">
          <div className="summary-card">
            <small>Responder role</small>
            <b>{role}</b>
          </div>
          <div className="summary-card">
            <small>Intake language</small>
            <b>{language}</b>
          </div>
        </div>
        <p className="voice-caption" style={{ textAlign: "start" }}>
          Started {new Date(review.created_at).toLocaleString("en-SG")}
        </p>
        <section className="summary-alerts" aria-label="High-risk alerts">
          <p className="summary-alerts-title">! Critical High-Risk Alerts</p>
          {pins.length ? (
            <div className="summary-tags">
              {pins.map((pin) => (
                <span key={pin}>{pin}</span>
              ))}
            </div>
          ) : (
            <p>No high-risk items recorded in this intake.</p>
          )}
          <p className="summary-fine">
            No alert means no listed item was recorded, not that the emergency
            is less serious. Prototype rules, not clinically reviewed.
          </p>
        </section>
        <button
          type="button"
          className="btn btn-action"
          onClick={() => setBedside(true)}
        >
          Ask Patient a Question (Bedside Mode) ↗
        </button>
        <section className="summary-card">
          <h2>
            <span>01</span>Emergency Problem &amp; Onset
          </h2>
          <p>{summaryText(find("chief_complaint"))}</p>
          <div className="summary-pair">
            <div className="summary-cell">
              <small>Onset</small>
              <b>{summaryText(find("onset"))}</b>
            </div>
            <div className="summary-cell">
              <small>Severity</small>
              <b>{severity === null ? "Not rated" : `${severity} / 10`}</b>
            </div>
          </div>
          {location && (
            <div className="summary-tags">
              {location.split(", ").map((place) => (
                <span key={place}>{place}</span>
              ))}
            </div>
          )}
        </section>
        <Section
          index="02"
          title="Medical Conditions"
          answer={find("past_medical_history")}
        />
        <Section
          index="03"
          title="Regular Medications"
          answer={find("medications")}
        />
        <Section index="04" title="Allergies" answer={find("allergies")} />
        <button type="button" className="btn btn-quiet" onClick={onBack}>
          ← Back
        </button>
      </main>
      {bedside && <BedsideMode api={api} onClose={() => setBedside(false)} />}
    </div>
  );
}

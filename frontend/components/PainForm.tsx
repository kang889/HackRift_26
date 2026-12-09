"use client";

import { useState } from "react";
import { intakeCopy, regionLabel } from "@/lib/intake-copy";
import type { Language, PainEntry } from "@/lib/types";

export const emptyPain: PainEntry = {
  regions: [],
  location_unknown: false,
  severity: null,
  severity_unknown: false,
};

type Region = readonly [id: string, path: string];
type View = "front" | "back";

const head = "M109 29Q109 9 130 9T151 29V42H109Z";
const face = "M109 42H151Q149 63 139 69H121Q111 63 109 42Z";
const neck = "M121 69H139L144 85H116Z";
const torso: Record<View, Region[]> = {
  front: [
    ["head", head],
    ["face", face],
    ["neck", neck],
    ["chest", "M99 87Q130 79 161 87L157 128H103Z"],
    ["upper_abdomen", "M103 128H157L153 154H107Z"],
    ["lower_abdomen", "M107 154H153L162 182H98Z"],
    ["pelvis", "M98 182H162L158 203L130 218L102 203Z"],
  ],
  back: [
    [
      "back_head",
      "M109 29Q109 9 130 9T151 29V42Q149 63 139 69H121Q111 63 109 42Z",
    ],
    ["back_neck", neck],
    ["upper_back", "M99 87Q130 79 161 87L157 128H103Z"],
    ["lower_back", "M103 128H157L153 154L162 182H98L107 154Z"],
  ],
};

// Paths depict the screen-left half. The patient's sides reverse on the front.
const limbs: Record<View, Region[]> = {
  front: [
    ["shoulder", "M99 87L95 111L72 108Q76 85 99 87Z"],
    ["upper_arm", "M72 108L95 111L86 149L65 146Z"],
    ["elbow", "M65 146L86 149L82 167L60 163Z"],
    ["forearm", "M60 163L82 167L69 205L51 199Z"],
    ["hand", "M51 199L69 205L62 228Q57 238 43 230L42 221Z"],
    ["hip", "M98 182L102 203L130 218L122 233L94 228Z"],
    ["thigh", "M94 228L122 233L119 281L94 281Z"],
    ["knee", "M94 281H119L118 304H94Z"],
    ["shin", "M94 304H118L113 351H96Z"],
    ["foot", "M96 351H113L114 372Q108 381 86 377Q80 373 96 351Z"],
  ],
  back: [
    ["shoulder_blade", "M99 87L121 89L117 120L95 111L72 108Q76 85 99 87Z"],
    ["upper_arm", "M72 108L95 111L86 149L65 146Z"],
    ["elbow", "M65 146L86 149L82 167L60 163Z"],
    ["forearm", "M60 163L82 167L69 205L51 199Z"],
    ["hand", "M51 199L69 205L62 228Q57 238 43 230L42 221Z"],
    ["buttock", "M98 182H130V218L122 233L94 228Z"],
    ["back_thigh", "M94 228L122 233L119 281L94 281Z"],
    ["knee", "M94 281H119L118 304H94Z"],
    ["calf", "M94 304H118L113 351H96Z"],
    ["heel", "M96 351H113L114 372Q108 381 86 377Q80 373 96 351Z"],
  ],
};

function sideFor(view: View, mirrored: boolean) {
  return (view === "front") !== mirrored ? "right" : "left";
}

export function PainSelection({
  entry,
  language,
}: {
  entry: PainEntry;
  language: Language;
}) {
  const copy = intakeCopy(language);
  return (
    <dl className="mt-4 grid gap-3" lang={language}>
      <div>
        <dt className="font-semibold">{copy.where}</dt>
        <dd className="text-muted">
          {entry.location_unknown
            ? copy.unknown
            : entry.regions.length
              ? entry.regions.map((id) => regionLabel(id, language)).join(", ")
              : copy.noPain}
        </dd>
      </div>
      <div>
        <dt className="font-semibold">{copy.severity}</dt>
        <dd className="text-muted">
          {entry.severity_unknown ? copy.unknown : `${entry.severity}/10`}
        </dd>
      </div>
    </dl>
  );
}

export function PainForm({
  language,
  entry,
  onChange,
  onSubmit,
  onSkip,
  busy,
}: {
  language: Language;
  entry: PainEntry;
  onChange: (entry: PainEntry) => void;
  onSubmit: () => void;
  onSkip: () => void;
  busy: boolean;
}) {
  const [view, setView] = useState<View>("front");
  const copy = intakeCopy(language);
  const ready =
    (entry.regions.length > 0 ||
      entry.location_unknown ||
      entry.severity === 0) &&
    (entry.severity !== null || entry.severity_unknown);
  const visible = [
    ...torso[view].map(([id]) => id),
    ...[false, true].flatMap((mirrored) =>
      limbs[view].map(([id]) => `${sideFor(view, mirrored)}_${id}`),
    ),
  ];
  function toggle(id: string) {
    if (busy) return;
    onChange({
      ...entry,
      location_unknown: false,
      regions: entry.regions.includes(id)
        ? entry.regions.filter((region) => region !== id)
        : [...entry.regions, id],
    });
  }
  function path(id: string, d: string) {
    return (
      <path
        key={id}
        d={d}
        data-selected={entry.regions.includes(id)}
        onClick={() => toggle(id)}
      />
    );
  }
  return (
    <form
      className="intake-form"
      lang={language}
      onSubmit={(event) => {
        event.preventDefault();
        if (ready && !busy) onSubmit();
      }}
    >
      <div className="intake-grid">
        <fieldset disabled={busy} className="intake-panel">
          <legend>{copy.where}</legend>
          <div
            className="grid grid-cols-2 gap-2"
            role="group"
            aria-label={copy.where}
          >
            {(["front", "back"] as const).map((side) => (
              <button
                key={side}
                type="button"
                className="intake-option"
                aria-pressed={view === side}
                onClick={() => setView(side)}
              >
                {copy[side]}
              </button>
            ))}
          </div>
          <div className="intake-map">
            <div className="flex justify-between px-3 pt-3 text-sm text-muted">
              <span>{copy[sideFor(view, false)]}</span>
              <span>{copy[sideFor(view, true)]}</span>
            </div>
            <svg
              viewBox="0 0 260 388"
              aria-hidden="true"
              className="mx-auto block w-full max-w-[300px]"
            >
              {torso[view].map(([id, d]) => path(id, d))}
              {[false, true].map((mirrored) => (
                <g
                  key={String(mirrored)}
                  transform={
                    mirrored ? "translate(260 0) scale(-1 1)" : undefined
                  }
                >
                  {limbs[view].map(([id, d]) =>
                    path(`${sideFor(view, mirrored)}_${id}`, d),
                  )}
                </g>
              ))}
            </svg>
          </div>
          <details className="min-w-0">
            <summary className="intake-disclosure">{copy.regions}</summary>
            <div className="grid gap-2 pt-2 sm:grid-cols-2">
              {visible.map((id) => (
                <button
                  key={id}
                  type="button"
                  className="intake-option"
                  aria-pressed={entry.regions.includes(id)}
                  onClick={() => toggle(id)}
                >
                  {regionLabel(id, language)}
                  {entry.regions.includes(id) && (
                    <span aria-hidden="true"> ✓</span>
                  )}
                </button>
              ))}
            </div>
          </details>
          <button
            type="button"
            className="intake-option"
            aria-pressed={entry.location_unknown}
            onClick={() =>
              onChange({
                ...entry,
                regions: [],
                location_unknown: !entry.location_unknown,
              })
            }
          >
            {copy.unknown}
          </button>
          <p role="status" className="text-muted wrap-anywhere leading-relaxed">
            {copy.selected}
            {". "}
            {entry.location_unknown
              ? copy.unknown
              : entry.regions.length
                ? entry.regions
                    .map((id) => regionLabel(id, language))
                    .join(", ")
                : copy.noSelection}
          </p>
        </fieldset>
        <fieldset disabled={busy} className="intake-panel">
          <legend>{copy.severity}</legend>
          <div className="grid grid-cols-4 gap-2">
            {Array.from({ length: 11 }, (_, value) => (
              <label className="intake-rating" key={value}>
                <input
                  type="radio"
                  name="pain-rating"
                  className="sr-only"
                  aria-label={
                    value === 0
                      ? `0 · ${copy.noPain}`
                      : value === 10
                        ? `10 · ${copy.worst}`
                        : String(value)
                  }
                  checked={entry.severity === value}
                  onChange={() =>
                    onChange({
                      ...entry,
                      severity: value,
                      severity_unknown: false,
                    })
                  }
                />
                <span>{value}</span>
              </label>
            ))}
          </div>
          <div className="flex flex-wrap justify-between gap-x-4 gap-y-1 text-muted">
            <span>0 · {copy.noPain}</span>
            <span>10 · {copy.worst}</span>
          </div>
          <button
            type="button"
            className="intake-option"
            aria-pressed={entry.severity_unknown}
            onClick={() =>
              onChange({
                ...entry,
                severity: null,
                severity_unknown: !entry.severity_unknown,
              })
            }
          >
            {copy.unknown}
          </button>
        </fieldset>
      </div>
      <button
        type="submit"
        className="btn btn-action"
        disabled={!ready || busy}
      >
        {copy.review}
      </button>
      <button
        type="button"
        className="btn btn-quiet"
        disabled={busy}
        onClick={onSkip}
      >
        {copy.skip}
      </button>
    </form>
  );
}

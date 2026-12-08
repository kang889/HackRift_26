"use client";

import { useState } from "react";
import { Mascot } from "@/components/mascot/Mascot";
import { MOTION } from "@/components/mascot/motion";
import type { UiState } from "@/lib/types";

export default function MascotPreview() {
  const [state, setState] = useState<UiState>("idle");
  const [forceStatic, setForceStatic] = useState(false);
  return (
    <main className="screen">
      <h1 className="text-xl font-bold">Mascot preview</h1>
      <Mascot state={state} forceStatic={forceStatic} />
      <p role="status" className="text-muted text-center">
        State: {state}
      </p>
      <label className="flex items-center gap-3 py-2">
        <input
          type="checkbox"
          checked={forceStatic}
          onChange={(event) => setForceStatic(event.target.checked)}
        />
        Show static 2D fallback
      </label>
      <div className="grid grid-cols-2 gap-2">
        {(Object.keys(MOTION) as UiState[]).map((name) => (
          <button
            key={name}
            className="btn btn-quiet text-sm break-all"
            aria-pressed={name === state}
            onClick={() => setState(name)}
          >
            {name}
          </button>
        ))}
      </div>
    </main>
  );
}

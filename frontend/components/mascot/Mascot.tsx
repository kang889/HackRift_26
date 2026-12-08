"use client";

// Presentation only: takes a state, renders it. No callbacks, so it cannot act.
import dynamic from "next/dynamic";
import { Component, type ReactNode, useSyncExternalStore } from "react";
import type { UiState } from "@/lib/types";
import { Face } from "./Face";
import { MOTION } from "./motion";

const Orb = dynamic(() => import("./Orb"), { ssr: false });

function StaticOrb({ state }: { state: UiState }) {
  const { glow, scale } = MOTION[state];
  return (
    <div className="orb-static" style={{ opacity: glow, scale: scale * 0.9 }} />
  );
}

class Fallback extends Component<{ fallback: ReactNode; children: ReactNode }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? this.props.fallback : this.props.children;
  }
}

let capable: boolean | undefined;
function canRender3d() {
  if (capable === undefined) {
    const memory = (navigator as { deviceMemory?: number }).deviceMemory ?? 8;
    const cores = navigator.hardwareConcurrency ?? 8;
    capable =
      memory >= 4 &&
      cores >= 4 &&
      !!document.createElement("canvas").getContext("webgl2");
  }
  return capable;
}

const REDUCED = "(prefers-reduced-motion: reduce)";
function subscribe(change: () => void) {
  const query = window.matchMedia(REDUCED);
  query.addEventListener("change", change);
  return () => query.removeEventListener("change", change);
}

export function Mascot({
  state,
  forceStatic,
}: {
  state: UiState;
  forceStatic?: boolean;
}) {
  const animate = useSyncExternalStore(
    subscribe,
    () => !window.matchMedia(REDUCED).matches && canRender3d(),
    () => false,
  );
  const fallback = <StaticOrb state={state} />;
  return (
    <div aria-hidden="true" className="mascot">
      {animate && !forceStatic ? (
        <Fallback fallback={fallback}>
          <Orb motion={MOTION[state]} />
        </Fallback>
      ) : (
        fallback
      )}
      <Face state={state} />
    </div>
  );
}

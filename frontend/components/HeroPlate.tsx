"use client";

import { useState } from "react";

// The same six blocks, read two ways: Ghost CLI's repair pipeline, or a composition.
const STEPS = ["Run", "Diagnose", "Defence", "Prosecutor", "Judge", "You approve"];

export function HeroPlate() {
  const [design, setDesign] = useState(false);
  return (
    <figure className="plate" data-mode={design ? "design" : "system"}>
      <div className="plate-switch" role="group" aria-label="Change how the blocks are shown">
        <button type="button" aria-pressed={!design} onClick={() => setDesign(false)}>Engineer</button>
        <button type="button" aria-pressed={design} onClick={() => setDesign(true)}>Designer</button>
      </div>
      <div className="plate-stage">
        <svg viewBox="0 0 100 100" className="plate-wires" aria-hidden="true">
          <path d="M44 17H56 M74 24V42 M56 49H44 M26 56V74 M44 81H56" />
          <path d="M53 15l3 2-3 2 M72 39l2 3 2-3 M47 47l-3 2 3 2 M24 71l2 3 2-3 M53 79l3 2-3 2" />
        </svg>
        {STEPS.map((step, i) => (
          <div key={step} className={`tile tile-${i + 1}`} aria-hidden={design}>
            <span>{step}</span>
          </div>
        ))}
      </div>
      <figcaption>
        {design
          ? "The same six blocks, arranged as a poster."
          : "How Ghost CLI handles a crash: one round of debate, then you decide."}
      </figcaption>
    </figure>
  );
}

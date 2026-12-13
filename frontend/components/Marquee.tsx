"use client";

import { useState } from "react";
import { Sparkle } from "./Sparkle";

type Row = { words: string[]; look: "outline" | "solid"; reverse?: boolean };

/** Two slow tickers. Hover or the button pauses them; reduced motion stops them. */
export function Marquee({ label, tone, rows }: { label: string; tone: "lime" | "ink"; rows: Row[] }) {
  const [paused, setPaused] = useState(false);
  return (
    <section className={`marquee marquee-${tone}`} aria-label={label} data-paused={paused}>
      <p className="sr-only">{rows.flatMap((r) => r.words).join(", ")}</p>
      <button type="button" className="marquee-pause" aria-pressed={paused} onClick={() => setPaused(!paused)}>
        {paused ? "Play motion" : "Pause motion"}
      </button>
      {rows.map((row, i) => (
        <div key={i} className={`marquee-row marquee-${row.look}`} aria-hidden="true">
          <div className="marquee-track" data-reverse={row.reverse ? "true" : undefined}>
            {[0, 1].map((copy) => (
              <ul key={copy} className="marquee-set">
                {[...row.words, ...row.words].map((word, j) => (
                  <li key={j}>
                    <span className="marquee-word">{word}</span>
                    <Sparkle />
                  </li>
                ))}
              </ul>
            ))}
          </div>
        </div>
      ))}
    </section>
  );
}

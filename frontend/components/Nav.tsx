"use client";

import Link from "next/link";
import { useState } from "react";
import { AskButton } from "./AskButton";

const LINKS = [
  ["Home", "/"], ["Work", "/#work"], ["About", "/#about"], ["Skills", "/#skills"],
  ["Experience", "/#experience"], ["Intelligence", "/intelligence"], ["Contact", "/#contact"],
] as const;

export function Nav() {
  const [open, setOpen] = useState(false);
  return (
    <header className="nav" onKeyDown={(e) => e.key === "Escape" && setOpen(false)}>
      <div className="shell nav-row">
        <Link href="/" className="wordmark">
          Rudra<span aria-hidden="true" className="wordmark-mark" />{" "}Sawant
        </Link>
        <button type="button" className="nav-toggle" aria-expanded={open} aria-controls="menu" onClick={() => setOpen(!open)}>
          {open ? "Close" : "Menu"}
        </button>
        <nav id="menu" aria-label="Main" data-open={open}>
          {LINKS.map(([label, href]) => (
            <Link key={href} href={href} onClick={() => setOpen(false)}>{label}</Link>
          ))}
          <span onClick={() => setOpen(false)}>
            <AskButton className="btn btn-small btn-lime">Ask about my work</AskButton>
          </span>
        </nav>
      </div>
    </header>
  );
}

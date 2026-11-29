"use client";
import { useEffect, useState } from "react";

export function ThemeToggle() {
  const [dark, setDark] = useState<boolean | null>(null);
  useEffect(() => setDark(document.documentElement.classList.contains("dark")), []);
  const toggle = () => {
    const next = !dark;
    document.documentElement.classList.toggle("dark", next);
    localStorage.setItem("fitova-theme", next ? "dark" : "light");
    setDark(next);
  };
  return (
    <button onClick={toggle} className="rounded-lg p-2 hover:bg-navy/5 dark:hover:bg-pearl/10"
      aria-label={dark ? "Switch to light theme" : "Switch to dark theme"}>
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden>
        {dark ? <circle cx="12" cy="12" r="4.5" /> : <path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z" />}
      </svg>
    </button>
  );
}

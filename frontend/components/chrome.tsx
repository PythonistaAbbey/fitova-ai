import Link from "next/link";
import { FitovaWordmark } from "./logo";
import { ThemeToggle } from "./theme-toggle";

export function SiteHeader() {
  return (
    <header className="relative z-30 px-4 pt-3">
      <nav className="glass mx-auto flex max-w-6xl items-center justify-between px-4 py-2.5" aria-label="Main">
        <Link href="/" aria-label="FITOVA AI home"><FitovaWordmark /></Link>
        <div className="flex items-center gap-1 text-sm font-medium sm:gap-3">
          <Link href="/how-it-works" className="hidden rounded-lg px-3 py-2 hover:bg-navy/5 sm:block dark:hover:bg-pearl/10">How it works</Link>
          <Link href="/privacy" className="hidden rounded-lg px-3 py-2 hover:bg-navy/5 sm:block dark:hover:bg-pearl/10">Privacy</Link>
          <ThemeToggle />
          <Link href="/scan/new" className="btn-primary px-4 py-2 text-sm">Start a scan</Link>
        </div>
      </nav>
    </header>
  );
}

export function SiteFooter() {
  return (
    <footer className="mt-24 border-t border-navy/10 px-4 py-10 text-sm dark:border-pearl/10">
      <div className="mx-auto flex max-w-6xl flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <p><span className="font-display font-semibold tracking-widest">FITOVA AI</span> by Pristine Build. Perfect Fit. Anywhere.</p>
        <p className="opacity-70">
          Early development build. Measurements are not yet validated.{" "}
          <a className="underline" href="mailto:hello@fitovaai.com">hello@fitovaai.com</a>
        </p>
      </div>
    </footer>
  );
}

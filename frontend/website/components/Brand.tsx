import Link from "next/link";

export function Brand() {
  return (
    <Link
      href="/"
      aria-label="SignSpace home"
      className="group inline-flex items-center gap-3 rounded-xl"
    >
      <span
        aria-hidden="true"
        className="grid h-10 w-10 place-items-center rounded-xl bg-brand-500/15 text-brand-300 ring-1 ring-brand-400/30 transition-colors group-hover:bg-brand-500/25"
      >
        <svg
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth={1.6}
          strokeLinecap="round"
          strokeLinejoin="round"
          className="h-6 w-6"
        >
          <path d="M8 11V6.5a1.5 1.5 0 0 1 3 0V11" />
          <path d="M11 11V4.8a1.5 1.5 0 0 1 3 0V11" />
          <path d="M14 11V7.6a1.5 1.5 0 0 1 3 0V13c0 4.4-3 7-6.8 7H9c-2 0-3.5-.8-4.6-2.4L3 13.3a1.6 1.6 0 0 1 2.5-2l3.5 3.4V11Z" />
        </svg>
      </span>
      <span className="flex flex-col leading-tight">
        <span className="text-lg font-semibold tracking-tight text-slate-50">SignSpace</span>
        <span className="text-xs text-slate-400">Breaking Communication Barriers</span>
      </span>
    </Link>
  );
}

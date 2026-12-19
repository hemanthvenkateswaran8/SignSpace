"use client";

import * as React from "react";

import type { UseFirebaseAuthResult } from "@/lib/firebase";

interface AuthPanelProps {
  auth: UseFirebaseAuthResult;
}

export function AuthPanel({ auth }: AuthPanelProps) {
  const [email, setEmail] = React.useState("");
  const [password, setPassword] = React.useState("");
  const [busy, setBusy] = React.useState(false);

  if (!auth.configured) {
    return (
      <section
        className="rounded-xl border border-slate-800 bg-slate-900/40 px-4 py-3 text-xs text-slate-400"
        aria-label="Account status"
      >
        Account sign-in is unavailable because Firebase is not configured for this
        deployment. Live translation does not require an account.
      </section>
    );
  }

  const submit = async (action: "signIn" | "register") => {
    if (busy) return;
    setBusy(true);
    try {
      await auth[action](email, password);
      setPassword("");
    } catch {
      // The hook exposes a human-readable error in the banner below.
    } finally {
      setBusy(false);
    }
  };

  return (
    <section
      className="rounded-xl border border-slate-800 bg-slate-900/40 px-4 py-3"
      aria-label="Account"
    >
      {auth.isSignedIn ? (
        <div className="flex flex-wrap items-center justify-between gap-3">
          <p className="text-sm text-slate-300">
            Signed in as <span className="font-medium text-slate-100">{auth.email}</span>
          </p>
          <button
            type="button"
            onClick={() => void auth.signOut()}
            className="rounded-lg border border-slate-700 px-3 py-2 text-sm text-slate-200 transition hover:border-slate-500 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-sky-400"
          >
            Sign out
          </button>
        </div>
      ) : (
        <form
          className="flex flex-wrap items-end gap-3"
          onSubmit={(event) => {
            event.preventDefault();
            void submit("signIn");
          }}
        >
          <label className="flex min-w-[220px] flex-1 flex-col gap-1 text-xs text-slate-400">
            Email
            <input
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 placeholder-slate-500 focus-visible:outline focus-visible:outline-2 focus-visible:outline-sky-400"
            />
          </label>
          <label className="flex min-w-[180px] flex-1 flex-col gap-1 text-xs text-slate-400">
            Password
            <input
              type="password"
              autoComplete="current-password"
              required
              minLength={6}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 placeholder-slate-500 focus-visible:outline focus-visible:outline-2 focus-visible:outline-sky-400"
            />
          </label>
          <button
            type="submit"
            disabled={busy}
            className="rounded-lg bg-sky-500 px-4 py-2 text-sm font-semibold text-slate-950 transition hover:bg-sky-400 disabled:cursor-not-allowed disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-sky-300"
          >
            {busy ? "Working…" : "Sign in"}
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() => void submit("register")}
            className="rounded-lg border border-slate-700 px-4 py-2 text-sm text-slate-200 transition hover:border-slate-500 disabled:cursor-not-allowed disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-sky-400"
          >
            Create account
          </button>
        </form>
      )}
      {auth.error ? (
        <p role="alert" className="mt-2 text-xs text-rose-300">
          {auth.error}
        </p>
      ) : null}
    </section>
  );
}

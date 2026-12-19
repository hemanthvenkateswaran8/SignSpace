import type { ErrorMessage } from "@/lib/types";

export interface ErrorBannerProps {
  error: ErrorMessage | null;
  onRetry?: () => void;
}

const MODEL_UNAVAILABLE_TEXT = "Recognition models are not loaded on the server yet";

export function ErrorBanner({ error, onRetry }: ErrorBannerProps) {
  if (!error) return null;

  const isModelUnavailable = error.code === "model_unavailable";
  const title = isModelUnavailable ? MODEL_UNAVAILABLE_TEXT : error.message;
  const detail =
    isModelUnavailable && error.message !== MODEL_UNAVAILABLE_TEXT ? error.message : null;

  return (
    <div
      role="alert"
      className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-100"
    >
      <div className="flex items-start gap-3">
        <svg
          aria-hidden="true"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth={1.8}
          strokeLinecap="round"
          className="mt-0.5 h-5 w-5 shrink-0 text-rose-300"
        >
          <path d="M12 9v4" />
          <path d="M12 17h.01" />
          <path d="M10.3 4.3 3.5 17a2 2 0 0 0 1.7 3h13.6a2 2 0 0 0 1.7-3L13.7 4.3a2 2 0 0 0-3.4 0Z" />
        </svg>
        <div className="min-w-0 flex-1">
          <p className="font-semibold leading-snug">{title}</p>
          {detail && <p className="mt-1 text-rose-200/80">{detail}</p>}
          {onRetry && (
            <button
              type="button"
              onClick={onRetry}
              className="mt-3 inline-flex items-center rounded-lg border border-rose-400/40 bg-rose-500/15 px-3 py-1.5 text-xs font-semibold text-rose-100 transition-colors hover:bg-rose-500/25"
            >
              Try again
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

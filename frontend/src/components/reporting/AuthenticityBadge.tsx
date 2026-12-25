import React from "react";
import { AlertTriangle, CheckCircle2, ShieldAlert } from "lucide-react";
import type { AuthenticityResult } from "../../types/api";

interface AuthenticityBadgeProps {
  authenticity?: AuthenticityResult;
}

const statusStyles = {
  verified: {
    label: "Verified Live Evidence",
    classes: "border-emerald-200 bg-emerald-50 text-[#059669]",
    icon: CheckCircle2,
  },
  needs_review: {
    label: "Needs Review",
    classes: "border-amber-200 bg-amber-50 text-[#D97706]",
    icon: AlertTriangle,
  },
  rejected: {
    label: "Flagged — Possible Spoof",
    classes: "border-red-200 bg-red-50 text-[#DC2626]",
    icon: ShieldAlert,
  },
} as const;

function riskLabel(risk?: "low" | "medium" | "high") {
  if (risk === "high") return "High";
  if (risk === "medium") return "Review";
  return "Low";
}

export const AuthenticityBadge: React.FC<AuthenticityBadgeProps> = ({ authenticity }) => {
  if (!authenticity) return null;

  const verdict = authenticity.verdict ?? "needs_review";
  const status = statusStyles[verdict];
  const StatusIcon = status.icon;
  const mismatch = authenticity.location_mismatch_km;
  const gpsLabel =
    mismatch == null
      ? "No EXIF"
      : mismatch > 2
        ? "Mismatch"
        : mismatch > 0.2
          ? "Review"
          : "Matched";

  return (
    <section
      aria-label="Evidence authenticity checks"
      className="rounded-2xl border border-[#E2E8F0] bg-white p-4 sm:p-5"
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-wide text-[#64748B]">Evidence Authenticity</p>
          <div className={`mt-2 inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-bold ${status.classes}`}>
            <StatusIcon className="h-3.5 w-3.5" aria-hidden="true" />
            {status.label}
          </div>
        </div>
        <div className="text-right">
          <p className="text-[11px] font-semibold text-[#64748B]">Authenticity score</p>
          <p className="mt-1 text-2xl font-extrabold tabular-nums text-[#0F172A]">
            {typeof authenticity.score === "number" ? authenticity.score : "—"}<span className="text-sm text-[#64748B]">/100</span>
          </p>
        </div>
      </div>

      <div className="mt-4 flex flex-wrap gap-2 text-[11px] font-semibold">
        <span className="rounded-full border border-[#E2E8F0] bg-[#F8FAFC] px-2.5 py-1 text-[#0F172A]">
          AI-Gen Check: {riskLabel(authenticity.ai_generated_risk)}
        </span>
        <span className="rounded-full border border-[#E2E8F0] bg-[#F8FAFC] px-2.5 py-1 text-[#0F172A]">
          Screen Recapture: {riskLabel(authenticity.screen_recapture_risk)}
        </span>
        {authenticity.watermark_detected ? (
          <span className="rounded-full border border-red-200 bg-red-50 px-2.5 py-1 text-[#DC2626]">
            Watermark Detected
          </span>
        ) : null}
        <span className="rounded-full border border-[#E2E8F0] bg-[#F8FAFC] px-2.5 py-1 text-[#0F172A]">
          GPS Match: {gpsLabel}
        </span>
      </div>

      {authenticity.risk_flags?.length ? (
        <details className="mt-3 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] px-3 py-2">
          <summary className="cursor-pointer text-xs font-semibold text-[#0F172A]">
            View authenticity warnings ({authenticity.risk_flags.length})
          </summary>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-[#64748B]">
            {authenticity.risk_flags.map((flag, index) => (
              <li key={`${flag}-${index}`}>{flag}</li>
            ))}
          </ul>
        </details>
      ) : null}

      {authenticity.forensic_reasons?.length ? (
        <div className="mt-3 text-xs text-[#64748B]">
          <p className="font-semibold text-[#0F172A]">Forensic reasons</p>
          <p className="mt-1">{authenticity.forensic_reasons.join("; ")}</p>
        </div>
      ) : null}
    </section>
  );
};

import type { ReactNode } from "react";
import { BrandLogo } from "../BrandLogo";

interface AuthCardProps {
  title: string;
  subtitle: string;
  children: ReactNode;
  footer?: ReactNode;
}

/**
 * Glassmorphism card container featuring centralized CivicX branding.
 */
export function AuthCard({ title, subtitle, children, footer }: AuthCardProps) {
  return (
    <section
      aria-label={title}
      className="animate-auth-enter w-full max-w-[424px] rounded-2xl border border-[#E2E8F0] bg-white/95 backdrop-blur-md shadow-[0_12px_36px_-22px_rgba(15,23,42,.32)] p-5 sm:px-7 sm:py-6 transition-all"
    >
      <div className="flex flex-col items-center text-center">
        <BrandLogo size="auth" showTagline taglineClassName="mt-1 text-[11px] font-medium text-slate-500" />

        <h1 className="mt-3.5 text-[22px] sm:text-2xl font-bold tracking-[-0.025em] text-[#0F172A]">
          {title}
        </h1>
        <p className="mt-1 text-[13px] text-[#64748B] leading-snug max-w-xs">{subtitle}</p>
      </div>

      <div className="mt-4 sm:mt-5">{children}</div>

      {footer ? <div className="mt-4 pt-4 border-t border-[#E2E8F0]">{footer}</div> : null}
    </section>
  );
}

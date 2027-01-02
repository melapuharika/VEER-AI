import { ShieldAlert } from 'lucide-react';

export function DisclaimerBanner() {
  return (
    <aside
      aria-label="Medical information disclaimer"
      className="border-b border-[var(--color-navy-800)] bg-[var(--color-navy-950)] px-4 py-2 text-center text-xs text-[#e2e8f0]"
    >
      <span className="inline-flex items-center justify-center gap-1.5">
        <ShieldAlert className="h-3.5 w-3.5 shrink-0 text-[#93c5fd]" aria-hidden="true" />
        <span>
          <strong className="font-semibold text-white">Safety Notice:</strong> VEER AI is an
          informational platform foundation — not a diagnostic tool, medical device, or substitute
          for licensed healthcare professionals.
        </span>
      </span>
    </aside>
  );
}

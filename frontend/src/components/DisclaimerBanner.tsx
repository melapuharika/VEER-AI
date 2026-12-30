export function DisclaimerBanner() {
  return (
    <aside
      aria-label="Medical information disclaimer"
      className="border-b border-[var(--color-status-warning-border)] bg-[var(--color-status-warning-bg)] px-4 py-2 text-center text-xs text-[var(--color-status-warning-text)]"
    >
      <strong>Safety Notice:</strong> VEER AI is an informational platform foundation, not a
      diagnostic tool, medical device, or substitute for licensed healthcare professionals.
    </aside>
  );
}

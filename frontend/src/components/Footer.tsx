export function Footer() {
  return (
    <footer className="border-t border-[var(--color-border)] bg-white py-6 text-xs text-[var(--color-text-muted)]">
      <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-2 px-4 sm:flex-row sm:px-6">
        <p>© {new Date().getFullYear()} VEER AI — Engineering Foundation (Phase 1)</p>
        <p>Not a diagnostic service. Always consult a licensed healthcare professional.</p>
      </div>
    </footer>
  );
}

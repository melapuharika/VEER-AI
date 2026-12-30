export function formatUtcDateTime(iso: string | null | undefined): string {
  if (!iso) return 'Not available';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return 'Invalid date';
  return `${date.toISOString().slice(0, 19).replace('T', ' ')} UTC`;
}

export function formatUtcDate(iso: string | null | undefined): string {
  if (!iso) return 'Not available';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return 'Invalid date';
  return date.toISOString().slice(0, 10);
}

export function getInitials(displayName?: string | null, email?: string | null): string {
  const source = (displayName?.trim() || email?.split('@')[0] || 'U').trim();
  const words = source.split(/\s+/).filter(Boolean);
  if (words.length >= 2) {
    const first = words[0]?.[0] ?? '';
    const second = words[1]?.[0] ?? '';
    return `${first}${second}`.toUpperCase();
  }
  return source.slice(0, 2).toUpperCase();
}

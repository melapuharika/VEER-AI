/**
 * Restrict post-authentication redirect targets strictly to internal app paths
 * to prevent open-redirect vulnerabilities.
 */
const ALLOWED_REDIRECT_PREFIXES = [
  '/dashboard',
  '/profile',
  '/settings',
  '/privacy-consents',
  '/documents',
  '/assistant',
];

export function sanitizeRedirectPath(candidate: string | undefined | null): string {
  if (!candidate || typeof candidate !== 'string') {
    return '/dashboard';
  }
  const trimmed = candidate.trim();
  if (!trimmed.startsWith('/') || trimmed.startsWith('//') || trimmed.includes('\\')) {
    return '/dashboard';
  }
  const isAllowed = ALLOWED_REDIRECT_PREFIXES.some(
    (prefix) => trimmed === prefix || trimmed.startsWith(`${prefix}?`) || trimmed.startsWith(`${prefix}/`),
  );
  return isAllowed ? trimmed : '/dashboard';
}

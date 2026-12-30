export const MIN_PASSWORD_LENGTH = 12;
export const MAX_PASSWORD_LENGTH = 128;

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export interface PasswordRuleStatus {
  id: string;
  label: string;
  satisfied: boolean;
}

export function validateEmail(email: string): string | null {
  const trimmed = email.trim();
  if (!trimmed) return 'Email address is required.';
  if (trimmed.length > 254 || !EMAIL_RE.test(trimmed)) {
    return 'Enter a valid email address.';
  }
  return null;
}

export function getPasswordRules(password: string, email = ''): PasswordRuleStatus[] {
  const hasLength = password.length >= MIN_PASSWORD_LENGTH && password.length <= MAX_PASSWORD_LENGTH;
  const categories =
    Number(/[A-Z]/.test(password)) +
    Number(/[a-z]/.test(password)) +
    Number(/\d/.test(password)) +
    Number(/[^A-Za-z0-9\s]/.test(password));
  const localPart = email.includes('@') ? (email.split('@')[0] ?? '').trim().toLowerCase() : '';
  const noEmailPart =
    localPart.length < 4 || !password.toLowerCase().includes(localPart);

  return [
    {
      id: 'length',
      label: `Between ${MIN_PASSWORD_LENGTH} and ${MAX_PASSWORD_LENGTH} characters`,
      satisfied: hasLength,
    },
    {
      id: 'variety',
      label: 'At least 3 of: uppercase, lowercase, number, symbol',
      satisfied: categories >= 3,
    },
    {
      id: 'distinct',
      label: 'At least 5 distinct characters',
      satisfied: new Set(password).size >= 5,
    },
    {
      id: 'email',
      label: 'Does not contain your email username',
      satisfied: noEmailPart,
    },
  ];
}

export function validatePasswordForRegistration(password: string, email = ''): string | null {
  if (!password) return 'Password is required.';
  const failing = getPasswordRules(password, email).find((rule) => !rule.satisfied);
  return failing ? `Password requirement not met: ${failing.label}.` : null;
}

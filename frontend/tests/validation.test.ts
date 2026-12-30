import { describe, expect, it } from 'vitest';
import {
  getPasswordRules,
  validateEmail,
  validatePasswordForRegistration,
} from '../src/utils/validation';

describe('validation utilities', () => {
  it('validates email addresses', () => {
    expect(validateEmail('')).toBe('Email address is required.');
    expect(validateEmail('not-an-email')).toBe('Enter a valid email address.');
    expect(validateEmail('patient@example.com')).toBeNull();
  });

  it('enforces registration password rules', () => {
    expect(validatePasswordForRegistration('StrongPass!2026', 'alex@example.com')).toBeNull();
    expect(validatePasswordForRegistration('short1!', 'alex@example.com')).not.toBeNull();
    expect(validatePasswordForRegistration('AlexStrong!2026', 'alex@example.com')).not.toBeNull();

    const rules = getPasswordRules('lowercaseonlylong', 'user@example.com');
    const variety = rules.find((r) => r.id === 'variety');
    expect(variety?.satisfied).toBe(false);
  });
});

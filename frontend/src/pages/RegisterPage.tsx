import { useMemo, useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Alert } from '../components/Alert';
import { Button } from '../components/Button';
import { Card } from '../components/Card';
import { Input } from '../components/Input';
import { useAuth } from '../hooks/useAuth';
import { ApiError } from '../services/apiClient';
import {
  getPasswordRules,
  validateEmail,
  validatePasswordForRegistration,
} from '../utils/validation';

export function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [displayName, setDisplayName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [acceptTerms, setAcceptTerms] = useState(false);
  const [acceptPrivacy, setAcceptPrivacy] = useState(false);
  const [acknowledgeAi, setAcknowledgeAi] = useState(false);

  const [errors, setErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const passwordRules = useMemo(() => getPasswordRules(password, email), [password, email]);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setFormError(null);

    const nextErrors: Record<string, string> = {};
    if (!displayName.trim()) {
      nextErrors.displayName = 'Display name is required.';
    } else if (displayName.trim().length > 120) {
      nextErrors.displayName = 'Display name must be at most 120 characters.';
    }

    const emailErr = validateEmail(email);
    if (emailErr) nextErrors.email = emailErr;

    const pwErr = validatePasswordForRegistration(password, email);
    if (pwErr) nextErrors.password = pwErr;

    if (confirmPassword !== password) {
      nextErrors.confirmPassword = 'Passwords do not match.';
    }

    if (!acceptTerms || !acceptPrivacy || !acknowledgeAi) {
      nextErrors.consents =
        'You must accept the terms, privacy policy, and non-diagnostic notice to continue.';
    }

    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) {
      return;
    }

    setSubmitting(true);
    try {
      await register({
        display_name: displayName.trim(),
        email: email.trim().toLowerCase(),
        password,
        accept_terms: acceptTerms,
        accept_privacy: acceptPrivacy,
        acknowledge_ai_disclaimer: acknowledgeAi,
      });
      navigate('/dashboard', { replace: true });
    } catch (error) {
      if (error instanceof ApiError) {
        const detailsMsg = error.details?.[0]?.message;
        setFormError(detailsMsg ? `${error.message} ${detailsMsg}` : error.message);
      } else {
        setFormError('Unable to reach the server. Please verify the API is running and retry.');
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Card className="space-y-6">
      <div className="space-y-1.5">
        <h1 className="text-2xl font-bold tracking-tight text-[var(--color-text-primary)]">
          Create your VEER AI account
        </h1>
        <p className="text-sm text-[var(--color-text-secondary)]">
          Phase 1 accounts store only basic identity and consent preferences — no medical records.
        </p>
      </div>

      {formError && (
        <Alert variant="error" title="Registration failed">
          {formError}
        </Alert>
      )}

      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        <Input
          label="Display name"
          type="text"
          name="displayName"
          autoComplete="name"
          value={displayName}
          onChange={(e) => {
            setDisplayName(e.target.value);
            if (errors.displayName) setErrors((prev) => ({ ...prev, displayName: '' }));
          }}
          error={errors.displayName || null}
          placeholder="Your preferred name"
          required
        />

        <Input
          label="Email address"
          type="email"
          name="email"
          autoComplete="email"
          value={email}
          onChange={(e) => {
            setEmail(e.target.value);
            if (errors.email) setErrors((prev) => ({ ...prev, email: '' }));
          }}
          error={errors.email || null}
          placeholder="you@example.com"
          required
        />

        <div className="space-y-2">
          <Input
            label="Password"
            type="password"
            name="password"
            autoComplete="new-password"
            value={password}
            onChange={(e) => {
              setPassword(e.target.value);
              if (errors.password) setErrors((prev) => ({ ...prev, password: '' }));
            }}
            error={errors.password || null}
            required
          />
          <ul className="space-y-1 text-xs text-[var(--color-text-muted)]" aria-label="Password rules">
            {passwordRules.map((rule) => (
              <li
                key={rule.id}
                className={
                  rule.satisfied ? 'text-[var(--color-status-success-text)]' : undefined
                }
              >
                <span aria-hidden="true" className="mr-1.5">
                  {rule.satisfied ? '✓' : '○'}
                </span>
                {rule.label}
              </li>
            ))}
          </ul>
        </div>

        <Input
          label="Confirm password"
          type="password"
          name="confirmPassword"
          autoComplete="new-password"
          value={confirmPassword}
          onChange={(e) => {
            setConfirmPassword(e.target.value);
            if (errors.confirmPassword) {
              setErrors((prev) => ({ ...prev, confirmPassword: '' }));
            }
          }}
          error={errors.confirmPassword || null}
          required
        />

        <fieldset className="space-y-2.5 rounded-lg border border-[var(--color-border)] bg-[var(--color-bg-subtle)] p-3.5">
          <legend className="px-1 text-xs font-semibold text-[var(--color-text-primary)]">
            Required acknowledgements
          </legend>

          <label className="flex items-start gap-2.5 text-xs text-[var(--color-text-secondary)]">
            <input
              type="checkbox"
              className="mt-0.5 h-4 w-4 rounded border-[var(--color-border-strong)] accent-[var(--color-brand-primary)]"
              checked={acceptTerms}
              onChange={(e) => {
                setAcceptTerms(e.target.checked);
                if (errors.consents) setErrors((prev) => ({ ...prev, consents: '' }));
              }}
            />
            <span>I agree to the VEER AI Terms of Service (v1.0.0).</span>
          </label>

          <label className="flex items-start gap-2.5 text-xs text-[var(--color-text-secondary)]">
            <input
              type="checkbox"
              className="mt-0.5 h-4 w-4 rounded border-[var(--color-border-strong)] accent-[var(--color-brand-primary)]"
              checked={acceptPrivacy}
              onChange={(e) => {
                setAcceptPrivacy(e.target.checked);
                if (errors.consents) setErrors((prev) => ({ ...prev, consents: '' }));
              }}
            />
            <span>I acknowledge the Privacy Policy (v1.0.0).</span>
          </label>

          <label className="flex items-start gap-2.5 text-xs text-[var(--color-text-secondary)]">
            <input
              type="checkbox"
              className="mt-0.5 h-4 w-4 rounded border-[var(--color-border-strong)] accent-[var(--color-brand-primary)]"
              checked={acknowledgeAi}
              onChange={(e) => {
                setAcknowledgeAi(e.target.checked);
                if (errors.consents) setErrors((prev) => ({ ...prev, consents: '' }));
              }}
            />
            <span>
              I understand VEER AI is not an autonomous diagnostic system and does not replace
              licensed medical professionals.
            </span>
          </label>

          {errors.consents && (
            <p role="alert" className="text-xs font-medium text-[#b91c1c]">
              {errors.consents}
            </p>
          )}
        </fieldset>

        <Button type="submit" fullWidth size="lg" loading={submitting}>
          Create account
        </Button>
      </form>

      <p className="text-center text-sm text-[var(--color-text-secondary)]">
        Already have an account?{' '}
        <Link
          to="/login"
          className="font-medium text-[var(--color-brand-primary)] hover:underline"
        >
          Sign in
        </Link>
      </p>
    </Card>
  );
}

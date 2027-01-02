import { useState, type FormEvent } from 'react';
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import { Alert, Button, Card, Input, PasswordInput, useToast } from '../components/ui';
import { useAuth } from '../hooks/useAuth';
import { ApiError } from '../services/apiClient';
import { sanitizeRedirectPath } from '../utils/safeRedirect';
import { validateEmail } from '../utils/validation';

interface LocationState {
  from?: string;
}

export function LoginPage() {
  const { login, clearSessionExpired } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const [searchParams] = useSearchParams();

  const state = (location.state ?? null) as LocationState | null;
  const redirectTarget = sanitizeRedirectPath(state?.from);
  const wasExpired = searchParams.get('reason') === 'session_expired';

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [emailError, setEmailError] = useState<string | null>(null);
  const [passwordError, setPasswordError] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setFormError(null);

    const nextEmailError = validateEmail(email);
    const nextPasswordError = password ? null : 'Password is required.';
    setEmailError(nextEmailError);
    setPasswordError(nextPasswordError);

    if (nextEmailError || nextPasswordError) {
      return;
    }

    setSubmitting(true);
    try {
      await login({ email: email.trim().toLowerCase(), password });
      clearSessionExpired();
      showToast({
        title: 'Welcome back',
        description: 'Your authenticated session is active.',
        variant: 'success',
      });
      navigate(redirectTarget, { replace: true });
    } catch (error) {
      if (error instanceof ApiError) {
        setFormError(
          error.code === 'csrf_failed'
            ? `${error.message} Refresh the page and try again.`
            : error.message,
        );
      } else {
        setFormError('Unable to reach the server. Please verify the API is running and retry.');
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Card padding="lg" elevated className="space-y-6">
      <div className="space-y-1.5">
        <h1 className="text-2xl font-bold tracking-tight text-[var(--color-navy-900)]">
          Sign in to VEER AI
        </h1>
        <p className="text-sm text-[var(--color-text-secondary)]">
          Access your workspace preferences and privacy records.
        </p>
      </div>

      {wasExpired && !formError && (
        <Alert variant="warning" title="Session expired">
          Your session expired or was revoked. Please sign in again to continue.
        </Alert>
      )}

      {formError && (
        <Alert variant="error" title="Sign-in failed">
          {formError}
        </Alert>
      )}

      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        <Input
          label="Email address"
          type="email"
          name="email"
          autoComplete="email"
          value={email}
          onChange={(e) => {
            setEmail(e.target.value);
            if (emailError) setEmailError(null);
          }}
          error={emailError}
          placeholder="you@example.com"
          required
        />

        <PasswordInput
          label="Password"
          name="password"
          autoComplete="current-password"
          value={password}
          onChange={(e) => {
            setPassword(e.target.value);
            if (passwordError) setPasswordError(null);
          }}
          error={passwordError}
          required
        />

        <Button type="submit" variant="navy" fullWidth size="lg" loading={submitting}>
          Sign in
        </Button>
      </form>

      <p className="text-center text-sm text-[var(--color-text-secondary)]">
        Need an account?{' '}
        <Link
          to="/register"
          className="font-semibold text-[var(--color-brand-primary)] hover:underline"
        >
          Create one
        </Link>
      </p>
    </Card>
  );
}

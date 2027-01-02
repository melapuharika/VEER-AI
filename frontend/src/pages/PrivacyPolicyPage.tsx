import { Link } from 'react-router-dom';
import { Card, PageHeader } from '../components/ui';
import { CURRENT_POLICY_VERSION } from '../utils/constants';

export function PrivacyPolicyPage() {
  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <PageHeader
        title="Privacy Policy"
        description={`Policy version ${CURRENT_POLICY_VERSION} — applies to the VEER AI Phase 1 & Phase 2 foundation.`}
        breadcrumbs={[{ label: 'Home', to: '/' }, { label: 'Privacy Policy' }]}
      />

      <Card className="space-y-6 text-sm leading-relaxed text-[var(--color-text-secondary)]">
        <section className="space-y-2">
          <h2 className="text-lg font-semibold text-[var(--color-navy-900)]">
            1. Information We Collect Today
          </h2>
          <p>
            During Phase 1 and Phase 2, VEER AI collects only the minimum account metadata required
            to operate secure authentication and preferences:
          </p>
          <ul className="list-disc pl-5 space-y-1">
            <li>Email address (normalized to lowercase) and Argon2id password hash</li>
            <li>Display name, preferred language, and timezone</li>
            <li>Opaque session token HMAC digests, expiration timestamps, and sanitized User-Agent</li>
            <li>Consent decisions (policy type, version, granted status, UTC timestamp)</li>
            <li>Security audit event metadata with keyed-hashed IP addresses</li>
          </ul>
        </section>

        <section className="space-y-2">
          <h2 className="text-lg font-semibold text-[var(--color-navy-900)]">
            2. Information We Do Not Collect in Phase 2
          </h2>
          <p>
            VEER AI does <strong>not</strong> collect, store, upload, OCR, or process medical
            records, lab results, prescriptions, clinical notes, or diagnostic images in Phase 2.
          </p>
        </section>

        <section className="space-y-2">
          <h2 className="text-lg font-semibold text-[var(--color-navy-900)]">
            3. Browser Storage &amp; Cookies
          </h2>
          <p>
            Authentication relies strictly on an HttpOnly session cookie paired with a CSRF token
            cookie. Non-sensitive UI state (such as sidebar collapse preference) may be remembered
            locally in the browser. Authentication credentials are never stored in{' '}
            <code>localStorage</code> or <code>sessionStorage</code>.
          </p>
        </section>

        <section className="space-y-2">
          <h2 className="text-lg font-semibold text-[var(--color-navy-900)]">
            4. Consent, Retention &amp; Deletion
          </h2>
          <p>
            Consent records are stored as an append-only history so acknowledgements and withdrawals
            remain auditable. Self-service account deletion and automated data export workflows are
            not yet implemented in the Phase 1 backend and are planned for a later phase.
          </p>
          <p>
            Authenticated users can review and update consent records in{' '}
            <Link
              to="/privacy-consents"
              className="font-medium text-[var(--color-brand-primary)] hover:underline"
            >
              Privacy &amp; Consents
            </Link>
            .
          </p>
        </section>
      </Card>
    </div>
  );
}

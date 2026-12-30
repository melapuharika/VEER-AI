import { Card, PageHeader } from '../components/ui';
import { CURRENT_POLICY_VERSION } from '../utils/constants';

export function TermsPage() {
  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <PageHeader
        title="Terms of Service"
        description={`Version ${CURRENT_POLICY_VERSION} — governing use of the VEER AI Phase 1 & Phase 2 engineering foundation.`}
        breadcrumbs={[{ label: 'Home', to: '/' }, { label: 'Terms of Service' }]}
      />

      <Card className="space-y-6 text-sm leading-relaxed text-[var(--color-text-secondary)]">
        <section className="space-y-2">
          <h2 className="text-lg font-semibold text-[var(--color-navy-900)]">
            1. Informational Purpose Only
          </h2>
          <p>
            VEER AI is not a medical device, diagnostic tool, or prescribing service. Nothing in the
            platform constitutes medical advice, diagnosis, or treatment. Always seek the guidance of
            a licensed healthcare professional with any health questions or emergencies.
          </p>
        </section>

        <section className="space-y-2">
          <h2 className="text-lg font-semibold text-[var(--color-navy-900)]">
            2. Current Development Scope
          </h2>
          <p>
            Phase 2 provides user account management, consent logging, and frontend workspace
            previews only. Do not submit sensitive protected health information into non-clinical
            profile fields or preview forms.
          </p>
        </section>

        <section className="space-y-2">
          <h2 className="text-lg font-semibold text-[var(--color-navy-900)]">
            3. Acceptable Use &amp; Account Responsibility
          </h2>
          <p>
            Users are responsible for safeguarding their login credentials and refraining from
            unauthorized probing, automated abuse, or attempts to circumvent authentication, CSRF,
            or rate-limiting controls.
          </p>
        </section>

        <section className="space-y-2">
          <h2 className="text-lg font-semibold text-[var(--color-navy-900)]">
            4. Warranty Disclaimer
          </h2>
          <p>
            The software foundation is provided under the MIT License without warranty of any kind,
            as detailed in the repository <code>LICENSE</code> file.
          </p>
        </section>
      </Card>
    </div>
  );
}

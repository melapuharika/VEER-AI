import { ExternalLink, Mail, ShieldAlert } from 'lucide-react';
import { Alert, Card, PageHeader } from '../components/ui';
import { GITHUB_REPO_URL } from '../utils/constants';

export function ContactPage() {
  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <PageHeader
        title="Contact"
        description="Project channels and responsible reporting guidance for VEER AI."
        breadcrumbs={[{ label: 'Home', to: '/' }, { label: 'Contact' }]}
      />

      <Alert variant="warning" title="Medical Emergencies">
        VEER AI cannot respond to medical emergencies or provide urgent care. Contact your local
        emergency services or a qualified healthcare provider immediately for urgent symptoms.
      </Alert>

      <div className="grid gap-6 md:grid-cols-2">
        <Card className="space-y-3">
          <Mail className="h-5 w-5 text-[var(--color-brand-primary)]" aria-hidden="true" />
          <h2 className="text-lg font-semibold text-[var(--color-navy-900)]">Support Inbox</h2>
          <p className="text-sm leading-relaxed text-[var(--color-text-secondary)]">
            No production email support inbox has been provisioned yet for Phase 2. Please use the
            public source repository for non-sensitive technical feedback.
          </p>
          <a
            href={GITHUB_REPO_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 text-sm font-medium text-[var(--color-brand-primary)] hover:underline"
          >
            Open GitHub Repository
            <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
          </a>
        </Card>

        <Card className="space-y-3">
          <ShieldAlert className="h-5 w-5 text-[var(--color-navy-900)]" aria-hidden="true" />
          <h2 className="text-lg font-semibold text-[var(--color-navy-900)]">
            Security Reporting
          </h2>
          <p className="text-sm leading-relaxed text-[var(--color-text-secondary)]">
            Never post credentials, session tokens, API keys, or personal medical details in public
            issues. Review <code>docs/security/SECURITY.md</code> before disclosing security findings.
          </p>
        </Card>
      </div>
    </div>
  );
}

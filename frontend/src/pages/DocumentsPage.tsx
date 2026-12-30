import { ArrowRight, FileText, Lock, ScanSearch, ShieldCheck, Upload } from 'lucide-react';
import { Link } from 'react-router-dom';
import {
  Alert,
  Badge,
  Button,
  Card,
  CardDescription,
  CardHeader,
  CardTitle,
  EmptyState,
  PageHeader,
} from '../components/ui';

const PLANNED_WORKFLOW = [
  {
    step: '1',
    icon: Upload,
    title: 'Authorized Document Upload',
    description:
      'Encrypted storage with strict per-user ownership and explicit consent gating before accepting medical files.',
  },
  {
    step: '2',
    icon: ScanSearch,
    title: 'Source-Preserving Processing',
    description:
      'Future OCR and parsing stages (Phase 4+) will retain verbatim source excerpts separate from any derived summary.',
  },
  {
    step: '3',
    icon: ShieldCheck,
    title: 'Clinician Question Preparation',
    description:
      'Structured summaries oriented toward discussing verified records with licensed medical professionals.',
  },
];

export function DocumentsPage() {
  return (
    <div className="space-y-8 animate-fade-in">
      <PageHeader
        title="Document Workspace"
        description="Entry interface for VEER AI's planned medical document organization and intelligence capabilities."
        breadcrumbs={[
          { label: 'Workspace', to: '/dashboard' },
          { label: 'Documents' },
        ]}
        badge={<Badge variant="neutral">Phase 4+ Roadmap</Badge>}
      />

      <Alert variant="warning" title="Document Processing Not Active in Phase 2">
        File upload, OCR, document ingestion, medical extraction, and document storage are{' '}
        <strong>not implemented</strong> in Phase 2. Do not attempt to submit personal medical
        records anywhere on this site.
      </Alert>

      <Card>
        <EmptyState
          headingLevel="h2"
          icon={<FileText className="h-6 w-6" />}
          title="No medical documents stored"
          description="This workspace intentionally contains zero uploaded files or sample clinical records. Document ingestion requires Phase 4+ encrypted storage, privacy review, and backend processing pipelines."
          action={
            <Button variant="outline" disabled>
              Upload unavailable in Phase 2
            </Button>
          }
        />
      </Card>

      <section aria-labelledby="planned-doc-workflow" className="space-y-4">
        <h2
          id="planned-doc-workflow"
          className="text-lg font-semibold tracking-tight text-[var(--color-navy-900)]"
        >
          Planned Future Workflow
        </h2>
        <div className="grid gap-5 md:grid-cols-3">
          {PLANNED_WORKFLOW.map((stage) => {
            const Icon = stage.icon;
            return (
              <Card key={stage.step} className="space-y-3">
                <div className="flex items-center justify-between">
                  <div className="flex h-10 w-10 items-center justify-center rounded-[var(--radius-lg)] bg-[var(--color-navy-100)] text-[var(--color-navy-900)]">
                    <Icon className="h-5 w-5" aria-hidden="true" />
                  </div>
                  <Badge variant="neutral">Step {stage.step}</Badge>
                </div>
                <h3 className="text-base font-semibold text-[var(--color-navy-900)]">
                  {stage.title}
                </h3>
                <p className="text-sm leading-relaxed text-[var(--color-text-secondary)]">
                  {stage.description}
                </p>
              </Card>
            );
          })}
        </div>
      </section>

      <Card className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div className="flex items-start gap-3">
          <Lock className="mt-0.5 h-5 w-5 shrink-0 text-[var(--color-brand-primary)]" aria-hidden="true" />
          <CardHeader>
            <CardTitle className="text-base">Privacy Safeguards First</CardTitle>
            <CardDescription>
              You can review or update the optional Future Health Data Notice anytime in Privacy
              &amp; Consents.
            </CardDescription>
          </CardHeader>
        </div>
        <Link
          to="/privacy-consents"
          className="inline-flex min-h-10 shrink-0 items-center gap-1.5 rounded-[var(--radius-md)] border border-[var(--color-border-strong)] bg-white px-4 py-2 text-sm font-medium text-[var(--color-text-primary)] hover:bg-[var(--color-bg-subtle)] no-underline"
        >
          Privacy &amp; Consents
          <ArrowRight className="h-4 w-4" aria-hidden="true" />
        </Link>
      </Card>
    </div>
  );
}

import { ArrowRight, Compass, Shield, Users } from 'lucide-react';
import { Link } from 'react-router-dom';
import { Alert, Badge, Card, PageHeader } from '../components/ui';
import { APP_TAGLINE } from '../utils/constants';

export function AboutPage() {
  return (
    <div className="space-y-10">
      <PageHeader
        title="About VEER AI"
        description={APP_TAGLINE}
        breadcrumbs={[{ label: 'Home', to: '/' }, { label: 'About' }]}
        badge={<Badge variant="blue">Phase 2</Badge>}
      />

      <Alert variant="warning" title="Medical Product Boundary">
        VEER AI is an informational platform foundation. It is not an autonomous diagnostic system,
        does not prescribe medication, does not replace licensed healthcare professionals, and does
        not fabricate clinical information.
      </Alert>

      <div className="grid gap-6 md:grid-cols-3">
        <Card className="space-y-2.5">
          <Compass className="h-6 w-6 text-[var(--color-brand-primary)]" aria-hidden="true" />
          <h2 className="text-lg font-semibold text-[var(--color-navy-900)]">Our Mission</h2>
          <p className="text-sm leading-relaxed text-[var(--color-text-secondary)]">
            Make personal healthcare records calmer to organize and easier to discuss with qualified
            clinicians through clear source-first presentation and transparent AI boundaries.
          </p>
        </Card>

        <Card className="space-y-2.5">
          <Users className="h-6 w-6 text-[var(--color-brand-primary)]" aria-hidden="true" />
          <h2 className="text-lg font-semibold text-[var(--color-navy-900)]">Intended Users</h2>
          <p className="text-sm leading-relaxed text-[var(--color-text-secondary)]">
            Individuals and caregivers preparing for medical appointments who want structured
            organization, strong privacy controls, and honest distinctions between source text and
            future AI explanations.
          </p>
        </Card>

        <Card className="space-y-2.5">
          <Shield className="h-6 w-6 text-[var(--color-brand-primary)]" aria-hidden="true" />
          <h2 className="text-lg font-semibold text-[var(--color-navy-900)]">Responsible Delivery</h2>
          <p className="text-sm leading-relaxed text-[var(--color-text-secondary)]">
            Security, consent tracking, and accessibility are built in prior to enabling document
            ingestion or external AI inference models.
          </p>
        </Card>
      </div>

      <Card className="space-y-4">
        <h2 className="text-xl font-semibold text-[var(--color-navy-900)]">Phased Roadmap</h2>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4 text-sm">
          {[
            { phase: 'Phase 1', title: 'Engineering Foundation', status: 'Completed', variant: 'success' as const },
            { phase: 'Phase 2', title: 'Design System & Frontend UX', status: 'Active', variant: 'blue' as const },
            { phase: 'Phase 3+', title: 'Extended Backend Services', status: 'Planned', variant: 'neutral' as const },
            { phase: 'Phase 4+', title: 'Document & AI Intelligence', status: 'Planned', variant: 'neutral' as const },
          ].map((item) => (
            <div
              key={item.phase}
              className="rounded-[var(--radius-lg)] border border-[var(--color-border)] bg-[var(--color-bg-muted)] p-4 space-y-2"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-xs font-semibold text-[var(--color-navy-900)]">
                  {item.phase}
                </span>
                <Badge variant={item.variant}>{item.status}</Badge>
              </div>
              <p className="font-medium text-[var(--color-text-primary)]">{item.title}</p>
            </div>
          ))}
        </div>
        <div className="pt-2">
          <Link
            to="/register"
            className="inline-flex min-h-10 items-center gap-2 rounded-[var(--radius-md)] bg-[var(--color-navy-900)] px-5 py-2 text-sm font-semibold text-white hover:bg-[var(--color-navy-800)] no-underline"
          >
            Create an account
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </div>
      </Card>
    </div>
  );
}

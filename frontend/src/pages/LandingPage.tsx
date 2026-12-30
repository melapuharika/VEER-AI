import {
  ArrowRight,
  CheckCircle2,
  ChevronDown,
  FileSearch,
  Lock,
  ShieldCheck,
  Sparkles,
  UserCheck,
  Workflow,
} from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Badge, Card } from '../components/ui';
import { useAuth } from '../hooks/useAuth';
import { systemService } from '../services/systemService';
import type { HealthResponse } from '../types/api';
import { cn } from '../utils/cn';
import { APP_TAGLINE } from '../utils/constants';

type ServiceProbeState =
  | { kind: 'idle' }
  | { kind: 'online'; data: HealthResponse }
  | { kind: 'offline' };

const FEATURES = [
  {
    title: 'Healthcare information workspace',
    description:
      'A calm, structured workspace built to organize account preferences, notices, and future health records with consistent navigation and zero clutter.',
    status: 'Available now' as const,
    icon: Workflow,
  },
  {
    title: 'Secure account experience',
    description:
      'Argon2id password hashing, HttpOnly server-managed opaque sessions, session rotation on login, and session-bound CSRF protection enforced on every mutation.',
    status: 'Available now' as const,
    icon: UserCheck,
  },
  {
    title: 'Medical document intelligence',
    description:
      'Planned workflow for organizing uploaded medical PDFs and source documents with clear verbatim separation. OCR and extraction pipelines are not active in Phase 2.',
    status: 'Roadmap' as const,
    icon: FileSearch,
  },
  {
    title: 'Responsible AI assistance',
    description:
      'Provider-independent assistant interface designed for future grounded explanations that help prepare informed clinician questions — never autonomous diagnoses.',
    status: 'Roadmap' as const,
    icon: Sparkles,
  },
];

const STEPS = [
  {
    step: '01',
    title: 'Create your account',
    description:
      'Register with explicit acknowledgement of the Terms, Privacy Policy, and non-diagnostic AI disclaimer.',
    state: 'Available',
  },
  {
    step: '02',
    title: 'Set up your personal workspace',
    description:
      'Configure your display name, language, timezone, and privacy preferences inside a protected session.',
    state: 'Available',
  },
  {
    step: '03',
    title: 'Manage consent transparently',
    description:
      'Review and record consent decisions stored as an append-only UTC audit trail tied solely to your account.',
    state: 'Available',
  },
  {
    step: '04',
    title: 'Document intelligence (future phase)',
    description:
      'When document processing and AI providers are formally integrated, verified source excerpts will remain visually separated from AI explanations.',
    state: 'Planned',
  },
];

const FAQS = [
  {
    id: 'purpose',
    question: 'What is VEER AI designed to do?',
    answer:
      'VEER AI is a healthcare information intelligence platform being built in phases to help people organize personal healthcare information, review documents clearly, and prepare informed questions for licensed healthcare professionals.',
  },
  {
    id: 'diagnosis',
    question: 'Can VEER AI diagnose conditions or prescribe medication?',
    answer:
      'No. VEER AI is not an autonomous diagnostic system, medical device, or substitute for licensed medical professionals. It does not prescribe medication or fabricate clinical guidance.',
  },
  {
    id: 'data',
    question: 'What personal data is stored right now?',
    answer:
      'In Phase 1 and Phase 2, VEER AI stores only account identity (email and Argon2id password hash), non-medical profile preferences (display name, language, timezone), server-side session digests, consent records, and sanitized security audit events. Zero medical records are stored.',
  },
  {
    id: 'ai',
    question: 'Is an AI model connected in Phase 2?',
    answer:
      'No. Phase 2 delivers the frontend assistant workspace interface only. No external inference provider such as Nebius Token Factory or NVIDIA models is connected yet, and no simulated AI answers are displayed.',
  },
  {
    id: 'security',
    question: 'How is my account protected?',
    answer:
      'Authentication uses Argon2id hashing and opaque random session tokens stored exclusively as keyed HMAC-SHA256 digests in the database and delivered via HttpOnly cookies. Tokens are never saved in browser localStorage.',
  },
];

export function LandingPage() {
  const { status } = useAuth();
  const [health, setHealth] = useState<ServiceProbeState>({ kind: 'idle' });
  const [openFaq, setOpenFaq] = useState<string>(FAQS[0]?.id ?? '');

  useEffect(() => {
    const controller = new AbortController();
    systemService
      .getHealth(controller.signal)
      .then((data) => setHealth({ kind: 'online', data }))
      .catch((error: unknown) => {
        if (error instanceof DOMException && error.name === 'AbortError') return;
        setHealth({ kind: 'offline' });
      });
    return () => controller.abort();
  }, []);

  return (
    <div className="w-full">
      {/* HERO */}
      <section className="hero-surface border-b border-[var(--color-border)]">
        <div className="mx-auto grid max-w-[var(--container-xl)] items-center gap-12 px-4 py-14 sm:px-6 lg:grid-cols-12 lg:py-20">
          <div className="space-y-6 lg:col-span-7">
            <div className="flex min-h-6 flex-wrap items-center gap-2.5">
              <Badge variant="navy">Phase 2 Frontend Experience</Badge>
              {health.kind === 'idle' && (
                <Badge variant="neutral">Checking API...</Badge>
              )}
              {health.kind === 'online' && (
                <Badge variant="success" dot>
                  API v{health.data.version} online
                </Badge>
              )}
              {health.kind === 'offline' && (
                <Badge variant="warning" dot>
                  API unreachable
                </Badge>
              )}
            </div>

            <h1 className="text-4xl font-bold tracking-tight text-[var(--color-navy-900)] leading-[1.12] sm:text-5xl">
              {APP_TAGLINE}
            </h1>

            <p className="max-w-2xl text-base leading-relaxed text-[var(--color-text-secondary)] sm:text-lg">
              A calm, security-first healthcare information platform designed to help you organize
              personal records, track consent transparently, and prepare better questions for your
              clinician — without replacing professional medical judgment.
            </p>

            <div className="flex flex-col gap-3 pt-1 sm:flex-row sm:items-center">
              {status === 'authenticated' ? (
                <Link
                  to="/dashboard"
                  className="inline-flex min-h-11 items-center justify-center gap-2 rounded-[var(--radius-lg)] bg-[var(--color-navy-900)] px-6 py-2.5 text-sm font-semibold text-white hover:bg-[var(--color-navy-800)] no-underline shadow-[var(--shadow-sm)]"
                >
                  Open your workspace
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Link>
              ) : (
                <>
                  <Link
                    to="/register"
                    className="inline-flex min-h-11 items-center justify-center gap-2 rounded-[var(--radius-lg)] bg-[var(--color-navy-900)] px-6 py-2.5 text-sm font-semibold text-white hover:bg-[var(--color-navy-800)] no-underline shadow-[var(--shadow-sm)]"
                  >
                    Get started free
                    <ArrowRight className="h-4 w-4" aria-hidden="true" />
                  </Link>
                  <Link
                    to="/security"
                    className="inline-flex min-h-11 items-center justify-center gap-2 rounded-[var(--radius-lg)] border border-[var(--color-border-strong)] bg-white px-6 py-2.5 text-sm font-semibold text-[var(--color-text-primary)] hover:bg-[var(--color-bg-subtle)] no-underline"
                  >
                    Explore security posture
                  </Link>
                </>
              )}
            </div>

            <div className="flex flex-wrap gap-x-6 gap-y-2 pt-2 text-xs text-[var(--color-text-muted)]">
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-[var(--color-brand-primary)]" aria-hidden="true" />
                Argon2id &amp; HttpOnly sessions
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-[var(--color-brand-primary)]" aria-hidden="true" />
                Append-only consent audit log
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-[var(--color-brand-primary)]" aria-hidden="true" />
                Zero medical data stored in Phase 2
              </span>
            </div>
          </div>

          {/* Illustrative architectural workspace preview (zero fake clinical stats) */}
          <div className="lg:col-span-5">
            <Card elevated padding="none" className="overflow-hidden border-[var(--color-border)]">
              <div className="flex items-center justify-between border-b border-[var(--color-border)] bg-[var(--color-navy-900)] px-5 py-3.5 text-white">
                <span className="text-xs font-semibold tracking-wide uppercase">
                  Workspace Architecture Preview
                </span>
                <span className="rounded-full bg-white/15 px-2 py-0.5 text-[11px] font-medium">
                  Illustrative
                </span>
              </div>
              <div className="space-y-3 bg-[var(--color-bg-muted)] p-5">
                <div className="rounded-[var(--radius-lg)] border border-[var(--color-border)] bg-white p-4">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-semibold text-[var(--color-navy-900)]">
                      Account &amp; Session Security
                    </span>
                    <Badge variant="success">Active</Badge>
                  </div>
                  <p className="mt-1.5 text-xs leading-relaxed text-[var(--color-text-secondary)]">
                    Opaque cookie session · HMAC digest · CSRF session binding
                  </p>
                </div>

                <div className="rounded-[var(--radius-lg)] border border-[var(--color-border)] bg-white p-4">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-semibold text-[var(--color-navy-900)]">
                      Consent &amp; Privacy Center
                    </span>
                    <Badge variant="success">Active</Badge>
                  </div>
                  <p className="mt-1.5 text-xs leading-relaxed text-[var(--color-text-secondary)]">
                    Required notices tracked separately from optional future health data consent
                  </p>
                </div>

                <div className="rounded-[var(--radius-lg)] border border-dashed border-[var(--color-border-strong)] bg-white/70 p-4">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-semibold text-[var(--color-text-secondary)]">
                      Document Intelligence Pipeline
                    </span>
                    <Badge variant="neutral">Phase 4+</Badge>
                  </div>
                  <p className="mt-1.5 text-xs leading-relaxed text-[var(--color-text-muted)]">
                    Source-grounded parsing reserved for dedicated future release
                  </p>
                </div>

                <div className="rounded-[var(--radius-lg)] border border-dashed border-[var(--color-border-strong)] bg-white/70 p-4">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-semibold text-[var(--color-text-secondary)]">
                      Responsible AI Assistant
                    </span>
                    <Badge variant="blue">Interface Ready</Badge>
                  </div>
                  <p className="mt-1.5 text-xs leading-relaxed text-[var(--color-text-muted)]">
                    Fail-closed UI boundary awaiting verified backend model integration
                  </p>
                </div>
              </div>
            </Card>
          </div>
        </div>
      </section>

      {/* PRODUCT OVERVIEW */}
      <section className="mx-auto max-w-[var(--container-xl)] px-4 py-16 sm:px-6">
        <div className="grid gap-10 lg:grid-cols-12 lg:items-start">
          <div className="space-y-3 lg:col-span-5">
            <p className="text-xs font-semibold uppercase tracking-wider text-[var(--color-brand-primary)]">
              Why VEER AI
            </p>
            <h2 className="text-3xl font-bold tracking-tight text-[var(--color-navy-900)]">
              Clarity and trust before intelligence
            </h2>
          </div>
          <div className="space-y-4 text-sm leading-relaxed text-[var(--color-text-secondary)] sm:text-base lg:col-span-7">
            <p>
              Patients and caregivers frequently navigate fragmented portals, dense clinical PDFs,
              and unfamiliar medical terminology. VEER AI is engineered from the ground up to
              solve that organizational gap — starting with a verifiable, privacy-conscious
              foundation before processing a single clinical record.
            </p>
            <p>
              Every phase ships honestly: we distinguish what is live today from what belongs to
              future phases, and we never fabricate medical advice, citations, or compliance claims.
            </p>
          </div>
        </div>
      </section>

      {/* FEATURES */}
      <section
        id="features"
        aria-labelledby="features-heading"
        className="border-y border-[var(--color-border)] bg-white"
      >
        <div className="mx-auto max-w-[var(--container-xl)] px-4 py-16 sm:px-6">
          <div className="max-w-2xl space-y-3">
            <p className="text-xs font-semibold uppercase tracking-wider text-[var(--color-brand-primary)]">
              Platform Capabilities
            </p>
            <h2
              id="features-heading"
              className="text-3xl font-bold tracking-tight text-[var(--color-navy-900)]"
            >
              Built in disciplined phases
            </h2>
            <p className="text-sm leading-relaxed text-[var(--color-text-secondary)] sm:text-base">
              Available capabilities are clearly separated from planned roadmap milestones.
            </p>
          </div>

          <div className="mt-10 grid gap-6 md:grid-cols-2">
            {FEATURES.map((feature) => {
              const Icon = feature.icon;
              const isLive = feature.status === 'Available now';
              return (
                <Card key={feature.title} className="flex flex-col gap-3">
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex h-10 w-10 items-center justify-center rounded-[var(--radius-lg)] bg-[var(--color-blue-50)] text-[var(--color-blue-700)]">
                      <Icon className="h-5 w-5" aria-hidden="true" />
                    </div>
                    <Badge variant={isLive ? 'success' : 'neutral'}>{feature.status}</Badge>
                  </div>
                  <h3 className="text-lg font-semibold text-[var(--color-navy-900)]">
                    {feature.title}
                  </h3>
                  <p className="text-sm leading-relaxed text-[var(--color-text-secondary)]">
                    {feature.description}
                  </p>
                </Card>
              );
            })}
          </div>
        </div>
      </section>

      {/* HOW IT WORKS */}
      <section className="mx-auto max-w-[var(--container-xl)] px-4 py-16 sm:px-6">
        <div className="max-w-2xl space-y-3">
          <p className="text-xs font-semibold uppercase tracking-wider text-[var(--color-brand-primary)]">
            How It Works
          </p>
          <h2 className="text-3xl font-bold tracking-tight text-[var(--color-navy-900)]">
            A clear path from onboarding to future insights
          </h2>
        </div>

        <ol className="mt-10 grid list-none gap-5 p-0 m-0 sm:grid-cols-2 lg:grid-cols-4">
          {STEPS.map((item) => (
            <li
              key={item.step}
              className="rounded-[var(--radius-xl)] border border-[var(--color-border)] bg-white p-5 shadow-[var(--shadow-xs)]"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-xs font-bold text-[var(--color-brand-primary)]">
                  STEP {item.step}
                </span>
                <Badge variant={item.state === 'Available' ? 'blue' : 'neutral'}>
                  {item.state}
                </Badge>
              </div>
              <h3 className="mt-3 text-base font-semibold text-[var(--color-navy-900)]">
                {item.title}
              </h3>
              <p className="mt-1.5 text-sm leading-relaxed text-[var(--color-text-secondary)]">
                {item.description}
              </p>
            </li>
          ))}
        </ol>
      </section>

      {/* SECURITY & PRIVACY HIGHLIGHT */}
      <section className="navy-surface text-white">
        <div className="mx-auto grid max-w-[var(--container-xl)] gap-10 px-4 py-16 sm:px-6 lg:grid-cols-12 lg:items-center">
          <div className="space-y-4 lg:col-span-7">
            <div className="inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-3 py-1 text-xs font-medium text-[#dbeafe]">
              <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
              Security &amp; Privacy Architecture
            </div>
            <h2 className="text-3xl font-bold tracking-tight text-white">
              Engineered for privacy from line one
            </h2>
            <p className="max-w-2xl text-sm leading-relaxed text-[#cbd5e1] sm:text-base">
              We implement concrete engineering controls — Argon2id password hashing, HttpOnly
              opaque sessions, HMAC-digested storage, CSRF session binding, strict Content Security
              Policy, and redacted audit logging. VEER AI does not claim HIPAA, SOC 2, or ISO
              certifications at this phase.
            </p>
            <div className="pt-2">
              <Link
                to="/security"
                className="inline-flex min-h-10 items-center gap-2 rounded-[var(--radius-md)] bg-white px-5 py-2 text-sm font-semibold text-[var(--color-navy-900)] hover:bg-[#e6ecf5] no-underline"
              >
                Read security details
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:col-span-5">
            {[
              { title: 'Zero localStorage tokens', desc: 'Sessions live in HttpOnly cookies only.' },
              { title: 'Append-only consents', desc: 'Every decision recorded with UTC timestamp.' },
              { title: 'Redacted logging', desc: 'Passwords, tokens, and secrets excluded.' },
              { title: 'No medical data yet', desc: 'Phase 1/2 store account metadata only.' },
            ].map((item) => (
              <div
                key={item.title}
                className="rounded-[var(--radius-lg)] border border-white/15 bg-white/5 p-4"
              >
                <Lock className="h-4 w-4 text-[#93c5fd]" aria-hidden="true" />
                <p className="mt-2 text-sm font-semibold text-white">{item.title}</p>
                <p className="mt-1 text-xs leading-relaxed text-[#cbd5e1]">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* FAQ */}
      <section id="faq" aria-labelledby="faq-heading" className="mx-auto max-w-3xl px-4 py-16 sm:px-6">
        <div className="text-center space-y-2">
          <p className="text-xs font-semibold uppercase tracking-wider text-[var(--color-brand-primary)]">
            FAQ
          </p>
          <h2
            id="faq-heading"
            className="text-3xl font-bold tracking-tight text-[var(--color-navy-900)]"
          >
            Frequently asked questions
          </h2>
        </div>

        <div className="mt-8 divide-y divide-[var(--color-border)] rounded-[var(--radius-xl)] border border-[var(--color-border)] bg-white shadow-[var(--shadow-sm)]">
          {FAQS.map((item) => {
            const expanded = openFaq === item.id;
            const panelId = `faq-panel-${item.id}`;
            return (
              <div key={item.id}>
                <h3>
                  <button
                    type="button"
                    aria-expanded={expanded}
                    aria-controls={panelId}
                    onClick={() => setOpenFaq(expanded ? '' : item.id)}
                    className="flex w-full items-center justify-between gap-4 px-5 py-4 text-left text-sm font-semibold text-[var(--color-navy-900)] hover:bg-[var(--color-bg-muted)] cursor-pointer sm:text-base"
                  >
                    <span>{item.question}</span>
                    <ChevronDown
                      aria-hidden="true"
                      className={cn(
                        'h-4 w-4 shrink-0 text-[var(--color-text-muted)] transition-transform duration-[var(--duration-fast)]',
                        expanded && 'rotate-180',
                      )}
                    />
                  </button>
                </h3>
                {expanded && (
                  <div
                    id={panelId}
                    className="px-5 pb-5 text-sm leading-relaxed text-[var(--color-text-secondary)]"
                  >
                    {item.answer}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </section>

      {/* BOTTOM CTA */}
      <section className="border-t border-[var(--color-border)] bg-white">
        <div className="mx-auto flex max-w-[var(--container-xl)] flex-col items-center justify-between gap-6 px-4 py-14 text-center sm:px-6 lg:flex-row lg:text-left">
          <div className="space-y-1.5">
            <h2 className="text-2xl font-bold tracking-tight text-[var(--color-navy-900)]">
              Start with a secure VEER AI workspace
            </h2>
            <p className="text-sm text-[var(--color-text-secondary)]">
              Create your Phase 2 account to explore profile settings, privacy controls, and the
              assistant interface foundation.
            </p>
          </div>
          <div className="flex flex-wrap items-center justify-center gap-3">
            <Link
              to={status === 'authenticated' ? '/dashboard' : '/register'}
              className="inline-flex min-h-11 items-center gap-2 rounded-[var(--radius-lg)] bg-[var(--color-brand-primary)] px-6 py-2.5 text-sm font-semibold text-white hover:bg-[var(--color-brand-primary-hover)] no-underline"
            >
              {status === 'authenticated' ? 'Go to Dashboard' : 'Create account'}
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
            <Link
              to="/about"
              className="inline-flex min-h-11 items-center rounded-[var(--radius-lg)] border border-[var(--color-border-strong)] bg-white px-5 py-2.5 text-sm font-semibold text-[var(--color-text-primary)] hover:bg-[var(--color-bg-subtle)] no-underline"
            >
              Learn more
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}

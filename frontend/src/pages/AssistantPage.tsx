import {
  AlertTriangle,
  Bot,
  Eraser,
  FileText,
  Languages,
  RefreshCw,
  Send,
  ShieldAlert,
  Sparkles,
} from 'lucide-react';
import { useEffect, useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import {
  Alert,
  Badge,
  Button,
  Card,
  EmptyState,
  PageHeader,
  Textarea,
} from '../components/ui';
import {
  UNAVAILABLE_AI_STATUS,
  aiService,
  isRetryableAIError,
} from '../services/aiClient';
import { ApiError } from '../services/apiClient';
import { documentService } from '../services/documentService';
import type {
  AIChatRequest,
  AILanguage,
  AIMode,
  AIStatusResponse,
  AssistantTurn,
} from '../types/ai';
import type { DocumentItem } from '../types/documents';
import { formatUtcDateTime } from '../utils/date';

const MODE_OPTIONS: { value: AIMode; label: string; needsDoc?: boolean }[] = [
  { value: 'general_education', label: 'General Health Education' },
  { value: 'report_explanation', label: 'Medical Report Explanation', needsDoc: true },
  { value: 'document_summary', label: 'Document Summary', needsDoc: true },
  { value: 'document_qa', label: 'Questions About Documents', needsDoc: true },
  { value: 'terminology', label: 'Medical Terminology' },
  { value: 'health_history_summary', label: 'Health History Summary' },
  { value: 'doctor_questions', label: 'Questions for My Doctor' },
];

const LANGUAGE_OPTIONS: { value: AILanguage; label: string }[] = [
  { value: 'en', label: 'English' },
  { value: 'te', label: 'తెలుగు (Telugu)' },
];

function createTurnId(): string {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID();
  }
  return `turn-${Date.now()}-${Math.random().toString(16).slice(2, 8)}`;
}

export function AssistantPage() {
  const [providerStatus, setProviderStatus] = useState<AIStatusResponse>(UNAVAILABLE_AI_STATUS);
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [selectedDocIds, setSelectedDocIds] = useState<string[]>([]);
  const [mode, setMode] = useState<AIMode>('general_education');
  const [language, setLanguage] = useState<AILanguage>('en');
  const [turns, setTurns] = useState<AssistantTurn[]>([]);
  const [prompt, setPrompt] = useState('');
  const [sending, setSending] = useState(false);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);
  const [lastFailedRequest, setLastFailedRequest] = useState<AIChatRequest | null>(null);
  const [canRetry, setCanRetry] = useState(false);

  useEffect(() => {
    const controller = new AbortController();

    void aiService
      .getStatus(controller.signal)
      .then((status) => {
        if (!controller.signal.aborted) {
          setProviderStatus(status);
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          setProviderStatus(UNAVAILABLE_AI_STATUS);
        }
      });

    void documentService
      .listDocuments({ page: 1, pageSize: 20 }, controller.signal)
      .then((res) => {
        if (!controller.signal.aborted) {
          setDocuments(res.items);
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          setDocuments([]);
        }
      });

    return () => controller.abort();
  }, []);

  const cleanOcrDocs = documents.filter(
    (d) =>
      d.quarantine_status === 'clean' &&
      d.malware_status === 'clean' &&
      d.ocr_status === 'completed',
  );
  const maxDocs = providerStatus.max_context_documents || 5;
  const missingAiConsent = providerStatus.missing_consents.includes('ai_disclaimer');

  const toggleDocument = (docId: string) => {
    setSelectedDocIds((prev) => {
      if (prev.includes(docId)) {
        return prev.filter((id) => id !== docId);
      }
      if (prev.length >= maxDocs) {
        return prev;
      }
      return [...prev, docId];
    });
  };

  const executeChat = async (payload: AIChatRequest) => {
    setErrorBanner(null);
    setCanRetry(false);
    setLastFailedRequest(null);
    setSending(true);
    try {
      const response = await aiService.sendChat(payload);
      const nowIso = new Date().toISOString();
      setTurns((prev) => [
        ...prev,
        {
          id: createTurnId(),
          role: 'user',
          prompt: payload.prompt,
          mode: payload.mode,
          language: payload.language,
          createdAt: nowIso,
        },
        {
          id: createTurnId(),
          role: 'assistant',
          mode: response.mode,
          language: response.language,
          createdAt: new Date().toISOString(),
          response,
        },
      ]);
      setPrompt('');
    } catch (error) {
      if (error instanceof ApiError) {
        setErrorBanner(
          error.status === 404
            ? UNAVAILABLE_AI_STATUS.reason
            : error.message,
        );
        const retryable = isRetryableAIError(error);
        setCanRetry(retryable);
        if (retryable) {
          setLastFailedRequest(payload);
        }
      } else {
        setErrorBanner('The assistant service is currently unavailable.');
      }
    } finally {
      setSending(false);
    }
  };

  const handleSend = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const trimmed = prompt.trim();
    if (!trimmed) return;
    await executeChat({
      prompt: trimmed,
      mode,
      language,
      document_ids: selectedDocIds,
    });
  };

  const handleRetry = async () => {
    if (!lastFailedRequest || sending) return;
    await executeChat(lastFailedRequest);
  };

  const handleClear = () => {
    setPrompt('');
    setTurns([]);
    setErrorBanner(null);
    setCanRetry(false);
    setLastFailedRequest(null);
  };

  const activeModeOption = MODE_OPTIONS.find((item) => item.value === mode);

  return (
    <div className="space-y-6 animate-fade-in min-w-0">
      <PageHeader
        title="AI Assistant Workspace"
        description="Backend-proxied educational health assistant for Nebius Token Factory + NVIDIA Nemotron."
        breadcrumbs={[
          { label: 'Workspace', to: '/dashboard' },
          { label: 'AI Assistant' },
        ]}
        badge={
          <Badge variant={providerStatus.available ? 'success' : 'warning'} dot>
            {providerStatus.available ? 'Connected' : 'Provider not connected'}
          </Badge>
        }
      />

      <Alert
        variant={providerStatus.available ? 'info' : 'warning'}
        title="Non-Diagnostic Safety Boundary & Provider Status"
      >
        <div className="space-y-1 break-words">
          <p>{providerStatus.reason}</p>
          <p className="text-xs opacity-90">
            Educational health information only — not a diagnosis, prescription, or substitute
            for a licensed healthcare professional. Responses are returned in full after safety
            checks (streaming disabled).
            {providerStatus.available && providerStatus.model_id && (
              <>
                {' '}
                Model: <code className="font-mono break-all">{providerStatus.model_id}</code>.
              </>
            )}
          </p>
        </div>
      </Alert>

      {missingAiConsent && (
        <Alert variant="warning" title="AI disclaimer consent required">
          Active <code className="font-mono">ai_disclaimer</code> consent is required before
          submitting questions. Review and update your consent preferences on{' '}
          <Link to="/privacy-consents" className="font-semibold underline">
            Privacy &amp; Consents
          </Link>
          .
        </Alert>
      )}

      <Card padding="none" className="overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--color-border)] bg-[var(--color-bg-muted)] px-5 py-3">
          <div className="flex items-center gap-2 text-sm font-medium text-[var(--color-navy-900)] min-w-0">
            <Bot className="h-4 w-4 shrink-0 text-[var(--color-brand-primary)]" aria-hidden="true" />
            <span className="truncate">
              {providerStatus.available ? 'Educational Assistant' : 'Conversation Preview'}
            </span>
          </div>
          <Badge variant="neutral">
            {providerStatus.available ? 'Nebius Backend Proxy' : 'Unavailable (fail-closed)'}
          </Badge>
        </div>

        <div className="min-h-72 max-h-[34rem] overflow-y-auto p-5 space-y-5">
          {turns.length === 0 ? (
            <EmptyState
              headingLevel="h2"
              icon={<Sparkles className="h-6 w-6" />}
              title={
                providerStatus.available
                  ? 'Ready for an educational health question'
                  : 'AI assistant is not yet available'
              }
              description={
                providerStatus.available
                  ? 'Select a mode, choose English or Telugu, and optionally attach clean OCR-processed documents. Verbatim source excerpts and AI-generated explanations are always displayed separately.'
                  : 'Once Nebius Token Factory and a catalog-verified NVIDIA Nemotron model ID are configured on the backend, verified source excerpts and AI-generated explanations will appear clearly separated here.'
              }
            />
          ) : (
            <ul className="space-y-5 list-none p-0 m-0" aria-label="Conversation messages">
              {turns.map((turn) => {
                if (turn.role === 'user') {
                  return (
                    <li
                      key={turn.id}
                      className="ml-auto max-w-2xl rounded-[var(--radius-lg)] bg-[var(--color-navy-900)] px-4 py-3 text-sm text-white break-words"
                    >
                      <div className="mb-1 flex flex-wrap items-center justify-between gap-2 text-[11px] opacity-80">
                        <span className="font-semibold uppercase">
                          You · {turn.language === 'te' ? 'తెలుగు' : 'English'}
                        </span>
                        <span className="font-mono">{formatUtcDateTime(turn.createdAt)}</span>
                      </div>
                      <p className="whitespace-pre-wrap leading-relaxed">{turn.prompt}</p>
                    </li>
                  );
                }

                const resp = turn.response;
                if (!resp) return null;

                return (
                  <li key={turn.id} className="space-y-3 max-w-3xl">
                    {resp.emergency_escalation && resp.emergency_notice && (
                      <Alert variant="error" title="Seek immediate emergency care">
                        {resp.emergency_notice}
                      </Alert>
                    )}

                    {resp.safety_flags.includes('diagnosis_or_rx_caution') && (
                      <Alert variant="warning" title="Clinical review caution">
                        This generated explanation used strong diagnostic or treatment language.
                        Do not act on it without consulting a licensed healthcare professional.
                      </Alert>
                    )}

                    {resp.safety_flags.includes('prompt_injection_defended') && (
                      <Alert variant="info" title="Untrusted document instructions ignored">
                        Instruction-like text inside the attached input or document was treated
                        strictly as inert data.
                      </Alert>
                    )}

                    <div className="rounded-[var(--radius-lg)] border border-[var(--color-border)] bg-[var(--color-bg-muted)] p-4 text-sm text-[var(--color-text-primary)] space-y-3 break-words">
                      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                        <div className="flex flex-wrap items-center gap-2">
                          <Badge variant="blue">AI Generated</Badge>
                          <span className="font-mono text-[var(--color-text-muted)] break-all">
                            {resp.model_id}
                          </span>
                        </div>
                        <span className="font-mono text-[var(--color-text-muted)]">
                          {formatUtcDateTime(turn.createdAt)}
                        </span>
                      </div>

                      <p className="whitespace-pre-wrap leading-relaxed">{resp.content}</p>

                      <div className="border-t border-[var(--color-border)] pt-2 text-xs text-[var(--color-text-muted)] space-y-1">
                        <p>{resp.disclaimer}</p>
                        <div className="flex flex-wrap gap-x-4 gap-y-1 font-mono">
                          {resp.latency_ms !== null && <span>Latency: {resp.latency_ms} ms</span>}
                          {resp.usage?.total_tokens !== null &&
                            resp.usage?.total_tokens !== undefined && (
                              <span>Tokens: {resp.usage.total_tokens}</span>
                            )}
                          {resp.request_id && <span className="break-all">Ref: {resp.request_id}</span>}
                        </div>
                        {resp.limitations.length > 0 && (
                          <ul className="list-disc pl-4 space-y-0.5">
                            {resp.limitations.map((item) => (
                              <li key={item}>{item}</li>
                            ))}
                          </ul>
                        )}
                      </div>
                    </div>

                    {resp.source_excerpts.length > 0 && (
                      <section
                        aria-label="Verbatim source document excerpts"
                        className="rounded-[var(--radius-lg)] border border-[var(--color-border)] bg-white p-4 space-y-3"
                      >
                        <div className="flex flex-wrap items-center gap-2 text-xs font-semibold text-[var(--color-navy-900)]">
                          <FileText className="h-4 w-4 text-[var(--color-brand-primary)]" aria-hidden="true" />
                          <span>Source Document Excerpts (Unverified OCR — Verbatim)</span>
                        </div>
                        <div className="space-y-3">
                          {resp.source_excerpts.map((ex) => (
                            <blockquote
                              key={`${turn.id}-${ex.document_id}`}
                              className="m-0 rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-bg-muted)] p-3 text-xs space-y-1.5 break-words"
                            >
                              <div className="flex flex-wrap items-center justify-between gap-2 font-medium text-[var(--color-navy-900)]">
                                <span className="break-all">
                                  {ex.document_label}: {ex.original_filename}
                                </span>
                                <Badge variant="neutral">
                                  {ex.page_reference ?? 'Page marker unavailable'}
                                </Badge>
                              </div>
                              <p className="whitespace-pre-wrap text-[var(--color-text-primary)] leading-relaxed">
                                {ex.excerpt_text}
                              </p>
                              <p className="text-[11px] text-[var(--color-text-muted)]">
                                {ex.ocr_attribution_notice}
                              </p>
                            </blockquote>
                          ))}
                        </div>
                      </section>
                    )}
                  </li>
                );
              })}
            </ul>
          )}
        </div>

        <div className="border-t border-[var(--color-border)] bg-white p-5 space-y-4">
          {errorBanner && (
            <Alert variant="error" title="Assistant unavailable">
              <div className="space-y-2 break-words">
                <p>{errorBanner}</p>
                {canRetry && lastFailedRequest && (
                  <Button
                    variant="outline"
                    size="sm"
                    disabled={sending}
                    leftIcon={<RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />}
                    onClick={() => void handleRetry()}
                  >
                    Retry request
                  </Button>
                )}
              </div>
            </Alert>
          )}

          <form onSubmit={handleSend} className="space-y-4">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div className="space-y-1">
                <label
                  htmlFor="ai-mode-select"
                  className="block text-xs font-medium text-[var(--color-navy-900)]"
                >
                  Assistant mode
                </label>
                <select
                  id="ai-mode-select"
                  value={mode}
                  onChange={(e) => setMode(e.target.value as AIMode)}
                  className="w-full rounded-[var(--radius-md)] border border-[var(--color-border)] bg-white px-3 py-2 text-sm text-[var(--color-text-primary)] focus:outline-none focus:ring-2 focus:ring-[var(--color-brand-primary)]"
                >
                  {MODE_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>

              <div className="space-y-1">
                <label
                  htmlFor="ai-language-select"
                  className="flex items-center gap-1.5 text-xs font-medium text-[var(--color-navy-900)]"
                >
                  <Languages className="h-3.5 w-3.5" aria-hidden="true" />
                  Response language
                </label>
                <select
                  id="ai-language-select"
                  value={language}
                  onChange={(e) => setLanguage(e.target.value as AILanguage)}
                  className="w-full rounded-[var(--radius-md)] border border-[var(--color-border)] bg-white px-3 py-2 text-sm text-[var(--color-text-primary)] focus:outline-none focus:ring-2 focus:ring-[var(--color-brand-primary)]"
                >
                  {LANGUAGE_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {documents.length > 0 && (
              <fieldset className="rounded-[var(--radius-md)] border border-[var(--color-border)] p-3 space-y-2 min-w-0">
                <legend className="px-1 text-xs font-medium text-[var(--color-navy-900)]">
                  Attach clean documents (optional, up to {maxDocs})
                </legend>
                {cleanOcrDocs.length === 0 ? (
                  <p className="text-xs text-[var(--color-text-muted)]">
                    No clean, malware-verified documents with completed OCR are available yet.
                    Non-clean or quarantined documents cannot be sent to AI inference.
                  </p>
                ) : (
                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                    {cleanOcrDocs.map((doc) => {
                      const checked = selectedDocIds.includes(doc.id);
                      const disabled = !checked && selectedDocIds.length >= maxDocs;
                      return (
                        <label
                          key={doc.id}
                          className="flex items-start gap-2 rounded-[var(--radius-sm)] border border-[var(--color-border)] px-2.5 py-2 text-xs cursor-pointer min-w-0"
                        >
                          <input
                            type="checkbox"
                            checked={checked}
                            disabled={disabled}
                            onChange={() => toggleDocument(doc.id)}
                            className="mt-0.5 shrink-0"
                          />
                          <span className="min-w-0 break-all">
                            <span className="font-medium text-[var(--color-navy-900)]">
                              {doc.original_filename}
                            </span>
                            <span className="block text-[var(--color-text-muted)]">
                              Clean · OCR completed
                            </span>
                          </span>
                        </label>
                      );
                    })}
                  </div>
                )}
              </fieldset>
            )}

            {activeModeOption?.needsDoc && selectedDocIds.length === 0 && (
              <p className="inline-flex items-center gap-1.5 text-xs text-amber-800">
                <AlertTriangle className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                Select at least one clean OCR-processed document for {activeModeOption.label}.
              </p>
            )}

            <Textarea
              label="Prepare a question"
              placeholder={
                language === 'te'
                  ? 'ఉదాహరణ: సాధారణ రక్త పరీక్ష గురించి నా వైద్యుడిని ఏ ప్రశ్నలు అడగాలి?'
                  : 'Example: What questions could I ask my doctor about a routine blood panel?'
              }
              rows={3}
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              maxLength={providerStatus.max_input_chars}
              hint={
                providerStatus.available
                  ? 'Requests are sent via the backend proxy with active consent and safety checks.'
                  : 'Submitting verifies provider availability honestly — no fabricated reply is produced.'
              }
            />

            <div className="flex flex-wrap items-center justify-between gap-3">
              <p className="inline-flex items-center gap-1.5 text-xs text-[var(--color-text-muted)]">
                <ShieldAlert className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                Do not submit real patient records until privacy, consent, and BAA approvals are active.
              </p>

              <div className="flex items-center gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  disabled={!prompt && turns.length === 0 && !errorBanner}
                  leftIcon={<Eraser className="h-4 w-4" aria-hidden="true" />}
                  onClick={handleClear}
                >
                  Clear
                </Button>
                <Button
                  type="submit"
                  variant="navy"
                  size="sm"
                  loading={sending}
                  disabled={!prompt.trim()}
                  rightIcon={<Send className="h-4 w-4" aria-hidden="true" />}
                >
                  Send message
                </Button>
              </div>
            </div>
          </form>
        </div>
      </Card>
    </div>
  );
}

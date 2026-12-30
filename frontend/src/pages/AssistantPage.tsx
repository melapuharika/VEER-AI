import { Bot, Eraser, Send, ShieldAlert, Sparkles } from 'lucide-react';
import { useEffect, useState, type FormEvent } from 'react';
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
  AssistantUnavailableError,
  disabledAssistantAdapter,
} from '../services/aiClient';
import type { AssistantMessage, AssistantProviderStatus } from '../types/ai';
import { formatUtcDateTime } from '../utils/date';

export function AssistantPage() {
  const [providerStatus, setProviderStatus] = useState<AssistantProviderStatus | null>(null);
  const [messages, setMessages] = useState<AssistantMessage[]>([]);
  const [prompt, setPrompt] = useState('');
  const [sending, setSending] = useState(false);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);

  useEffect(() => {
    void disabledAssistantAdapter.getStatus().then(setProviderStatus);
  }, []);

  const handleSend = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const trimmed = prompt.trim();
    if (!trimmed) return;

    setErrorBanner(null);
    setSending(true);
    try {
      const reply = await disabledAssistantAdapter.sendMessage(trimmed);
      setMessages((prev) => [...prev, reply]);
      setPrompt('');
    } catch (error) {
      if (error instanceof AssistantUnavailableError) {
        setErrorBanner(error.message);
      } else {
        setErrorBanner('The assistant service is currently unavailable.');
      }
    } finally {
      setSending(false);
    }
  };

  const handleClear = () => {
    setPrompt('');
    setMessages([]);
    setErrorBanner(null);
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <PageHeader
        title="AI Assistant Workspace"
        description="Provider-independent conversation interface prepared for future backend-proxied AI integration."
        breadcrumbs={[
          { label: 'Workspace', to: '/dashboard' },
          { label: 'AI Assistant' },
        ]}
        badge={
          <Badge variant="warning" dot>
            {providerStatus?.available ? 'Connected' : 'Provider not connected'}
          </Badge>
        }
      />

      <Alert variant="warning" title="Non-Diagnostic Safety Boundary & Provider Status">
        {providerStatus?.reason ??
          'No AI provider is connected in Phase 2. This interface does not fabricate medical responses or connect directly to external model APIs.'}
      </Alert>

      <Card padding="none" className="overflow-hidden">
        <div className="flex items-center justify-between border-b border-[var(--color-border)] bg-[var(--color-bg-muted)] px-5 py-3">
          <div className="flex items-center gap-2 text-sm font-medium text-[var(--color-navy-900)]">
            <Bot className="h-4 w-4 text-[var(--color-brand-primary)]" aria-hidden="true" />
            <span>Conversation Preview</span>
          </div>
          <Badge variant="neutral">Read-only interface</Badge>
        </div>

        <div className="min-h-72 max-h-[28rem] overflow-y-auto p-5">
          {messages.length === 0 ? (
            <EmptyState
              headingLevel="h2"
              icon={<Sparkles className="h-6 w-6" />}
              title="AI assistant is not yet available"
              description="Once an approved backend AI provider (planned Nebius Token Factory + NVIDIA open-source model integration) is connected and audited, verified source context and AI-generated explanations will appear clearly separated here."
            />
          ) : (
            <ul className="space-y-4 list-none p-0 m-0" aria-label="Conversation messages">
              {messages.map((msg) => (
                <li
                  key={msg.id}
                  className={
                    msg.role === 'user'
                      ? 'ml-auto max-w-xl rounded-[var(--radius-lg)] bg-[var(--color-navy-900)] px-4 py-3 text-sm text-white'
                      : 'mr-auto max-w-xl rounded-[var(--radius-lg)] border border-[var(--color-border)] bg-[var(--color-bg-muted)] px-4 py-3 text-sm text-[var(--color-text-primary)]'
                  }
                >
                  <div className="mb-1 flex items-center justify-between gap-2 text-[11px] opacity-75">
                    <span className="font-semibold uppercase">
                      {msg.role === 'user' ? 'You' : 'AI Generated'}
                    </span>
                    <span className="font-mono">{formatUtcDateTime(msg.createdAt)}</span>
                  </div>
                  <p className="whitespace-pre-wrap leading-relaxed">{msg.content}</p>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="border-t border-[var(--color-border)] bg-white p-5 space-y-3">
          {errorBanner && (
            <Alert variant="error" title="Assistant unavailable">
              {errorBanner}
            </Alert>
          )}

          <form onSubmit={handleSend} className="space-y-3">
            <Textarea
              label="Prepare a question (preview only)"
              placeholder="Example: What questions could I ask my doctor about a routine blood panel? (Do not enter personal medical data.)"
              rows={3}
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              hint="Submitting will verify provider availability honestly — no fabricated reply will be produced."
            />

            <div className="flex flex-wrap items-center justify-between gap-3">
              <p className="inline-flex items-center gap-1.5 text-xs text-[var(--color-text-muted)]">
                <ShieldAlert className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                Never enter sensitive personal health information in Phase 2.
              </p>

              <div className="flex items-center gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  disabled={!prompt && messages.length === 0 && !errorBanner}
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

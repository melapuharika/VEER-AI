import { AlertCircle, AlertTriangle, CheckCircle2, Info, X } from 'lucide-react';
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { cn } from '../../utils/cn';
import { IconButton } from './IconButton';
import {
  ToastContext,
  type ToastContextValue,
  type ToastEntry,
  type ToastInput,
  type ToastVariant,
} from './toastContextDef';

const variantStyles: Record<ToastVariant, string> = {
  info: 'border-[var(--color-info-border)] bg-white text-[var(--color-text-primary)]',
  success: 'border-[var(--color-success-border)] bg-white text-[var(--color-text-primary)]',
  warning: 'border-[var(--color-warning-border)] bg-white text-[var(--color-text-primary)]',
  error: 'border-[var(--color-danger-border)] bg-white text-[var(--color-text-primary)]',
};

const variantIconColor: Record<ToastVariant, string> = {
  info: 'text-[var(--color-blue-600)]',
  success: 'text-[var(--color-success-solid)]',
  warning: 'text-[var(--color-warning-solid)]',
  error: 'text-[var(--color-danger-solid)]',
};

function ToastIcon({ variant }: { variant: ToastVariant }) {
  const cls = cn('mt-0.5 h-4 w-4 shrink-0', variantIconColor[variant]);
  if (variant === 'success') return <CheckCircle2 className={cls} aria-hidden="true" />;
  if (variant === 'warning') return <AlertTriangle className={cls} aria-hidden="true" />;
  if (variant === 'error') return <AlertCircle className={cls} aria-hidden="true" />;
  return <Info className={cls} aria-hidden="true" />;
}

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<ToastEntry[]>([]);
  const timersRef = useRef<Map<string, ReturnType<typeof setTimeout>>>(new Map());

  const dismissToast = useCallback((id: string) => {
    const timer = timersRef.current.get(id);
    if (timer) {
      clearTimeout(timer);
      timersRef.current.delete(id);
    }
    setToasts((prev) => prev.filter((item) => item.id !== id));
  }, []);

  const showToast = useCallback(
    ({ title, description, variant = 'info', durationMs = 5000 }: ToastInput) => {
      const id = `toast-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
      const entry: ToastEntry = { id, title, description, variant, durationMs };
      setToasts((prev) => [...prev.slice(-3), entry]);

      if (durationMs > 0) {
        const timer = setTimeout(() => dismissToast(id), durationMs);
        timersRef.current.set(id, timer);
      }
    },
    [dismissToast],
  );

  useEffect(() => {
    const timers = timersRef.current;
    return () => {
      timers.forEach((timer) => clearTimeout(timer));
      timers.clear();
    };
  }, []);

  const value = useMemo<ToastContextValue>(
    () => ({ showToast, dismissToast }),
    [showToast, dismissToast],
  );

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div
        role="region"
        aria-label="Notifications"
        className="pointer-events-none fixed bottom-4 right-4 z-[var(--z-toast)] flex w-[calc(100vw-2rem)] max-w-sm flex-col gap-2.5"
      >
        {toasts.map((toast) => (
          <div
            key={toast.id}
            role={toast.variant === 'error' ? 'alert' : 'status'}
            aria-live={toast.variant === 'error' ? 'assertive' : 'polite'}
            className={cn(
              'pointer-events-auto flex items-start gap-3 rounded-[var(--radius-lg)] border p-3.5 shadow-[var(--shadow-lg)] animate-fade-in',
              variantStyles[toast.variant],
            )}
          >
            <ToastIcon variant={toast.variant} />
            <div className="min-w-0 flex-1 space-y-0.5">
              <p className="text-sm font-semibold text-[var(--color-text-primary)]">{toast.title}</p>
              {toast.description && (
                <p className="text-xs leading-relaxed text-[var(--color-text-secondary)]">
                  {toast.description}
                </p>
              )}
            </div>
            <IconButton
              label="Dismiss notification"
              size="sm"
              onClick={() => dismissToast(toast.id)}
              icon={<X className="h-3.5 w-3.5" aria-hidden="true" />}
            />
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

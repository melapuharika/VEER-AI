import {
  Download,
  FileText,
  Lock,
  RefreshCw,
  ScanSearch,
  ShieldAlert,
  ShieldCheck,
  Trash2,
  Upload,
} from 'lucide-react';
import { useCallback, useEffect, useRef, useState, type ChangeEvent, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import {
  Alert,
  Badge,
  Button,
  Card,
  CardDescription,
  CardHeader,
  CardTitle,
  ConfirmationDialog,
  Dialog,
  EmptyState,
  ErrorState,
  PageHeader,
  Pagination,
  Skeleton,
  useToast,
} from '../components/ui';
import { ApiError } from '../services/apiClient';
import { authService } from '../services/authService';
import { documentService } from '../services/documentService';
import type {
  DocumentCapabilities,
  DocumentItem,
  DocumentOCRTextResponse,
  MalwareStatus,
  OCRStatus,
  QuarantineStatus,
} from '../types/documents';
import { formatUtcDateTime } from '../utils/date';

const PAGE_SIZE = 10;
const ALLOWED_TYPES = new Set(['application/pdf', 'image/png', 'image/jpeg']);

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function quarantineBadgeVariant(status: QuarantineStatus): 'success' | 'warning' | 'danger' {
  if (status === 'clean') return 'success';
  if (status === 'rejected') return 'danger';
  return 'warning';
}

function malwareLabel(status: MalwareStatus): string {
  switch (status) {
    case 'clean':
      return 'Clean';
    case 'infected':
      return 'Malware detected';
    case 'scanning':
      return 'Scanning';
    case 'scan_unavailable':
      return 'Scanner unavailable';
    case 'scan_error':
      return 'Scan error';
    default:
      return 'Unscanned';
  }
}

function ocrLabel(status: OCRStatus): string {
  switch (status) {
    case 'completed':
      return 'Completed';
    case 'processing':
      return 'Processing';
    case 'pending':
      return 'Pending';
    case 'failed':
      return 'Failed';
    case 'rejected':
      return 'Rejected';
    default:
      return 'Deferred';
  }
}

export function DocumentsPage() {
  const { showToast } = useToast();
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [capabilities, setCapabilities] = useState<DocumentCapabilities | null>(null);
  const [hasHealthConsent, setHasHealthConsent] = useState<boolean>(false);
  const [items, setItems] = useState<DocumentItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Upload form
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);

  // Actions
  const [busyDocId, setBusyDocId] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<DocumentItem | null>(null);
  const [deleting, setDeleting] = useState(false);
  const [ocrModal, setOcrModal] = useState<{
    filename: string;
    data: DocumentOCRTextResponse;
  } | null>(null);

  const loadWorkspace = useCallback(
    async (signal?: AbortSignal) => {
      setLoading(true);
      setError(null);
      try {
        const [caps, consents, docs] = await Promise.all([
          documentService.getCapabilities(signal),
          authService.listConsents(signal),
          documentService.listDocuments({ page, pageSize: PAGE_SIZE }, signal),
        ]);
        setCapabilities(caps);
        const latestHealth = consents.find((c) => c.consent_type === 'health_data_notice');
        setHasHealthConsent(Boolean(latestHealth?.granted));
        setItems(docs.items);
        setTotal(docs.total);
      } catch (err) {
        if (err instanceof DOMException && err.name === 'AbortError') return;
        setError(err instanceof ApiError ? err.message : 'Unable to load document workspace.');
      } finally {
        setLoading(false);
      }
    },
    [page],
  );

  useEffect(() => {
    const controller = new AbortController();
    void loadWorkspace(controller.signal);
    return () => controller.abort();
  }, [loadWorkspace]);

  const handleFileChange = (event: ChangeEvent<HTMLInputElement>) => {
    setUploadError(null);
    const file = event.target.files?.[0] ?? null;
    if (!file) {
      setSelectedFile(null);
      return;
    }
    const maxBytes = capabilities?.max_upload_bytes ?? 10_485_760;
    if (file.size === 0) {
      setUploadError('Selected file is empty.');
      setSelectedFile(null);
      return;
    }
    if (file.size > maxBytes) {
      setUploadError(`File exceeds the maximum allowed size of ${formatBytes(maxBytes)}.`);
      setSelectedFile(null);
      return;
    }
    if (!ALLOWED_TYPES.has(file.type)) {
      setUploadError('Only PDF, PNG, and JPEG files are supported.');
      setSelectedFile(null);
      return;
    }
    setSelectedFile(file);
  };

  const handleUpload = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (uploading) return;
    setUploadError(null);

    if (!hasHealthConsent) {
      setUploadError('Grant the Future Health Data Notice in Privacy & Consents before uploading.');
      return;
    }
    if (!selectedFile) {
      setUploadError('Select a PDF, PNG, or JPEG file to upload.');
      return;
    }

    setUploading(true);
    try {
      const created = await documentService.uploadDocument(selectedFile);
      setSelectedFile(null);
      if (fileInputRef.current) fileInputRef.current.value = '';
      setPage(1);
      await loadWorkspace();
      showToast({
        title:
          created.quarantine_status === 'rejected'
            ? 'Document rejected and quarantined'
            : created.quarantine_status === 'clean'
              ? 'Document uploaded and verified'
              : 'Document uploaded to quarantine',
        description:
          created.quarantine_status === 'clean'
            ? `${created.original_filename} passed malware verification.`
            : `${created.original_filename} remains withheld until malware verification passes.`,
        variant:
          created.quarantine_status === 'clean'
            ? 'success'
            : created.quarantine_status === 'rejected'
              ? 'error'
              : 'warning',
      });
    } catch (err) {
      setUploadError(
        err instanceof ApiError ? err.message : 'Unable to upload document right now.',
      );
    } finally {
      setUploading(false);
    }
  };

  const handleRetryScan = async (doc: DocumentItem) => {
    setBusyDocId(doc.id);
    try {
      const updated = await documentService.reprocessDocument(doc.id);
      await loadWorkspace();
      showToast({
        title: 'Processing attempt completed',
        description: `Status: ${updated.quarantine_status} · ${malwareLabel(updated.malware_status)}.`,
        variant: updated.quarantine_status === 'clean' ? 'success' : 'info',
      });
    } catch (err) {
      showToast({
        title: 'Could not retry processing',
        description: err instanceof ApiError ? err.message : 'Please try again later.',
        variant: 'error',
      });
    } finally {
      setBusyDocId(null);
    }
  };

  const handleDownload = async (doc: DocumentItem) => {
    if (!doc.download_allowed) return;
    setBusyDocId(doc.id);
    try {
      const blob = await documentService.downloadDocument(doc.id);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = doc.original_filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      showToast({ title: 'Download started', variant: 'info' });
    } catch (err) {
      showToast({
        title: 'Download blocked',
        description: err instanceof ApiError ? err.message : 'Unable to download document.',
        variant: 'error',
      });
    } finally {
      setBusyDocId(null);
    }
  };

  const handleViewOcr = async (doc: DocumentItem) => {
    setBusyDocId(doc.id);
    try {
      const data = await documentService.getOcrOutput(doc.id);
      setOcrModal({ filename: doc.original_filename, data });
    } catch (err) {
      showToast({
        title: 'OCR output unavailable',
        description: err instanceof ApiError ? err.message : 'Unable to retrieve OCR output.',
        variant: 'error',
      });
    } finally {
      setBusyDocId(null);
    }
  };

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await documentService.deleteDocument(deleteTarget.id);
      setDeleteTarget(null);
      await loadWorkspace();
      showToast({
        title: 'Document deleted',
        description: 'Stored file blob and active record removed.',
        variant: 'info',
      });
    } catch (err) {
      showToast({
        title: 'Delete failed',
        description: err instanceof ApiError ? err.message : 'Unable to delete document.',
        variant: 'error',
      });
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="space-y-8 animate-fade-in">
      <PageHeader
        title="Document Workspace"
        description="Upload, track quarantine & malware verification, inspect optional OCR status, and manage your private medical documents."
        breadcrumbs={[
          { label: 'Workspace', to: '/dashboard' },
          { label: 'Documents' },
        ]}
        badge={<Badge variant="blue">Phase 4 Pipeline</Badge>}
      />

      {loading && (
        <div className="space-y-4">
          <Skeleton className="h-24 w-full" label="Loading document workspace" />
          <Skeleton className="h-48 w-full" />
        </div>
      )}

      {error && (
        <ErrorState
          title="Could not load document workspace"
          description={error}
          onRetry={() => void loadWorkspace()}
        />
      )}

      {!loading && !error && (
        <>
          {/* HONEST ENVIRONMENT CAPABILITIES */}
          {capabilities && (
            <section
              aria-labelledby="capabilities-heading"
              className="grid gap-4 sm:grid-cols-3"
            >
              <h2 id="capabilities-heading" className="sr-only">
                Active Pipeline Capabilities
              </h2>
              <Card className="min-w-0 space-y-1.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold uppercase tracking-wide text-[var(--color-text-muted)]">
                    Storage
                  </span>
                  <Badge variant={capabilities.storage_encrypted ? 'success' : 'warning'}>
                    {capabilities.storage_backend === 's3' ? 'S3 (SSE)' : 'Local dev'}
                  </Badge>
                </div>
                <p className="text-xs text-[var(--color-text-secondary)]">
                  {capabilities.storage_encrypted
                    ? 'Private S3-compatible bucket with server-side encryption configured.'
                    : 'Isolated local quarantine directory (not encrypted by cloud KMS).'}
                </p>
              </Card>

              <Card className="min-w-0 space-y-1.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold uppercase tracking-wide text-[var(--color-text-muted)]">
                    Malware Scanner
                  </span>
                  <Badge
                    variant={
                      capabilities.malware_scanner_provider === 'disabled' ? 'warning' : 'success'
                    }
                  >
                    {capabilities.malware_scanner_provider === 'disabled'
                      ? 'Not configured'
                      : capabilities.malware_scanner_provider}
                  </Badge>
                </div>
                <p className="text-xs text-[var(--color-text-secondary)]">
                  {capabilities.malware_scanner_provider === 'disabled'
                    ? 'Fail-closed: uploads stay quarantined and cannot be downloaded or OCR-processed.'
                    : 'Documents must pass scanning before download or OCR execution.'}
                </p>
              </Card>

              <Card className="min-w-0 space-y-1.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold uppercase tracking-wide text-[var(--color-text-muted)]">
                    OCR Engine
                  </span>
                  <Badge variant={capabilities.ocr_provider === 'disabled' ? 'neutral' : 'blue'}>
                    {capabilities.ocr_provider === 'disabled'
                      ? 'Disabled'
                      : `${capabilities.ocr_provider} (${capabilities.ocr_languages.join('+')})`}
                  </Badge>
                </div>
                <p className="text-xs text-[var(--color-text-secondary)]">
                  {capabilities.ocr_provider === 'disabled'
                    ? 'Text extraction is deferred until an approved OCR engine is enabled.'
                    : 'OCR output is unverified and must be compared against original files.'}
                </p>
              </Card>
            </section>
          )}

          {/* CONSENT GATE */}
          {!hasHealthConsent && (
            <Alert variant="warning" title="Future Health Data Notice Required Before Upload">
              Document uploads require active opt-in consent. Review and enable{' '}
              <strong>Future Health Data Notice</strong> in{' '}
              <Link to="/privacy-consents" className="font-semibold underline">
                Privacy &amp; Consents
              </Link>{' '}
              before uploading files.
            </Alert>
          )}

          {/* UPLOAD CARD */}
          <Card className="min-w-0 space-y-4">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Upload className="h-5 w-5 shrink-0" aria-hidden="true" />
                Upload Document
              </CardTitle>
              <CardDescription>
                Accepted formats: PDF, PNG, JPEG (max{' '}
                {formatBytes(capabilities?.max_upload_bytes ?? 10_485_760)}). Files are verified
                server-side using magic-byte signatures and stored in isolated quarantine.
              </CardDescription>
            </CardHeader>

            {uploadError && <Alert variant="error">{uploadError}</Alert>}

            <form onSubmit={handleUpload} className="space-y-4" noValidate>
              <div className="space-y-1.5">
                <label
                  htmlFor="veer-doc-file"
                  className="block text-sm font-medium text-[var(--color-text-primary)]"
                >
                  Select PDF, PNG, or JPEG file
                </label>
                <input
                  ref={fileInputRef}
                  id="veer-doc-file"
                  type="file"
                  accept="application/pdf,image/png,image/jpeg"
                  disabled={!hasHealthConsent || uploading}
                  onChange={handleFileChange}
                  className="block w-full rounded-[var(--radius-md)] border border-[var(--color-border-strong)] bg-white px-3 py-2 text-sm text-[var(--color-text-primary)] file:mr-3 file:rounded-[var(--radius-sm)] file:border-0 file:bg-[var(--color-navy-900)] file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-white hover:file:bg-[var(--color-navy-800)] disabled:cursor-not-allowed disabled:opacity-60"
                />
                {selectedFile && (
                  <p className="text-xs text-[var(--color-text-secondary)]">
                    Selected: <strong>{selectedFile.name}</strong> ({formatBytes(selectedFile.size)})
                  </p>
                )}
              </div>

              <div className="flex flex-wrap items-center gap-3">
                <Button
                  type="submit"
                  variant="navy"
                  loading={uploading}
                  disabled={!hasHealthConsent || !selectedFile || uploading}
                  leftIcon={<Upload className="h-4 w-4" aria-hidden="true" />}
                >
                  {uploading ? 'Uploading & verifying…' : 'Upload to quarantine'}
                </Button>
                <span className="inline-flex items-center gap-1.5 text-xs text-[var(--color-text-muted)]">
                  <Lock className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                  Never stored in browser localStorage or public URLs
                </span>
              </div>
            </form>
          </Card>

          {/* DOCUMENT LIST */}
          <Card className="min-w-0 space-y-4">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <CardHeader className="min-w-0">
                <CardTitle>Stored Documents</CardTitle>
                <CardDescription>
                  Loaded from <code className="break-all">GET /api/v1/documents</code> ({total}{' '}
                  total).
                </CardDescription>
              </CardHeader>
              <Button
                variant="outline"
                size="sm"
                leftIcon={<RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />}
                onClick={() => void loadWorkspace()}
              >
                Refresh
              </Button>
            </div>

            {items.length === 0 ? (
              <EmptyState
                headingLevel="h3"
                icon={<FileText className="h-6 w-6" />}
                title="No documents uploaded yet"
                description="Grant consent and upload a PDF, PNG, or JPEG file above to inspect real quarantine and processing states."
              />
            ) : (
              <>
                <div className="overflow-x-auto">
                  <table className="w-full border-collapse text-left text-sm">
                    <thead>
                      <tr className="border-b border-[var(--color-border)] text-xs font-semibold uppercase tracking-wide text-[var(--color-text-muted)]">
                        <th className="py-2.5 pr-4">File</th>
                        <th className="py-2.5 pr-4">Quarantine</th>
                        <th className="py-2.5 pr-4">Malware Scan</th>
                        <th className="py-2.5 pr-4">OCR</th>
                        <th className="py-2.5 pr-4">Uploaded (UTC)</th>
                        <th className="py-2.5 text-right">Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {items.map((doc) => {
                        const isBusy = busyDocId === doc.id;
                        const canRetry =
                          doc.quarantine_status !== 'rejected' &&
                          !doc.download_allowed &&
                          doc.processing_attempts < doc.max_processing_attempts;
                        return (
                          <tr
                            key={doc.id}
                            className="border-b border-[var(--color-border)] last:border-0"
                          >
                            <td className="py-3 pr-4">
                              <p className="font-medium text-[var(--color-text-primary)] break-all">
                                {doc.original_filename}
                              </p>
                              <p className="font-mono text-xs text-[var(--color-text-muted)]">
                                {formatBytes(doc.byte_size)} · SHA-256:{' '}
                                {doc.sha256_hex.slice(0, 10)}…
                              </p>
                            </td>
                            <td className="py-3 pr-4">
                              <Badge variant={quarantineBadgeVariant(doc.quarantine_status)}>
                                {doc.quarantine_status}
                              </Badge>
                            </td>
                            <td className="py-3 pr-4">
                              <span className="inline-flex items-center gap-1.5 text-xs text-[var(--color-text-secondary)]">
                                {doc.malware_status === 'clean' ? (
                                  <ShieldCheck
                                    className="h-3.5 w-3.5 text-[var(--color-success-solid)]"
                                    aria-hidden="true"
                                  />
                                ) : (
                                  <ShieldAlert
                                    className="h-3.5 w-3.5 text-[var(--color-warning-solid)]"
                                    aria-hidden="true"
                                  />
                                )}
                                {malwareLabel(doc.malware_status)}
                              </span>
                            </td>
                            <td className="py-3 pr-4">
                              <Badge
                                variant={
                                  doc.ocr_status === 'completed'
                                    ? 'success'
                                    : doc.ocr_status === 'rejected' || doc.ocr_status === 'failed'
                                      ? 'danger'
                                      : 'neutral'
                                }
                              >
                                {ocrLabel(doc.ocr_status)}
                              </Badge>
                            </td>
                            <td className="py-3 pr-4 font-mono text-xs text-[var(--color-text-muted)] whitespace-nowrap">
                              {formatUtcDateTime(doc.created_at)}
                            </td>
                            <td className="py-3 text-right">
                              <div className="flex flex-wrap justify-end gap-1.5">
                                <Button
                                  variant="outline"
                                  size="sm"
                                  disabled={!doc.download_allowed || isBusy}
                                  title={
                                    doc.download_allowed
                                      ? 'Download verified document'
                                      : 'Withheld until malware scan marks clean'
                                  }
                                  leftIcon={<Download className="h-3.5 w-3.5" aria-hidden="true" />}
                                  onClick={() => void handleDownload(doc)}
                                >
                                  Download
                                </Button>
                                {doc.ocr_status === 'completed' && doc.download_allowed && (
                                  <Button
                                    variant="outline"
                                    size="sm"
                                    disabled={isBusy}
                                    leftIcon={
                                      <ScanSearch className="h-3.5 w-3.5" aria-hidden="true" />
                                    }
                                    onClick={() => void handleViewOcr(doc)}
                                  >
                                    OCR text
                                  </Button>
                                )}
                                {canRetry && (
                                  <Button
                                    variant="outline"
                                    size="sm"
                                    disabled={isBusy}
                                    onClick={() => void handleRetryScan(doc)}
                                  >
                                    Retry
                                  </Button>
                                )}
                                <Button
                                  variant="ghost"
                                  size="sm"
                                  disabled={isBusy}
                                  aria-label={`Delete ${doc.original_filename}`}
                                  leftIcon={<Trash2 className="h-3.5 w-3.5" aria-hidden="true" />}
                                  onClick={() => setDeleteTarget(doc)}
                                >
                                  Delete
                                </Button>
                              </div>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>

                <Pagination
                  currentPage={page}
                  totalItems={total}
                  pageSize={PAGE_SIZE}
                  onPageChange={setPage}
                />
              </>
            )}
          </Card>
        </>
      )}

      <ConfirmationDialog
        open={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        onConfirm={() => void handleConfirmDelete()}
        title={`Delete ${deleteTarget?.original_filename ?? 'document'}?`}
        description="The stored file blob will be purged and the document record removed from your workspace immediately."
        confirmLabel="Delete document"
        cancelLabel="Cancel"
        variant="danger"
        loading={deleting}
      />

      <Dialog
        open={Boolean(ocrModal)}
        onClose={() => setOcrModal(null)}
        title={`OCR Output — ${ocrModal?.filename ?? ''}`}
        description="Text extracted automatically from your verified source document."
        size="lg"
      >
        {ocrModal && (
          <div className="space-y-4">
            <Alert variant="warning" title="Verification Required">
              {ocrModal.data.attribution_notice}
            </Alert>
            <p className="text-xs text-[var(--color-text-muted)]">
              Provider: <code>{ocrModal.data.ocr_provider ?? 'unknown'}</code> · Pages:{' '}
              {ocrModal.data.ocr_page_count ?? '—'}
            </p>
            <pre className="max-h-80 overflow-auto whitespace-pre-wrap rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-bg-muted)] p-4 font-mono text-xs text-[var(--color-text-primary)]">
              {ocrModal.data.extracted_text || 'No text content returned.'}
            </pre>
          </div>
        )}
      </Dialog>
    </div>
  );
}

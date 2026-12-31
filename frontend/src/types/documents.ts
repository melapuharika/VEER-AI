export type DocumentMimeType = 'application/pdf' | 'image/png' | 'image/jpeg';
export type QuarantineStatus = 'quarantined' | 'clean' | 'rejected';
export type MalwareStatus =
  | 'unscanned'
  | 'scanning'
  | 'clean'
  | 'infected'
  | 'scan_unavailable'
  | 'scan_error';
export type OCRStatus = 'deferred' | 'pending' | 'processing' | 'completed' | 'failed' | 'rejected';
export type StorageBackend = 'local' | 's3';

export interface DocumentItem {
  id: string;
  original_filename: string;
  content_type: DocumentMimeType;
  byte_size: number;
  sha256_hex: string;
  storage_backend: StorageBackend;
  storage_encrypted: boolean;
  quarantine_status: QuarantineStatus;
  malware_status: MalwareStatus;
  malware_scanner: string | null;
  malware_scanned_at: string | null;
  ocr_status: OCRStatus;
  ocr_provider: string | null;
  ocr_confidence: number | null;
  ocr_page_count: number | null;
  ocr_error_code: string | null;
  ocr_processed_at: string | null;
  processing_attempts: number;
  max_processing_attempts: number;
  download_allowed: boolean;
  created_at: string;
  updated_at: string;
}

export interface DocumentListResponse {
  items: DocumentItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface DocumentCapabilities {
  storage_backend: StorageBackend;
  storage_encrypted: boolean;
  malware_scanner_provider: 'disabled' | 'clamd' | 'clamscan';
  malware_scan_required: boolean;
  ocr_provider: 'disabled' | 'tesseract';
  ocr_languages: string[];
  max_upload_bytes: number;
  allowed_mime_types: DocumentMimeType[];
}

export interface DocumentOCRTextResponse {
  document_id: string;
  ocr_status: OCRStatus;
  ocr_provider: string | null;
  ocr_confidence: number | null;
  ocr_page_count: number | null;
  extracted_text: string | null;
  attribution_notice: string;
}

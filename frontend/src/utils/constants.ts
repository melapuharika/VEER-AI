import type { ConsentType } from '../types/auth';

export const APP_TAGLINE = 'Transforming Healthcare Information into Intelligent Insights.';
export const CURRENT_POLICY_VERSION = '1.0.0';
export const GITHUB_REPO_URL = 'https://github.com/melapuharika/VEER-AI';

export const LANGUAGE_OPTIONS = [
  { value: 'en', label: 'English (en)' },
  { value: 'en-US', label: 'English — United States (en-US)' },
  { value: 'en-GB', label: 'English — United Kingdom (en-GB)' },
  { value: 'en-IN', label: 'English — India (en-IN)' },
  { value: 'hi', label: 'Hindi (hi)' },
  { value: 'es', label: 'Spanish (es)' },
  { value: 'fr', label: 'French (fr)' },
] as const;

export const TIMEZONE_OPTIONS = [
  { value: 'UTC', label: 'UTC (Coordinated Universal Time)' },
  { value: 'Asia/Kolkata', label: 'Asia/Kolkata (IST, UTC+5:30)' },
  { value: 'America/New_York', label: 'America/New_York (ET)' },
  { value: 'America/Chicago', label: 'America/Chicago (CT)' },
  { value: 'America/Los_Angeles', label: 'America/Los_Angeles (PT)' },
  { value: 'Europe/London', label: 'Europe/London (GMT/BST)' },
  { value: 'Europe/Berlin', label: 'Europe/Berlin (CET/CEST)' },
  { value: 'Asia/Singapore', label: 'Asia/Singapore (SGT, UTC+8)' },
  { value: 'Australia/Sydney', label: 'Australia/Sydney (AET)' },
] as const;

export interface ConsentMetadata {
  type: ConsentType;
  title: string;
  required: boolean;
  description: string;
  policyPath?: string;
}

export const CONSENT_CATALOG: readonly ConsentMetadata[] = [
  {
    type: 'terms_of_service',
    title: 'Terms of Service',
    required: true,
    description:
      'Governs access to the VEER AI informational platform foundation and acceptable account use.',
    policyPath: '/terms',
  },
  {
    type: 'privacy_policy',
    title: 'Privacy Policy',
    required: true,
    description:
      'Explains what account data is collected in Phase 1/2 (identity, preferences, consent logs) and confirms no clinical records are stored.',
    policyPath: '/privacy',
  },
  {
    type: 'ai_disclaimer',
    title: 'Non-Diagnostic AI Disclaimer',
    required: true,
    description:
      'Confirms understanding that VEER AI is not an autonomous diagnostic system, does not prescribe medication, and does not replace licensed healthcare professionals.',
  },
  {
    type: 'health_data_notice',
    title: 'Future Health Data Notice',
    required: false,
    description:
      'Optional acknowledgement covering future medical document features. Medical document uploads and processing are not active in Phase 2.',
  },
];

export const CONSENT_LABELS: Record<ConsentType, string> = {
  terms_of_service: 'Terms of Service',
  privacy_policy: 'Privacy Policy',
  health_data_notice: 'Future Health Data Notice',
  ai_disclaimer: 'Non-Diagnostic AI Disclaimer',
};

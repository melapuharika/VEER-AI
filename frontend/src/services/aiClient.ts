import type { AssistantAdapter, AssistantProviderStatus } from '../types/ai';

export class AssistantUnavailableError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'AssistantUnavailableError';
  }
}

const PHASE_2_UNAVAILABLE_STATUS: AssistantProviderStatus = {
  available: false,
  providerLabel: 'No AI provider connected',
  phase: 'phase_2_interface_only',
  reason:
    'Phase 2 provides the assistant workspace interface only. Live inference (such as future Nebius Token Factory and NVIDIA open-source model integration) is not connected yet.',
};

/**
 * Fail-closed frontend adapter prepared for future backend-proxied AI integration.
 * Never fabricates model responses, pretends providers are connected, or calls
 * third-party inference APIs directly from the browser.
 */
export const disabledAssistantAdapter: AssistantAdapter = {
  async getStatus(): Promise<AssistantProviderStatus> {
    return PHASE_2_UNAVAILABLE_STATUS;
  },

  async sendMessage(): Promise<never> {
    throw new AssistantUnavailableError(PHASE_2_UNAVAILABLE_STATUS.reason);
  },
};

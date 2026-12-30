export type AssistantRole = 'user' | 'assistant' | 'system';

export interface AssistantMessage {
  id: string;
  role: AssistantRole;
  content: string;
  createdAt: string;
  sourceLabel?: 'user_input' | 'ai_generated' | 'system_notice';
}

export interface AssistantProviderStatus {
  available: boolean;
  providerLabel: string;
  phase: 'phase_2_interface_only';
  reason: string;
}

export interface AssistantAdapter {
  getStatus: () => Promise<AssistantProviderStatus>;
  sendMessage: (prompt: string) => Promise<AssistantMessage>;
}

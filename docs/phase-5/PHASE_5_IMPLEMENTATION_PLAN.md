# VEER AI — Phase 5 Implementation Plan

| Task | Scope |
| --- | --- |
| **5.1** | Confirm active Nebius Token Factory endpoint & exact NVIDIA open-source model ID; document catalog verification |
| **5.2** | Implement `NebiusTokenFactoryProvider` (`httpx` TLS backend client, timeout, bounded token limits, safe error mapping, zero key logging) |
| **5.3** | Implement `/api/v1/ai/status` & `/api/v1/ai/chat` with consent gates, rate limiting, optional clean document context attachment & prompt-injection delimiters |
| **5.4** | Optional conversation persistence migration (`0007_ai_conversations`, strictly user-scoped, delete/export aware) |
| **5.5** | Wire `AssistantPage.tsx` & `aiClient.ts` to live endpoints with side-by-side **Source Excerpt** vs **AI Explanation** labeling |
| **5.6** | Run deterministic mocked CI tests + redacted gated live Nebius smoke test; complete independent audit & hackathon compliance pack |

**Recommended Branch:** `feat/phase-5-ai-integration` created off final Phase 4 commit (after user pushes/approves Phase 4).

# VEER AI — Phase 5 Architecture (Nebius + NVIDIA Integration)

## Interfaces Consumed From Phases 1–4

- `backend/app/services/ai_provider.py`: `AIProvider`, `AIGenerationRequest`, `AIGenerationResponse`, `AIProviderStatus`, `DisabledAIProvider`.
- `backend/app/core/config.py`: `ai_provider_enabled`, `ai_provider_name`, `nebius_api_key` (`repr=False`), `nebius_base_url`, `nebius_model_id`.
- `backend/app/models/document.py`: owner-scoped clean `MedicalDocument.ocr_extracted_text` (only when `quarantine_status == 'clean' and malware_status == 'clean'`).
- `backend/app/repositories/consent_repo.py`: active `ai_disclaimer` and (when attaching documents) `health_data_notice`.
- `frontend/src/pages/AssistantPage.tsx` & `frontend/src/services/aiClient.ts`.

## Planned Data Flow

```mermaid
flowchart LR
    UI["AssistantPage (React)"] --> API["POST /api/v1/ai/chat"]
    API --> Guards["Auth + CSRF + Rate Limit + Consents"]
    Guards --> Docs["Optional clean doc excerpt (owner-verified)"]
    Docs --> Prompt["Untrusted-data delimited prompt builder"]
    Prompt --> Nebius["NebiusTokenFactoryProvider (TLS + backend API key)"]
    Nebius --> Safety["Output safety tagger (is_ai_generated=true)"]
    Safety --> UI
```

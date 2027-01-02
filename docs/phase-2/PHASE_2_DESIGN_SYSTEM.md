# VEER AI — Phase 2 Design System

## 1. Visual Direction

Calm, trustworthy, clinical-modern aesthetic built on **refined navy**, **soft neutral white surfaces**, and **clinical blue accents** with subtle gradients and disciplined whitespace.

## 2. Token Categories (`frontend/src/styles/tokens.css`)

- **Primary (Navy):** `--color-navy-950` (`#061224`) through `--color-navy-50` (`#f2f5fa`).
- **Accent (Clinical Blue):** `--color-blue-700` (`#1e40af`) through `--color-blue-50` (`#eff6ff`).
- **Neutrals & Surfaces:** `--color-neutral-0` (`#ffffff`) through `--color-neutral-900` (`#0f172a`).
- **Semantic Status Pairs:** `success`, `warning`, `danger`, `info` with WCAG AA background/border/text pairs.
- **Text Contrast:** `--color-text-muted` tuned to `#526071` (~5.9:1 on `#f6f8fb`, ~6.4:1 on `#ffffff`) following `axe-core` contrast verification.
- **Typography:** System sans-serif & monospace stacks (zero external font requests, strictly compatible with `font-src 'self'` CSP); scale `--text-xs` (12px) → `--text-5xl` (48px), weights 400–700, line-heights `1.2`–`1.65`.
- **Spacing:** 4px grid (`--space-1`..`--space-24`).
- **Border Radii:** `--radius-xs`..`--radius-full`.
- **Elevation / Shadows:** `--shadow-xs`, `sm`, `md`, `lg`.
- **Layout & Containers:** `--container-sm`..`--container-2xl`, `--sidebar-width` (`16rem`), `--sidebar-width-collapsed` (`4.5rem`), `--topbar-height` (`4rem`).
- **Breakpoints (Reference):** `320px`, `640px`, `768px`, `1024px`, `1280px`, `1440px`.
- **Motion:** `--duration-fast` (120ms), `base` (180ms), `slow` (280ms), standard easing, full `@media (prefers-reduced-motion: reduce)` override in `global.css`.
- **Focus & Z-Index:** `--focus-ring` (`2px solid #1d4ed8`), `--z-base` (0) → `--z-skip` (100).

## 3. Iconography

Standardized on **`lucide-react`** (single uniform stroke-icon set across the entire application).

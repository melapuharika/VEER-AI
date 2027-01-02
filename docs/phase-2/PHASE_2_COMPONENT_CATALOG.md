# VEER AI — Phase 2 Component Catalog

All shared design-system components live in `frontend/src/components/ui/` and are re-exported from `index.ts`.

| # | Component | File | Key Features & Accessibility |
| --- | --- | --- | --- |
| 1 | `Button` | `Button.tsx` | 6 variants (`primary`, `navy`, `secondary`, `outline`, `ghost`, `danger`), 3 sizes, `loading` spinner + `aria-busy` |
| 2 | `IconButton` | `IconButton.tsx` | Required `label` prop mapped to `aria-label` & `title` |
| 3 | `Input` | `Input.tsx` | `forwardRef`, `FormField`, `aria-invalid`, `aria-describedby`, trailing slot |
| 4 | `PasswordInput` | `PasswordInput.tsx` | Accessible show/hide password toggle (`aria-pressed`) |
| 5 | `Textarea` | `Textarea.tsx` | `forwardRef`, `FormField`, vertical resize, error/hint linking |
| 6 | `Select` | `Select.tsx` | Styled native accessible select with chevron indicator |
| 7 | `Checkbox` | `Checkbox.tsx` | Label + optional description + `FormError` association |
| 8 | `RadioGroup` | `RadioGroup.tsx` | Semantic `fieldset` + `legend`, keyboard arrow selection |
| 9 | `Switch` | `Switch.tsx` | `role="switch"`, `aria-checked`, label & description |
| 10 | `Card` | `Card.tsx` | `Card`, `CardHeader`, `CardTitle`, `CardDescription`, `CardFooter` |
| 11 | `Badge` | `Badge.tsx` | 6 semantic variants + optional status dot |
| 12 | `Avatar` | `Avatar.tsx` | Deterministic initials, `role="img"` + `aria-label` |
| 13 | `Tooltip` | `Tooltip.tsx` | Hover/focus tooltip, `role="tooltip"`, Escape dismiss |
| 14 | `Dropdown` | `Dropdown.tsx` | `role="menu"`/`menuitem`, Arrow/Home/End/Escape, click-outside, optional `triggerLabel` (WCAG 2.5.3 safe) |
| 15 | `Dialog` | `Dialog.tsx` | `aria-modal`, focus trap, Escape close, body scroll lock, focus restoration |
| 16 | `AlertDialog` | `AlertDialog.tsx` | `Dialog` specialization with `role="alertdialog"` |
| 17 | `Tabs` | `Tabs.tsx` | `tablist`/`tab`/`tabpanel`, ArrowRight/ArrowLeft/Home/End keyboard navigation |
| 18 | `ToastProvider` / `useToast` | `Toast.tsx` | Landmark `role="region"` notifications, `aria-live="polite"`/`"assertive"`, manual dismiss |
| 19 | `Skeleton` | `Skeleton.tsx` | Reduced-motion-safe placeholder pulse |
| 20 | `Spinner` | `Spinner.tsx` | `role="status"` + screen-reader text |
| 21 | `EmptyState` | `EmptyState.tsx` | Icon, title, description, optional action |
| 22 | `ErrorState` | `ErrorState.tsx` | `role="alert"`, optional retry button |
| 23 | `LoadingState` | `LoadingState.tsx` | Centered `role="status"` calm loader |
| 24 | `PageHeader` | `PageHeader.tsx` | Breadcrumb slot, `<h1>`, badge, description, actions |
| 25 | `Breadcrumb` | `Breadcrumb.tsx` | `nav[aria-label="Breadcrumb"]`, `aria-current="page"` |
| 26 | `Pagination` | `Pagination.tsx` | Accessible Prev/Next + `aria-current="page"` range summary |
| 27 | `FormField` | `FormField.tsx` | Label, required marker, hint, `FormError` wrapper |
| 28 | `FormError` | `FormError.tsx` | `role="alert"` inline validation feedback |
| 29 | `ConfirmationDialog` | `ConfirmationDialog.tsx` | Reusable confirm/cancel modal with loading state |
| 30 | `AccessibleNavigationMenu` | `AccessibleNavigationMenu.tsx` | Horizontal/vertical/collapsed nav list, `aria-current="page"`, `sr-only` badge delimiter |
| + | `Alert` | `Alert.tsx` | Info/success/warning/error banners with semantic icons and live roles |

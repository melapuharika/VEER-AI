import { lazy, Suspense, type ReactNode } from 'react';
import { createBrowserRouter } from 'react-router-dom';
import { GuestRoute, ProtectedRoute } from '../components/RouteGuards';
import { LoadingState } from '../components/ui/LoadingState';
import { AuthLayout } from '../layouts/AuthLayout';
import { PublicLayout } from '../layouts/PublicLayout';
import { WorkspaceLayout } from '../layouts/WorkspaceLayout';

const LandingPage = lazy(() =>
  import('../pages/LandingPage').then((m) => ({ default: m.LandingPage })),
);
const AboutPage = lazy(() =>
  import('../pages/AboutPage').then((m) => ({ default: m.AboutPage })),
);
const SecurityPage = lazy(() =>
  import('../pages/SecurityPage').then((m) => ({ default: m.SecurityPage })),
);
const PrivacyPolicyPage = lazy(() =>
  import('../pages/PrivacyPolicyPage').then((m) => ({ default: m.PrivacyPolicyPage })),
);
const TermsPage = lazy(() =>
  import('../pages/TermsPage').then((m) => ({ default: m.TermsPage })),
);
const ContactPage = lazy(() =>
  import('../pages/ContactPage').then((m) => ({ default: m.ContactPage })),
);
const LoginPage = lazy(() =>
  import('../pages/LoginPage').then((m) => ({ default: m.LoginPage })),
);
const RegisterPage = lazy(() =>
  import('../pages/RegisterPage').then((m) => ({ default: m.RegisterPage })),
);
const DashboardPage = lazy(() =>
  import('../pages/DashboardPage').then((m) => ({ default: m.DashboardPage })),
);
const ProfilePage = lazy(() =>
  import('../pages/ProfilePage').then((m) => ({ default: m.ProfilePage })),
);
const PrivacyConsentsPage = lazy(() =>
  import('../pages/PrivacyConsentsPage').then((m) => ({ default: m.PrivacyConsentsPage })),
);
const SettingsPage = lazy(() =>
  import('../pages/SettingsPage').then((m) => ({ default: m.SettingsPage })),
);
const DocumentsPage = lazy(() =>
  import('../pages/DocumentsPage').then((m) => ({ default: m.DocumentsPage })),
);
const AssistantPage = lazy(() =>
  import('../pages/AssistantPage').then((m) => ({ default: m.AssistantPage })),
);
const NotFoundPage = lazy(() =>
  import('../pages/NotFoundPage').then((m) => ({ default: m.NotFoundPage })),
);

function withSuspense(node: ReactNode) {
  return <Suspense fallback={<LoadingState fullHeight message="Loading page..." />}>{node}</Suspense>;
}

export const router = createBrowserRouter([
  {
    path: '/',
    element: <PublicLayout fullBleed>{withSuspense(<LandingPage />)}</PublicLayout>,
  },
  {
    path: '/about',
    element: <PublicLayout>{withSuspense(<AboutPage />)}</PublicLayout>,
  },
  {
    path: '/security',
    element: <PublicLayout>{withSuspense(<SecurityPage />)}</PublicLayout>,
  },
  {
    path: '/privacy',
    element: <PublicLayout>{withSuspense(<PrivacyPolicyPage />)}</PublicLayout>,
  },
  {
    path: '/terms',
    element: <PublicLayout>{withSuspense(<TermsPage />)}</PublicLayout>,
  },
  {
    path: '/contact',
    element: <PublicLayout>{withSuspense(<ContactPage />)}</PublicLayout>,
  },
  {
    path: '/login',
    element: (
      <AuthLayout>
        <GuestRoute>{withSuspense(<LoginPage />)}</GuestRoute>
      </AuthLayout>
    ),
  },
  {
    path: '/register',
    element: (
      <AuthLayout>
        <GuestRoute>{withSuspense(<RegisterPage />)}</GuestRoute>
      </AuthLayout>
    ),
  },
  {
    path: '/dashboard',
    element: (
      <ProtectedRoute>
        <WorkspaceLayout>{withSuspense(<DashboardPage />)}</WorkspaceLayout>
      </ProtectedRoute>
    ),
  },
  {
    path: '/profile',
    element: (
      <ProtectedRoute>
        <WorkspaceLayout>{withSuspense(<ProfilePage />)}</WorkspaceLayout>
      </ProtectedRoute>
    ),
  },
  {
    path: '/privacy-consents',
    element: (
      <ProtectedRoute>
        <WorkspaceLayout>{withSuspense(<PrivacyConsentsPage />)}</WorkspaceLayout>
      </ProtectedRoute>
    ),
  },
  {
    path: '/settings',
    element: (
      <ProtectedRoute>
        <WorkspaceLayout>{withSuspense(<SettingsPage />)}</WorkspaceLayout>
      </ProtectedRoute>
    ),
  },
  {
    path: '/documents',
    element: (
      <ProtectedRoute>
        <WorkspaceLayout>{withSuspense(<DocumentsPage />)}</WorkspaceLayout>
      </ProtectedRoute>
    ),
  },
  {
    path: '/assistant',
    element: (
      <ProtectedRoute>
        <WorkspaceLayout>{withSuspense(<AssistantPage />)}</WorkspaceLayout>
      </ProtectedRoute>
    ),
  },
  {
    path: '*',
    element: <PublicLayout>{withSuspense(<NotFoundPage />)}</PublicLayout>,
  },
]);

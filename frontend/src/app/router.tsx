import { createBrowserRouter } from 'react-router-dom';
import { GuestRoute, ProtectedRoute } from '../components/RouteGuards';
import { AppLayout } from '../layouts/AppLayout';
import { AuthLayout } from '../layouts/AuthLayout';
import { DashboardPage } from '../pages/DashboardPage';
import { LandingPage } from '../pages/LandingPage';
import { LoginPage } from '../pages/LoginPage';
import { NotFoundPage } from '../pages/NotFoundPage';
import { RegisterPage } from '../pages/RegisterPage';

export const router = createBrowserRouter([
  {
    path: '/',
    element: (
      <AppLayout>
        <LandingPage />
      </AppLayout>
    ),
  },
  {
    path: '/login',
    element: (
      <AuthLayout>
        <GuestRoute>
          <LoginPage />
        </GuestRoute>
      </AuthLayout>
    ),
  },
  {
    path: '/register',
    element: (
      <AuthLayout>
        <GuestRoute>
          <RegisterPage />
        </GuestRoute>
      </AuthLayout>
    ),
  },
  {
    path: '/dashboard',
    element: (
      <AppLayout>
        <ProtectedRoute>
          <DashboardPage />
        </ProtectedRoute>
      </AppLayout>
    ),
  },
  {
    path: '*',
    element: (
      <AppLayout>
        <NotFoundPage />
      </AppLayout>
    ),
  },
]);

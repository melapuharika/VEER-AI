import type { ReactNode } from 'react';
import { PublicLayout } from './PublicLayout';

export function AppLayout({ children }: { children: ReactNode }) {
  return <PublicLayout>{children}</PublicLayout>;
}

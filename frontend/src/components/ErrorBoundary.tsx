import { Component, type ReactNode } from 'react';
import { Button } from './Button';
import { Card } from './Card';

interface ErrorBoundaryState {
  hasError: boolean;
}

export class ErrorBoundary extends Component<{ children: ReactNode }, ErrorBoundaryState> {
  state: ErrorBoundaryState = { hasError: false };

  static getDerivedStateFromError(): ErrorBoundaryState {
    return { hasError: true };
  }

  componentDidCatch(): void {
    // Avoid emitting sensitive state to console in production.
  }

  private handleReload = (): void => {
    this.setState({ hasError: false });
    window.location.assign('/');
  };

  render(): ReactNode {
    if (this.state.hasError) {
      return (
        <main className="flex min-h-screen items-center justify-center bg-[var(--color-bg-canvas)] p-6">
          <Card className="max-w-md text-center space-y-4">
            <h1 className="text-xl font-semibold text-[var(--color-text-primary)]">
              Something went wrong
            </h1>
            <p className="text-sm text-[var(--color-text-secondary)]">
              An unexpected interface error occurred. Please reload to return safely to the home
              page.
            </p>
            <Button onClick={this.handleReload}>Return to Home</Button>
          </Card>
        </main>
      );
    }

    return this.props.children;
  }
}

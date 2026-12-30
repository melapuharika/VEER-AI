import { Component, type ReactNode } from 'react';
import { Button } from './ui/Button';
import { Card } from './ui/Card';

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
          <Card className="max-w-md space-y-4 text-center" elevated>
            <h1 className="text-xl font-semibold text-[var(--color-text-primary)]">
              Something went wrong
            </h1>
            <p className="text-sm leading-relaxed text-[var(--color-text-secondary)]">
              An unexpected interface error occurred. Please return safely to the home page and try
              again.
            </p>
            <div className="flex justify-center">
              <Button onClick={this.handleReload}>Return to Home</Button>
            </div>
          </Card>
        </main>
      );
    }

    return this.props.children;
  }
}

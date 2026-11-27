import { Component, type ErrorInfo, type ReactNode } from 'react';

interface ErrorBoundaryProps {
  children: ReactNode;
  fallbackTitle?: string;
}

interface ErrorBoundaryState {
  hasError: boolean;
  message: string;
}

export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  state: ErrorBoundaryState = { hasError: false, message: '' };

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, message: error.message || 'Unexpected rendering error' };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('3D Viewport ErrorBoundary caught:', error, info);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="studio-empty-overlay">
          <p>{this.props.fallbackTitle || 'Unable to render 3D viewport asset cleanly.'}</p>
          <p className="small muted">{this.state.message}</p>
          <button
            type="button"
            className="btn btn--sm btn--primary"
            onClick={() => this.setState({ hasError: false, message: '' })}
          >
            Reload Viewport
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}

export default ErrorBoundary;

import type { ReactNode } from 'react';
import './dropdown.css';

/**
 * The one disclosure ("dropdown panel") in the app. Use this instead of a bare <details>.
 * Its look and its open/close animation live in ./dropdown.css, so a change there reaches every panel.
 */
export default function Disclosure(
  { summary, className, defaultOpen, children }:
  { summary: ReactNode; className?: string; defaultOpen?: boolean; children: ReactNode },
) {
  return (
    <details className={className} open={defaultOpen || undefined}>
      <summary>{summary}</summary>
      {children}
    </details>
  );
}

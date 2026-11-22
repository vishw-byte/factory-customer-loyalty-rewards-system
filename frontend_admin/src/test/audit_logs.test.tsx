import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { AuditLogsPage } from '../features/audit_logs/AuditLogsPage';

describe('Security & Integrity Documentation Feature', () => {
  it('renders security architecture and database integrity specifications', () => {
    render(<AuditLogsPage />);

    expect(
      screen.getByText('Security & Integrity Documentation')
    ).toBeInTheDocument();
    expect(
      screen.getByText('Security & Integrity Documentation (No Public REST Endpoint)')
    ).toBeInTheDocument();
    expect(
      screen.getByText('Database-Level vs. Application-Level Immutability Invariant')
    ).toBeInTheDocument();
    expect(
      screen.getByText('Packaging Code Generation Audits')
    ).toBeInTheDocument();
    expect(
      screen.getByText('Single-Refund Partial Unique Index')
    ).toBeInTheDocument();
    expect(
      screen.getByText('Security Principles & Technical Clarifications')
    ).toBeInTheDocument();
  });
});

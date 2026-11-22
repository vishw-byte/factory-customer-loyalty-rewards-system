import React from 'react';
import { Lock, Database, AlertTriangle, ShieldCheck } from 'lucide-react';
import { Card } from '../../components/ui/Card';

export const AuditLogsPage: React.FC = () => {
  const securityInvariants = [
    {
      title: 'Packaging Code Generation Audits',
      description:
        'Records administrator ID, batch ID, code quantity, client IP address, and generation timestamps in the PostgreSQL audit_logs table.',
      model: 'AuditLog.action = "GENERATE_BATCH_CODES"',
      status: 'Application Logged',
    },
    {
      title: 'Code Revocation Audits',
      description:
        'Captures operator ID, code serial number, revocation justification, and client IP address in the PostgreSQL audit_logs table.',
      model: 'AuditLog.action = "REVOKE_PRODUCT_CODE"',
      status: 'Application Logged',
    },
    {
      title: 'Order Status & Refund Audits',
      description:
        'Logs status changes (SHIPPED, DELIVERED, REJECTED), tracking numbers, and financial points refunded without logging customer shipping address.',
      model: 'AuditLog.action = "REJECT_REDEMPTION" / "STATUS_UPDATE"',
      status: 'Application Logged',
    },
    {
      title: 'Single-Refund Partial Unique Index',
      description:
        'A PostgreSQL partial unique index guarantees that at most one REFUND transaction can reference any given redemption. Multi-table business rules are validated by domain services.',
      model: "Index('uq_single_refund_per_redemption')",
      status: 'Database Index',
    },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white tracking-tight">
          Security &amp; Integrity Documentation
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Architectural specification for cryptographic invariants, application append-only audit tracking, and database integrity
        </p>
      </div>

      {/* Notice: No Public REST Endpoint */}
      <Card className="border-amber-900/40 bg-amber-950/20 p-5 flex items-start gap-4">
        <div className="p-2.5 bg-amber-500/10 text-amber-400 rounded-xl border border-amber-500/20 shrink-0">
          <Database size={20} />
        </div>
        <div>
          <h4 className="text-sm font-semibold text-amber-300">
            Security &amp; Integrity Documentation (No Public REST Endpoint)
          </h4>
          <p className="text-xs text-slate-300 mt-1.5 leading-relaxed">
            The backend does not expose an administrative audit-log listing endpoint (e.g. <code>/api/v1/admin/audit-logs</code> does not exist).
            This view serves as an architectural specification and security reference, <strong>not a live audit-log viewer</strong>.
            Audit records are written directly by application services into the PostgreSQL <code>audit_logs</code> table.
          </p>
        </div>
      </Card>

      {/* Immutability Distinction Card */}
      <Card className="border-slate-800 bg-slate-900/90 p-5 flex items-start gap-4">
        <div className="p-2.5 bg-blue-500/10 text-blue-400 rounded-xl border border-blue-500/20 shrink-0">
          <AlertTriangle size={20} />
        </div>
        <div className="space-y-2">
          <h4 className="text-sm font-semibold text-slate-200">
            Database-Level vs. Application-Level Immutability Invariant
          </h4>
          <p className="text-xs text-slate-300 leading-relaxed">
            Application-level append-only design does <strong>not</strong> establish database-level immutability.
            In the current system, <code>wallet_transactions</code> and <code>audit_logs</code> are treated as append-only by application domain logic (no application code executes <code>UPDATE</code> or <code>DELETE</code>).
          </p>
          <p className="text-xs text-slate-400 leading-relaxed">
            Database check constraints (<code>balance_after &gt;= 0</code>, <code>amount != 0</code>) and a PostgreSQL partial unique index (<code>uq_single_refund_per_redemption</code>) enforce row-level validity and refund uniqueness.
            However, strict database-level immutability would require PostgreSQL database triggers raising exceptions on update/delete or dedicated database role permissions (<code>REVOKE UPDATE, DELETE</code>), which are not currently enforced at the database engine level.
          </p>
        </div>
      </Card>

      {/* Architecture Overview Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {securityInvariants.map((item) => (
          <Card key={item.title} className="border-slate-800 bg-slate-900 p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-white">{item.title}</h3>
              <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-slate-300 bg-slate-800 px-2.5 py-0.5 rounded-full border border-slate-700">
                <ShieldCheck size={12} className="text-blue-400" />
                <span>{item.status}</span>
              </span>
            </div>
            <p className="text-xs text-slate-400 leading-relaxed">{item.description}</p>
            <div className="pt-2 border-t border-slate-800">
              <span className="font-mono text-[10px] text-blue-400 bg-slate-950 px-2 py-1 rounded border border-slate-800 inline-block">
                {item.model}
              </span>
            </div>
          </Card>
        ))}
      </div>

      {/* Security Principles & Terminology Card */}
      <Card className="border-slate-800 bg-slate-900 p-6 space-y-4">
        <h3 className="text-sm font-bold text-white flex items-center gap-2">
          <Lock size={16} className="text-blue-400" />
          <span>Security Principles &amp; Technical Clarifications</span>
        </h3>
        <ul className="space-y-2.5 text-xs text-slate-300 list-disc list-inside">
          <li>
            <strong>HMAC-SHA256 Digest Storage:</strong> Plaintext codes are generated in-memory during batch export and hashed via HMAC-SHA256 into the database. The admin frontend interacts strictly with serial numbers and digests; it never receives or stores plaintext codes.
          </li>
          <li>
            <strong>JWT Signing Algorithm (HS256):</strong> Session tokens are signed using HMAC-SHA256 (<code>HS256</code>) for signature integrity and authenticity verification. HS256 is a <em>signing algorithm</em>, not an encryption algorithm; token payloads are base64url-encoded and verifiable.
          </li>
          <li>
            <strong>Partial Unique Index Scope:</strong> The PostgreSQL index <code>uq_single_refund_per_redemption</code> enforces refund uniqueness (at most one refund per redemption), but does not enforce other financial business invariants (e.g. balance sufficiency, stock decrement validation), which are strictly enforced by application services.
          </li>
          <li>
            <strong>Audit Data Minimization:</strong> Plaintext passwords, HMAC keys, plaintext codes, and customer shipping addresses are excluded from audit diff logs to protect consumer privacy and prevent code harvesting.
          </li>
        </ul>
      </Card>
    </div>
  );
};

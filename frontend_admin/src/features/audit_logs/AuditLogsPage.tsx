import React from 'react';
import { CheckCircle2, Lock, Database } from 'lucide-react';
import { Card } from '../../components/ui/Card';

export const AuditLogsPage: React.FC = () => {
  const auditArchitecture = [
    {
      title: 'Packaging Code Generation Audits',
      description: 'Records administrator ID, batch ID, code quantity, client IP address, and generation timestamps.',
      model: 'AuditLog.action = "GENERATE_BATCH_CODES"',
      status: 'Enforced & Active',
    },
    {
      title: 'Code Revocation Logs',
      description: 'Captures operator ID, code serial number, revocation justification, and client IP address.',
      model: 'AuditLog.action = "REVOKE_PRODUCT_CODE"',
      status: 'Enforced & Active',
    },
    {
      title: 'Order Status & Point Refund Audits',
      description: 'Logs status changes (SHIPPED, DELIVERED, REJECTED), tracking numbers, and financial points refunded without logging customer shipping address.',
      model: 'AuditLog.action = "REJECT_REDEMPTION" / "STATUS_UPDATE"',
      status: 'Enforced & Active',
    },
    {
      title: 'Anti-Fraud & Anomaly Telemetry',
      description: 'Automatically records suspicious code claim attempts, invalid code brute-forcing, and rate-limit triggers.',
      model: 'FraudLog.event_type = "SUSPICIOUS_CLAIM"',
      status: 'Enforced & Active',
    },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white tracking-tight">
          Security Audit &amp; Fraud Monitoring
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Cryptographic security invariants, append-only ledger compliance, and database audit trail
        </p>
      </div>

      {/* Backend API Notice */}
      <Card className="border-amber-900/40 bg-amber-950/20 p-5 flex items-start gap-4">
        <div className="p-2.5 bg-amber-500/10 text-amber-400 rounded-xl border border-amber-500/20 shrink-0">
          <Database size={20} />
        </div>
        <div>
          <h4 className="text-sm font-semibold text-amber-300">
            Immutable Database Audit Trail
          </h4>
          <p className="text-xs text-slate-300 mt-1.5 leading-relaxed">
            The factory rewards backend maintains append-only <code>audit_logs</code> and <code>fraud_logs</code> tables
            in PostgreSQL. These tables capture cryptographic code operations, admin actions, and fraud detection events.
            A direct REST query endpoint for live audit log searching is scheduled for Phase 11.
          </p>
        </div>
      </Card>

      {/* Architecture Overview Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {auditArchitecture.map((item) => (
          <Card key={item.title} className="border-slate-800 bg-slate-900 p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-white">{item.title}</h3>
              <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded-full border border-emerald-500/20">
                <CheckCircle2 size={12} />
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

      {/* Security Principles Card */}
      <Card className="border-slate-800 bg-slate-900 p-6 space-y-4">
        <h3 className="text-sm font-bold text-white flex items-center gap-2">
          <Lock size={16} className="text-blue-400" />
          <span>Zero-Knowledge Audit Invariants</span>
        </h3>
        <ul className="space-y-2 text-xs text-slate-300 list-disc list-inside">
          <li>Plaintext customer passwords and raw HMAC secret keys are never recorded in audit logs.</li>
          <li>Plaintext product codes are strictly excluded from audit records to prevent code harvesting.</li>
          <li>Customer physical shipping addresses are redacted in audit diffs to protect consumer privacy.</li>
          <li>All audit records are immutable and append-only at the database engine layer.</li>
        </ul>
      </Card>
    </div>
  );
};

import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Link, useSearchParams } from 'react-router-dom';
import {
  AlertTriangle,
  Ban,
} from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { SearchInput } from '../../components/ui/SearchInput';
import { Pagination } from '../../components/ui/Pagination';
import { StatusBadge } from '../../components/ui/StatusBadge';
import { Modal } from '../../components/ui/Modal';
import { useToast } from '../../components/ui/Toast';
import { codeService } from '../../services/codeService';
import { batchService } from '../../services/batchService';
import { getErrorMessage } from '../../services/api';
import { CodeResponse } from '../../types';

export const CodesPage: React.FC = () => {
  const queryClient = useQueryClient();
  const { showSuccess, showError } = useToast();
  const [searchParams] = useSearchParams();

  const initialBatchId = searchParams.get('batch_id') || undefined;
  const initialStatus = searchParams.get('status') || '';

  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(25);
  const [serialQuery, setSerialQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>(initialStatus);
  const [selectedBatchId, setSelectedBatchId] = useState<string | undefined>(
    initialBatchId
  );

  // Revoke state
  const [revokingCode, setRevokingCode] = useState<CodeResponse | null>(null);
  const [revokeReason, setRevokeReason] = useState('');

  // Load batches for dropdown
  const { data: batchesData } = useQuery({
    queryKey: ['batches-dropdown'],
    queryFn: () => batchService.listBatches({ page_size: 100 }),
  });

  // Query codes
  const { data, isLoading } = useQuery({
    queryKey: [
      'admin-codes',
      page,
      pageSize,
      serialQuery,
      statusFilter,
      selectedBatchId,
    ],
    queryFn: () =>
      codeService.listCodes({
        page,
        page_size: pageSize,
        serial_number: serialQuery.trim() || undefined,
        status: statusFilter || undefined,
        batch_id: selectedBatchId,
      }),
  });

  // Revoke mutation
  const revokeMutation = useMutation({
    mutationFn: () =>
      codeService.revokeCode(revokingCode!.id, revokeReason.trim() || undefined),
    onSuccess: (res) => {
      showSuccess(res.message);
      setRevokingCode(null);
      setRevokeReason('');
      queryClient.invalidateQueries({ queryKey: ['admin-codes'] });
    },
    onError: (err) => {
      showError(getErrorMessage(err));
    },
  });

  return (
    <div className="space-y-6">
      {/* Title & Security Notice */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white tracking-tight">
            Product Codes Explorer
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Audit generated serial numbers and lifecycle statuses &bull; Zero plaintext codes or HMAC keys exposed
          </p>
        </div>
      </div>

      {/* Filter Controls */}
      <div className="flex flex-col sm:flex-row items-center gap-3">
        <SearchInput
          value={serialQuery}
          onChange={(val) => {
            setSerialQuery(val);
            setPage(1);
          }}
          placeholder="Search by serial number (e.g. SN-...)"
          className="w-full sm:w-72"
        />

        <div className="flex items-center gap-2 w-full sm:w-auto">
          <select
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              setPage(1);
            }}
            className="w-full sm:w-auto bg-slate-900 border border-slate-800 rounded-lg px-3 py-2 text-xs text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="">All Statuses</option>
            <option value="ACTIVE">ACTIVE (UNCLAIMED)</option>
            <option value="REDEEMED">REDEEMED (CLAIMED)</option>
            <option value="REVOKED">REVOKED</option>
            <option value="VOID">VOID</option>
            <option value="EXPIRED">EXPIRED</option>
          </select>

          {batchesData?.items && (
            <select
              value={selectedBatchId || ''}
              onChange={(e) => {
                setSelectedBatchId(e.target.value || undefined);
                setPage(1);
              }}
              className="w-full sm:w-auto bg-slate-900 border border-slate-800 rounded-lg px-3 py-2 text-xs text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="">All Batches</option>
              {batchesData.items.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.batch_number} ({b.status})
                </option>
              ))}
            </select>
          )}
        </div>
      </div>

      {/* Codes Table */}
      {isLoading ? (
        <div className="h-64 bg-slate-900 border border-slate-800 rounded-xl animate-pulse" />
      ) : !data?.items || data.items.length === 0 ? (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-12 text-center text-slate-400 text-sm">
          No product codes match your filter criteria.
        </div>
      ) : (
        <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-x-auto shadow-sm">
          <table className="w-full text-left text-xs text-slate-200">
            <thead className="bg-slate-950/80 text-slate-400 uppercase font-semibold tracking-wider border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Serial Number</th>
                <th className="py-3 px-4">Batch UUID</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Generated At</th>
                <th className="py-3 px-4">Claimed At</th>
                <th className="py-3 px-4">Revoked At</th>
                <th className="py-3 px-4 text-right">Security Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/80">
              {data.items.map((code) => (
                <tr key={code.id} className="hover:bg-slate-800/40 transition-colors">
                  <td className="py-3.5 px-4 font-mono font-bold text-blue-400">
                    {code.serial_number}
                  </td>
                  <td className="py-3.5 px-4 font-mono text-slate-400">
                    <Link
                      to={`/batches/${code.batch_id}`}
                      className="hover:text-slate-200 hover:underline"
                    >
                      {code.batch_id.substring(0, 8)}...
                    </Link>
                  </td>
                  <td className="py-3.5 px-4">
                    <StatusBadge status={code.status} />
                  </td>
                  <td className="py-3.5 px-4 text-slate-400">
                    {new Date(code.created_at).toLocaleString()}
                  </td>
                  <td className="py-3.5 px-4 text-purple-400 font-medium">
                    {code.redeemed_at
                      ? new Date(code.redeemed_at).toLocaleString()
                      : '—'}
                  </td>
                  <td className="py-3.5 px-4 text-red-400">
                    {code.revoked_at
                      ? new Date(code.revoked_at).toLocaleString()
                      : '—'}
                  </td>
                  <td className="py-3.5 px-4 text-right">
                    {code.status === 'ACTIVE' ? (
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => {
                          setRevokingCode(code);
                          setRevokeReason('');
                        }}
                        className="text-red-400 hover:text-red-300 hover:bg-red-950/30"
                      >
                        <Ban size={14} className="mr-1" />
                        <span>Revoke</span>
                      </Button>
                    ) : (
                      <span className="text-slate-600 text-[11px]">—</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          <div className="px-4 border-t border-slate-800">
            <Pagination
              page={page}
              pages={data.pages}
              total={data.total}
              pageSize={pageSize}
              onPageChange={setPage}
              onPageSizeChange={(newSize) => {
                setPageSize(newSize);
                setPage(1);
              }}
            />
          </div>
        </div>
      )}

      {/* Revoke Code Modal */}
      {revokingCode && (
        <Modal
          isOpen={true}
          onClose={() => setRevokingCode(null)}
          title="Revoke Unclaimed Product Code"
          description={`Serial Number: ${revokingCode.serial_number}`}
        >
          <div className="space-y-4">
            <div className="flex items-start gap-3 p-3.5 bg-red-950/40 border border-red-900/60 rounded-xl text-xs text-red-300">
              <AlertTriangle size={18} className="shrink-0 text-red-400 mt-0.5" />
              <div className="leading-relaxed">
                <strong>Irreversible Action:</strong> Revoking this code permanently invalidates
                its cryptographic digest. Any customer attempting to claim this packaging code will
                be rejected with an HTTP 409 revoked code error.
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-300 uppercase">
                Revocation Reason (Optional)
              </label>
              <textarea
                rows={3}
                value={revokeReason}
                onChange={(e) => setRevokeReason(e.target.value)}
                placeholder="e.g. Damaged packaging box on factory line, discarded inventory..."
                className="mt-1.5 w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-red-500"
              />
            </div>

            <div className="flex items-center justify-end gap-3 pt-4 border-t border-slate-800">
              <Button
                variant="outline"
                onClick={() => setRevokingCode(null)}
                disabled={revokeMutation.isPending}
              >
                Cancel
              </Button>
              <Button
                variant="danger"
                onClick={() => revokeMutation.mutate()}
                isLoading={revokeMutation.isPending}
              >
                Confirm Revocation
              </Button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
};

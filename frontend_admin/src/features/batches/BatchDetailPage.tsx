import React, { useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  ArrowLeft,
  QrCode,
  Download,
  Flame,
  FileCheck,
} from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { StatusBadge } from '../../components/ui/StatusBadge';
import { Modal } from '../../components/ui/Modal';
import { ConfirmDialog } from '../../components/ui/ConfirmDialog';
import { Pagination } from '../../components/ui/Pagination';
import { useToast } from '../../components/ui/Toast';
import { batchService } from '../../services/batchService';
import { getErrorMessage } from '../../services/api';

export const BatchDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const queryClient = useQueryClient();
  const { showSuccess, showError } = useToast();

  const [codesPage, setCodesPage] = useState(1);
  const [codesPageSize, setCodesPageSize] = useState(20);

  // Modals
  const [isGenerateOpen, setIsGenerateOpen] = useState(false);
  const [generateQuantity, setGenerateQuantity] = useState(1000);
  const [generateRef, setGenerateRef] = useState('');
  const [isFinalizeConfirmOpen, setIsFinalizeConfirmOpen] = useState(false);
  const [isDownloading, setIsDownloading] = useState(false);

  // Batch query
  const { data: batch, isLoading: loadingBatch } = useQuery({
    queryKey: ['batch', id],
    queryFn: () => batchService.getBatch(id!),
    enabled: !!id,
  });

  // Export status query
  const { data: exportStatus, refetch: refetchExportStatus } = useQuery({
    queryKey: ['batch-export-status', id],
    queryFn: () => batchService.getExportStatus(id!),
    enabled: !!id,
    refetchInterval: 10000,
  });

  // Batch codes query
  const { data: codesData, isLoading: loadingCodes } = useQuery({
    queryKey: ['batch-codes', id, codesPage, codesPageSize],
    queryFn: () =>
      batchService.listBatchCodes(id!, {
        page: codesPage,
        page_size: codesPageSize,
      }),
    enabled: !!id,
  });

  // Code generation mutation
  const generateMutation = useMutation({
    mutationFn: () =>
      batchService.generateCodes(id!, {
        quantity: Number(generateQuantity),
        reference: generateRef.trim() || undefined,
      }),
    onSuccess: (res) => {
      showSuccess(res.message);
      setIsGenerateOpen(false);
      queryClient.invalidateQueries({ queryKey: ['batch', id] });
      queryClient.invalidateQueries({ queryKey: ['batch-export-status', id] });
      queryClient.invalidateQueries({ queryKey: ['batch-codes', id] });
    },
    onError: (err) => {
      showError(getErrorMessage(err));
    },
  });

  // Finalize export mutation
  const finalizeMutation = useMutation({
    mutationFn: () => batchService.finalizeExport(id!),
    onSuccess: (res) => {
      showSuccess(res.message);
      setIsFinalizeConfirmOpen(false);
      refetchExportStatus();
    },
    onError: (err) => {
      showError(getErrorMessage(err));
    },
  });

  const handleDownloadManifest = async () => {
    if (!batch) return;
    setIsDownloading(true);
    try {
      await batchService.downloadManifest(batch.id, batch.batch_number);
      showSuccess('Packaging manifest downloaded successfully.');
      refetchExportStatus();
    } catch (err) {
      showError(getErrorMessage(err));
    } finally {
      setIsDownloading(false);
    }
  };

  if (loadingBatch) {
    return (
      <div className="space-y-6">
        <div className="h-8 bg-slate-900 rounded w-1/4 animate-pulse" />
        <div className="h-48 bg-slate-900 rounded-xl animate-pulse" />
      </div>
    );
  }

  if (!batch) {
    return (
      <div className="text-center py-16 text-slate-400">
        <p className="text-base font-semibold">Production batch not found.</p>
        <Link to="/batches" className="mt-4 inline-block text-blue-400 hover:underline text-sm">
          Return to Batches
        </Link>
      </div>
    );
  }

  const remainingCapacity = Math.max(0, batch.quantity - batch.generated_count);

  return (
    <div className="space-y-6">
      {/* Top Navigation */}
      <div className="flex items-center justify-between">
        <Link
          to="/batches"
          className="inline-flex items-center gap-2 text-xs text-slate-400 hover:text-slate-200 transition-colors"
        >
          <ArrowLeft size={16} />
          <span>Back to Batches</span>
        </Link>

        {remainingCapacity > 0 && (
          <Button
            size="sm"
            onClick={() => {
              setGenerateQuantity(remainingCapacity);
              setIsGenerateOpen(true);
            }}
            className="flex items-center gap-1.5"
          >
            <QrCode size={16} />
            <span>Generate Product Codes</span>
          </Button>
        )}
      </div>

      {/* Batch Overview Card */}
      <Card className="border-slate-800 bg-slate-900 p-6 space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-slate-800">
          <div>
            <div className="flex items-center gap-3">
              <h2 className="text-2xl font-bold font-mono text-white tracking-tight">
                {batch.batch_number}
              </h2>
              <StatusBadge status={batch.status} />
            </div>
            {batch.product && (
              <p className="text-xs text-slate-400 mt-1">
                Associated Product:{' '}
                <Link
                  to={`/products/${batch.product.id}`}
                  className="text-blue-400 hover:underline font-semibold"
                >
                  {batch.product.sku} ({batch.product.name})
                </Link>
              </p>
            )}
          </div>

          <div className="flex items-center gap-4 text-xs font-mono">
            <div className="bg-slate-950 border border-slate-800 px-3.5 py-2 rounded-xl text-center">
              <span className="text-slate-500 block uppercase">Capacity</span>
              <span className="text-slate-100 font-bold text-sm">
                {batch.quantity.toLocaleString()} units
              </span>
            </div>
            <div className="bg-slate-950 border border-slate-800 px-3.5 py-2 rounded-xl text-center">
              <span className="text-slate-500 block uppercase">Generated</span>
              <span className="text-blue-400 font-bold text-sm">
                {batch.generated_count.toLocaleString()}
              </span>
            </div>
            <div className="bg-slate-950 border border-slate-800 px-3.5 py-2 rounded-xl text-center">
              <span className="text-slate-500 block uppercase">Claimed</span>
              <span className="text-purple-400 font-bold text-sm">
                {batch.claimed_count.toLocaleString()}
              </span>
            </div>
          </div>
        </div>

        {/* Batch Details Grid */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-xs">
          <div>
            <span className="text-slate-500 block uppercase font-semibold">
              Mfg Date
            </span>
            <span className="text-slate-200 font-medium text-sm mt-0.5 block">
              {batch.manufacturing_date}
            </span>
          </div>
          <div>
            <span className="text-slate-500 block uppercase font-semibold">
              Expiry Date
            </span>
            <span className="text-slate-200 font-medium text-sm mt-0.5 block">
              {batch.expiry_date || 'None'}
            </span>
          </div>
          <div>
            <span className="text-slate-500 block uppercase font-semibold">
              Points per Code
            </span>
            <span className="text-amber-400 font-bold text-sm mt-0.5 block">
              {batch.points_override
                ? `+${batch.points_override} (Override)`
                : batch.product
                ? `+${batch.product.default_points} (Default)`
                : '—'}
            </span>
          </div>
          <div>
            <span className="text-slate-500 block uppercase font-semibold">
              Created On
            </span>
            <span className="text-slate-200 font-medium text-sm mt-0.5 block">
              {new Date(batch.created_at).toLocaleDateString()}
            </span>
          </div>
        </div>
      </Card>

      {/* Packaging Export Manifest Status & Secure Download */}
      <Card className="border-blue-900/40 bg-blue-950/20 p-6 space-y-4">
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div className="flex items-start gap-3">
            <div className="p-3 bg-blue-500/10 text-blue-400 rounded-xl border border-blue-500/20 shrink-0">
              <FileCheck size={22} />
            </div>
            <div>
              <h3 className="text-base font-bold text-white">
                Packaging Print Manifest (Encrypted AES-256-GCM)
              </h3>
              <p className="text-xs text-slate-300 mt-1 leading-relaxed">
                Contains serial numbers, plaintext codes, and QR payloads for commercial printing.
                Staged securely for controlled download.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {exportStatus?.is_available && (
              <>
                <Button
                  size="sm"
                  onClick={handleDownloadManifest}
                  isLoading={isDownloading}
                  className="flex items-center gap-2 bg-emerald-600 hover:bg-emerald-500 text-white"
                >
                  <Download size={15} />
                  <span>Download Manifest CSV</span>
                </Button>
                <Button
                  size="sm"
                  variant="danger"
                  onClick={() => setIsFinalizeConfirmOpen(true)}
                  className="flex items-center gap-1.5"
                >
                  <Flame size={15} />
                  <span>Finalize &amp; Burn</span>
                </Button>
              </>
            )}
          </div>
        </div>

        {/* Export telemetry details */}
        {exportStatus && (
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 pt-3 border-t border-blue-900/40 text-xs">
            <div>
              <span className="text-slate-400 block uppercase">Manifest Availability</span>
              <span
                className={`font-semibold mt-0.5 block ${
                  exportStatus.is_available ? 'text-emerald-400' : 'text-slate-400'
                }`}
              >
                {exportStatus.is_available ? 'Ready for Download' : 'Purged / Unavailable'}
              </span>
            </div>
            <div>
              <span className="text-slate-400 block uppercase">Downloads Used</span>
              <span className="text-slate-200 font-mono font-medium mt-0.5 block">
                {exportStatus.download_count} of {exportStatus.max_downloads} max
              </span>
            </div>
            <div>
              <span className="text-slate-400 block uppercase">TTL Expiration</span>
              <span className="text-slate-200 font-medium mt-0.5 block">
                {exportStatus.expires_at
                  ? new Date(exportStatus.expires_at).toLocaleString()
                  : 'N/A'}
              </span>
            </div>
            <div>
              <span className="text-slate-400 block uppercase">Finalized Status</span>
              <span className="text-slate-200 font-medium mt-0.5 block">
                {exportStatus.is_finalized ? 'Finalized (Purged)' : 'Active Staging'}
              </span>
            </div>
          </div>
        )}
      </Card>

      {/* Generated Codes Explorer Table */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-lg font-bold text-white">Batch Product Codes</h3>
            <p className="text-xs text-slate-400 mt-0.5">
              Code tracking and serial numbers (zero plaintext exposed)
            </p>
          </div>
          <span className="text-xs text-slate-400 font-mono">
            {codesData?.total ?? 0} codes indexed
          </span>
        </div>

        {loadingCodes ? (
          <div className="h-48 bg-slate-900 border border-slate-800 rounded-xl animate-pulse" />
        ) : !codesData?.items || codesData.items.length === 0 ? (
          <Card className="text-center py-10 text-slate-400 text-xs">
            No product codes generated for this batch yet.
          </Card>
        ) : (
          <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-x-auto shadow-sm">
            <table className="w-full text-left text-xs text-slate-200">
              <thead className="bg-slate-950/80 text-slate-400 uppercase font-semibold tracking-wider border-b border-slate-800">
                <tr>
                  <th className="py-3 px-4">Serial Number</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4">Generated At</th>
                  <th className="py-3 px-4">Claimed At</th>
                  <th className="py-3 px-4 text-right">Revoked At</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/80">
                {codesData.items.map((c) => (
                  <tr key={c.id} className="hover:bg-slate-800/40 transition-colors">
                    <td className="py-3 px-4 font-mono font-semibold text-blue-400">
                      {c.serial_number}
                    </td>
                    <td className="py-3 px-4">
                      <StatusBadge status={c.status} />
                    </td>
                    <td className="py-3 px-4 text-slate-400">
                      {new Date(c.created_at).toLocaleString()}
                    </td>
                    <td className="py-3 px-4 text-purple-400">
                      {c.redeemed_at
                        ? new Date(c.redeemed_at).toLocaleString()
                        : '—'}
                    </td>
                    <td className="py-3 px-4 text-right text-red-400">
                      {c.revoked_at
                        ? new Date(c.revoked_at).toLocaleString()
                        : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>

            <div className="px-4 border-t border-slate-800">
              <Pagination
                page={codesPage}
                pages={codesData.pages}
                total={codesData.total}
                pageSize={codesPageSize}
                onPageChange={setCodesPage}
                onPageSizeChange={(newSize) => {
                  setCodesPageSize(newSize);
                  setCodesPage(1);
                }}
              />
            </div>
          </div>
        )}
      </div>

      {/* Generate Codes Modal */}
      <Modal
        isOpen={isGenerateOpen}
        onClose={() => setIsGenerateOpen(false)}
        title="Generate Secure Product Codes"
        description={`Batch ${batch.batch_number} (Capacity: ${batch.quantity.toLocaleString()} | Remaining: ${remainingCapacity.toLocaleString()})`}
      >
        <div className="space-y-4">
          <div className="p-3 bg-blue-950/40 border border-blue-900/60 rounded-xl text-xs text-blue-300 leading-relaxed">
            Unique 16-character Crockford Base32 codes will be generated using CSPRNG entropy.
            Keyed HMAC-SHA256 digests will be indexed in PostgreSQL, and plaintext tokens staged
            for packaging printing export.
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-300 uppercase">
              Quantity to Generate *
            </label>
            <input
              type="number"
              min="1"
              max={remainingCapacity}
              value={generateQuantity}
              onChange={(e) => setGenerateQuantity(Number(e.target.value))}
              className="mt-1.5 w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-100 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-300 uppercase">
              Administrative Reference (Optional)
            </label>
            <input
              type="text"
              value={generateRef}
              onChange={(e) => setGenerateRef(e.target.value)}
              placeholder="e.g. Initial packaging print run manifest #1"
              className="mt-1.5 w-full px-3 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div className="flex items-center justify-end gap-3 pt-4 border-t border-slate-800">
            <Button
              variant="outline"
              onClick={() => setIsGenerateOpen(false)}
              disabled={generateMutation.isPending}
            >
              Cancel
            </Button>
            <Button
              onClick={() => generateMutation.mutate()}
              isLoading={generateMutation.isPending}
            >
              Generate Codes
            </Button>
          </div>
        </div>
      </Modal>

      {/* Finalize Export Confirm Dialog */}
      <ConfirmDialog
        isOpen={isFinalizeConfirmOpen}
        onClose={() => setIsFinalizeConfirmOpen(false)}
        onConfirm={() => finalizeMutation.mutate()}
        title="Finalize &amp; Burn Manifest"
        message="Are you sure you want to finalize this packaging manifest? This permanently purges the encrypted CSV stream from the server. Further downloads will be blocked."
        confirmText="Finalize &amp; Burn"
        variant="danger"
        isLoading={finalizeMutation.isPending}
      />
    </div>
  );
};

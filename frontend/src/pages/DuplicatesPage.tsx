import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { RefreshCw, Trash2 } from 'lucide-react';
import { deleteDocument, fetchDuplicates, scanDuplicatesApi } from '../services/api';
import { StatusBadge } from '../components/common/StatusBadge';

export const DuplicatesPage: React.FC = () => {
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [confirmId, setConfirmId] = useState<{ id: string; name: string } | null>(null);

  const { data: groups = [], isFetching } = useQuery({
    queryKey: ['duplicates'],
    queryFn: fetchDuplicates,
  });

  const scanMutation = useMutation({
    mutationFn: scanDuplicatesApi,
    onSuccess: (data) => qc.setQueryData(['duplicates'], data),
  });

  const deleteMutation = useMutation({
    mutationFn: deleteDocument,
    onSuccess: () => {
      setConfirmId(null);
      qc.invalidateQueries({ queryKey: ['duplicates'] });
      qc.invalidateQueries({ queryKey: ['documents'] });
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-[#111827]">Duplicate & Version Review</h1>
          <p className="text-sm text-[#64748B]">
            Detects SHA-256 exact files, normalized text copies, and dated document versions. Nothing is ever deleted automatically.
          </p>
        </div>
        <button
          type="button"
          onClick={() => scanMutation.mutate()}
          className="px-4 py-2 rounded-xl bg-[#4F46E5] text-white text-xs font-semibold flex items-center gap-1.5"
        >
          <RefreshCw className="w-4 h-4" />
          <span>Rescan Collection</span>
        </button>
      </div>

      {isFetching ? (
        <div className="pp-card p-10 text-center text-sm text-[#64748B]">Scanning documents...</div>
      ) : groups.length === 0 ? (
        <div className="pp-card p-10 text-center text-sm text-[#64748B]">No duplicate or version groups detected.</div>
      ) : (
        <div className="space-y-5">
          {groups.map((grp) => (
            <div key={grp.group_id} className="pp-card p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E2E8F0] pb-3">
                <div>
                  <h2 className="font-bold text-base text-[#111827]">{grp.label}</h2>
                  <p className="text-xs text-[#64748B]">{grp.reason}</p>
                </div>
                <StatusBadge status={grp.duplicate_type} label={grp.duplicate_type.replace(/_/g, ' ')} />
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {grp.items.map((item) => (
                  <div key={item.document.id} className="p-4 rounded-xl bg-[#F7F8FC] border border-[#E2E8F0] space-y-2">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <button
                          type="button"
                          onClick={() => navigate(`/documents/${item.document.id}`)}
                          className="font-semibold text-sm text-[#4F46E5] hover:underline text-left"
                        >
                          {item.document.display_name}
                        </button>
                        <div className="text-xs text-[#64748B]">
                          {item.document.original_filename} • Issue: {item.document.issue_date || 'N/A'} • Owner:{' '}
                          {item.document.owner_label || 'Unset'}
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={() => setConfirmId({ id: item.document.id, name: item.document.display_name })}
                        className="p-1.5 rounded-lg border border-[#E2E8F0] bg-white text-red-600 hover:bg-red-50"
                        aria-label="Delete copy"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                    <div className="text-xs text-[#111827]">
                      Similarity: {item.similarity_score.toFixed(2)} • {item.comparison_notes}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      {confirmId && (
        <div className="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4">
          <div className="pp-card max-w-md w-full p-6 space-y-4">
            <h3 className="font-bold text-lg">Delete Selected Copy?</h3>
            <p className="text-sm text-[#64748B]">
              Permanently delete <strong>{confirmId.name}</strong>? Other copies in the group will be retained.
            </p>
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setConfirmId(null)}
                className="px-4 py-2 rounded-xl border border-[#E2E8F0] text-sm"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={() => deleteMutation.mutate(confirmId.id)}
                className="px-4 py-2 rounded-xl bg-red-600 text-white text-sm font-semibold"
              >
                Delete Copy
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

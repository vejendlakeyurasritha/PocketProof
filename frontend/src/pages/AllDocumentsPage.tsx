import React, { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useNavigate, useSearchParams } from 'react-router-dom';
import {
  Download,
  Eye,
  FileText,
  Grid,
  List,
  Search,
  Star,
  Trash2,
} from 'lucide-react';
import { deleteDocument, downloadBundleZip, fetchCategories, fetchDocuments, updateDocument } from '../services/api';
import { StatusBadge } from '../components/common/StatusBadge';
import type { DocumentSummary } from '../types';

export const AllDocumentsPage: React.FC<{ favouritesOnly?: boolean }> = ({ favouritesOnly = false }) => {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const qc = useQueryClient();

  const [viewMode, setViewMode] = useState<'grid' | 'list'>('grid');
  const [q, setQ] = useState('');
  const [category, setCategory] = useState(searchParams.get('category') || '');
  const [fileType, setFileType] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [sortBy, setSortBy] = useState('created_desc');
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [confirmDeleteDoc, setConfirmDeleteDoc] = useState<DocumentSummary | null>(null);

  const { data: categories = [] } = useQuery({ queryKey: ['categories'], queryFn: fetchCategories });
  const { data: docs = [], isLoading } = useQuery({
    queryKey: ['documents', category, fileType, statusFilter, sortBy, favouritesOnly, q],
    queryFn: () =>
      fetchDocuments({
        category: category || undefined,
        file_type: fileType || undefined,
        indexing_status: statusFilter || undefined,
        favourite_only: favouritesOnly || undefined,
        sort_by: sortBy,
        q: q || undefined,
      }),
  });

  const favMutation = useMutation({
    mutationFn: ({ id, next }: { id: string; next: boolean }) => updateDocument(id, { is_favourite: next }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['documents'] }),
  });

  const delMutation = useMutation({
    mutationFn: (id: string) => deleteDocument(id),
    onSuccess: () => {
      setConfirmDeleteDoc(null);
      qc.invalidateQueries({ queryKey: ['documents'] });
      qc.invalidateQueries({ queryKey: ['dashboard'] });
    },
  });

  const toggleSelect = (id: string) => {
    setSelectedIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  };

  const handleBulkZip = async () => {
    if (!selectedIds.length) return;
    const blob = await downloadBundleZip('PocketProof_Selected', selectedIds);
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'PocketProof_Selected.zip';
    a.click();
    URL.revokeObjectURL(url);
  };

  const headerTitle = useMemo(
    () => (favouritesOnly ? 'Favourite Documents' : 'All Documents'),
    [favouritesOnly]
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-[#111827]">{headerTitle}</h1>
          <p className="text-sm text-[#64748B]">{docs.length} documents stored locally</p>
        </div>

        <div className="flex items-center gap-2">
          {selectedIds.length > 0 && (
            <button
              type="button"
              onClick={handleBulkZip}
              className="px-3.5 py-2 rounded-xl bg-[#4F46E5] text-white text-xs font-semibold flex items-center gap-1.5"
            >
              <Download className="w-4 h-4" />
              <span>Download ZIP ({selectedIds.length})</span>
            </button>
          )}
          <button
            type="button"
            onClick={() => setViewMode('grid')}
            className={`p-2 rounded-xl border ${viewMode === 'grid' ? 'bg-[#EEF2FF] border-[#C7D2FE] text-[#4F46E5]' : 'bg-white border-[#E2E8F0]'}`}
            aria-label="Grid view"
          >
            <Grid className="w-4 h-4" />
          </button>
          <button
            type="button"
            onClick={() => setViewMode('list')}
            className={`p-2 rounded-xl border ${viewMode === 'list' ? 'bg-[#EEF2FF] border-[#C7D2FE] text-[#4F46E5]' : 'bg-white border-[#E2E8F0]'}`}
            aria-label="List view"
          >
            <List className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Filters Bar */}
      <div className="pp-card p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
        <div className="relative">
          <Search className="w-4 h-4 text-[#64748B] absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Filter by title, issuer, text..."
            className="w-full pl-9 pr-3 py-2 rounded-xl border border-[#E2E8F0] text-sm focus:outline-none focus:ring-2 focus:ring-[#4F46E5]"
          />
        </div>

        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="px-3 py-2 rounded-xl border border-[#E2E8F0] text-sm bg-white"
        >
          <option value="">All Categories</option>
          {categories.map((c) => (
            <option key={c.id} value={c.name}>
              {c.name} ({c.document_count})
            </option>
          ))}
        </select>

        <select
          value={fileType}
          onChange={(e) => setFileType(e.target.value)}
          className="px-3 py-2 rounded-xl border border-[#E2E8F0] text-sm bg-white"
        >
          <option value="">All File Types</option>
          <option value="pdf">PDF</option>
          <option value="docx">DOCX</option>
          <option value="txt">TXT</option>
          <option value="csv">CSV</option>
        </select>

        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="px-3 py-2 rounded-xl border border-[#E2E8F0] text-sm bg-white"
        >
          <option value="">All Indexing States</option>
          <option value="indexed">Indexed</option>
          <option value="awaiting_indexing_consent">Awaiting Consent</option>
          <option value="local_only">Local Only</option>
          <option value="manual_description_required">Manual Description Required</option>
        </select>

        <select
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value)}
          className="px-3 py-2 rounded-xl border border-[#E2E8F0] text-sm bg-white"
        >
          <option value="created_desc">Newest Added</option>
          <option value="issue_desc">Issue Date (Newest)</option>
          <option value="issue_asc">Issue Date (Oldest)</option>
          <option value="expiry_asc">Expiring Soonest</option>
          <option value="name_asc">Name (A–Z)</option>
        </select>
      </div>

      {isLoading ? (
        <div className="pp-card p-10 text-center text-sm text-[#64748B]">Loading documents...</div>
      ) : docs.length === 0 ? (
        <div className="pp-card p-10 text-center text-sm text-[#64748B]">No documents match these filters.</div>
      ) : viewMode === 'grid' ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4">
          {docs.map((doc) => (
            <div key={doc.id} className="pp-card p-5 flex flex-col justify-between gap-4 hover:border-[#C7D2FE] transition-colors">
              <div className="space-y-2">
                <div className="flex items-start justify-between gap-2">
                  <label className="flex items-center gap-2 cursor-pointer min-w-0">
                    <input
                      type="checkbox"
                      checked={selectedIds.includes(doc.id)}
                      onChange={() => toggleSelect(doc.id)}
                      className="rounded border-slate-300 text-[#4F46E5]"
                    />
                    <FileText className="w-4 h-4 text-[#4F46E5] shrink-0" />
                    <span className="font-semibold text-sm text-[#111827] truncate">{doc.display_name}</span>
                  </label>
                  <button
                    type="button"
                    onClick={() => favMutation.mutate({ id: doc.id, next: !doc.is_favourite })}
                    className="p-1 text-amber-500 hover:scale-110 transition-transform"
                    aria-label="Toggle favourite"
                  >
                    <Star className={`w-4 h-4 ${doc.is_favourite ? 'fill-amber-400' : 'text-slate-300'}`} />
                  </button>
                </div>

                <div className="text-xs text-[#64748B] truncate">
                  {doc.original_filename} • {doc.document_category}
                </div>

                <div className="flex flex-wrap gap-1.5 pt-1">
                  <StatusBadge status={doc.indexing_status} />
                  {doc.validity_status && doc.validity_status !== 'unknown' && (
                    <StatusBadge status={doc.validity_status} />
                  )}
                </div>

                {doc.text_snippet && (
                  <p className="text-xs text-[#64748B] line-clamp-2 pt-1">{doc.text_snippet}</p>
                )}
              </div>

              <div className="flex items-center justify-between pt-3 border-t border-[#E2E8F0] text-xs">
                <span className="text-[#64748B]">
                  {doc.issue_date ? `Issued ${doc.issue_date}` : doc.detected_script}
                </span>
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => navigate(`/documents/${doc.id}`)}
                    className="px-2.5 py-1.5 rounded-lg bg-[#EEF2FF] text-[#4F46E5] font-medium flex items-center gap-1"
                  >
                    <Eye className="w-3.5 h-3.5" />
                    <span>Preview</span>
                  </button>
                  <a
                    href={`/api/documents/${doc.id}/download`}
                    className="p-1.5 rounded-lg border border-[#E2E8F0] text-[#64748B] hover:text-[#111827]"
                    aria-label="Download"
                  >
                    <Download className="w-3.5 h-3.5" />
                  </a>
                  <button
                    type="button"
                    onClick={() => setConfirmDeleteDoc(doc)}
                    className="p-1.5 rounded-lg border border-[#E2E8F0] text-red-600 hover:bg-red-50"
                    aria-label="Delete"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="pp-card overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 border-b border-[#E2E8F0] text-xs text-[#64748B] uppercase">
              <tr>
                <th className="p-3">Document</th>
                <th className="p-3">Category</th>
                <th className="p-3">Issue Date</th>
                <th className="p-3">Status</th>
                <th className="p-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E2E8F0]">
              {docs.map((doc) => (
                <tr key={doc.id} className="hover:bg-slate-50">
                  <td className="p-3">
                    <div className="font-semibold text-[#111827]">{doc.display_name}</div>
                    <div className="text-xs text-[#64748B]">{doc.original_filename}</div>
                  </td>
                  <td className="p-3 text-xs">{doc.document_category}</td>
                  <td className="p-3 text-xs">{doc.issue_date || '—'}</td>
                  <td className="p-3">
                    <StatusBadge status={doc.indexing_status} />
                  </td>
                  <td className="p-3 text-right space-x-2">
                    <button
                      type="button"
                      onClick={() => navigate(`/documents/${doc.id}`)}
                      className="text-xs font-semibold text-[#4F46E5] hover:underline"
                    >
                      Preview
                    </button>
                    <a href={`/api/documents/${doc.id}/download`} className="text-xs text-[#64748B] hover:underline">
                      Download
                    </a>
                    <button
                      type="button"
                      onClick={() => setConfirmDeleteDoc(doc)}
                      className="text-xs text-red-600 hover:underline"
                    >
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Delete Confirmation Modal */}
      {confirmDeleteDoc && (
        <div className="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4">
          <div className="pp-card max-w-md w-full p-6 space-y-4">
            <h3 className="font-bold text-lg text-[#111827]">Confirm Permanent Deletion</h3>
            <p className="text-sm text-[#64748B]">
              Delete <strong>{confirmDeleteDoc.display_name}</strong> ({confirmDeleteDoc.original_filename})?
              This permanently removes the stored file, chunks, and embeddings.
            </p>
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setConfirmDeleteDoc(null)}
                className="px-4 py-2 rounded-xl border border-[#E2E8F0] text-sm font-medium"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={() => delMutation.mutate(confirmDeleteDoc.id)}
                className="px-4 py-2 rounded-xl bg-red-600 text-white text-sm font-semibold"
              >
                Delete Permanently
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

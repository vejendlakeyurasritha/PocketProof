import React, { useEffect, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useNavigate, useParams, useSearchParams } from 'react-router-dom';
import {
  ArrowLeft,
  Columns,
  Download,
  FolderPlus,
  RefreshCw,
  Save,
  ZoomIn,
  ZoomOut,
} from 'lucide-react';
import {
  addDocToCollectionApi,
  fetchCategories,
  fetchCollections,
  fetchDocumentDetail,
  fetchRelatedDocuments,
  indexDocument,
  updateDocument,
} from '../services/api';
import { StatusBadge } from '../components/common/StatusBadge';
import type { DocumentSummary } from '../types';

export const DocumentPreviewPage: React.FC = () => {
  const { id = '' } = useParams();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const qc = useQueryClient();

  const highlightQuery = searchParams.get('highlight') || '';
  const [zoom, setZoom] = useState(100);
  const [compareDoc, setCompareDoc] = useState<DocumentSummary | null>(null);
  const [selectedCollectionId, setSelectedCollectionId] = useState('');

  const { data: detail, isLoading } = useQuery({
    queryKey: ['document', id],
    queryFn: () => fetchDocumentDetail(id),
    enabled: Boolean(id),
  });
  const { data: related = [] } = useQuery({
    queryKey: ['related', id],
    queryFn: () => fetchRelatedDocuments(id),
    enabled: Boolean(id),
  });
  const { data: categories = [] } = useQuery({ queryKey: ['categories'], queryFn: fetchCategories });
  const { data: collections = [] } = useQuery({ queryKey: ['collections'], queryFn: fetchCollections });

  const [displayName, setDisplayName] = useState('');
  const [category, setCategory] = useState('');
  const [docType, setDocType] = useState('');
  const [issueDate, setIssueDate] = useState('');
  const [expiryDate, setExpiryDate] = useState('');
  const [issuer, setIssuer] = useState('');
  const [saveNote, setSaveNote] = useState('');

  useEffect(() => {
    if (detail?.document) {
      setDisplayName(detail.document.display_name);
      setCategory(detail.document.document_category);
      setDocType(detail.document.document_type || '');
      setIssueDate(detail.document.issue_date || '');
      setExpiryDate(detail.document.expiry_date || '');
      setIssuer(detail.document.issuer || '');
    }
  }, [detail]);

  const updateMutation = useMutation({
    mutationFn: () =>
      updateDocument(id, {
        display_name: displayName,
        document_category: category,
        document_type: docType || null,
        issue_date: issueDate || null,
        expiry_date: expiryDate || null,
        issuer: issuer || null,
      }),
    onSuccess: () => {
      setSaveNote('Saved metadata.');
      qc.invalidateQueries({ queryKey: ['document', id] });
      qc.invalidateQueries({ queryKey: ['documents'] });
    },
  });

  const reindexMutation = useMutation({
    mutationFn: () => indexDocument(id, { consent_granted: true, local_only: false }),
    onSuccess: () => {
      setSaveNote('Param 2 embedding updated.');
      qc.invalidateQueries({ queryKey: ['document', id] });
    },
    onError: (err: any) => {
      setSaveNote(err?.response?.data?.detail || 'Indexing failed.');
    },
  });

  if (isLoading || !detail) {
    return <div className="pp-card p-10 text-center text-sm text-[#64748B]">Loading document preview...</div>;
  }

  const doc = detail.document;
  const isPdf = doc.mime_type === 'application/pdf';
  const isImage = doc.mime_type.startsWith('image/');

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <button
          type="button"
          onClick={() => navigate(-1)}
          className="inline-flex items-center gap-1.5 text-sm font-medium text-[#64748B] hover:text-[#111827]"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back</span>
        </button>

        <div className="flex items-center gap-2">
          <a
            href={`/api/documents/${doc.id}/download`}
            className="px-4 py-2 rounded-xl bg-[#4F46E5] hover:bg-[#3730A3] text-white text-xs font-semibold flex items-center gap-1.5"
          >
            <Download className="w-4 h-4" />
            <span>Download Original</span>
          </a>
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* Main Interactive Document Viewer */}
        <div className="xl:col-span-2 pp-card p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-[#E2E8F0]">
            <div>
              <h1 className="text-lg font-bold text-[#111827]">{doc.display_name}</h1>
              <p className="text-xs text-[#64748B]">{doc.original_filename} • {doc.page_count} page(s)</p>
            </div>
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={() => setZoom((z) => Math.max(60, z - 15))}
                className="p-1.5 rounded-lg border border-[#E2E8F0]"
                aria-label="Zoom out"
              >
                <ZoomOut className="w-4 h-4" />
              </button>
              <span className="text-xs font-medium w-12 text-center">{zoom}%</span>
              <button
                type="button"
                onClick={() => setZoom((z) => Math.min(180, z + 15))}
                className="p-1.5 rounded-lg border border-[#E2E8F0]"
                aria-label="Zoom in"
              >
                <ZoomIn className="w-4 h-4" />
              </button>
            </div>
          </div>

          {isPdf ? (
            <div className="space-y-4">
              <div className="rounded-xl overflow-hidden border border-[#E2E8F0] bg-slate-100 h-[520px]">
                <iframe
                  title={doc.display_name}
                  src={`/api/documents/${doc.id}/preview#zoom=${zoom}`}
                  className="w-full h-full"
                />
              </div>
              {doc.extracted_text && (
                <div className="p-4 rounded-xl bg-[#F7F8FC] border border-[#E2E8F0] space-y-1.5">
                  <div className="text-xs font-semibold text-[#64748B]">
                    Extracted Local Text {highlightQuery ? `(Search context: "${highlightQuery}")` : ''}
                  </div>
                  <pre className="text-xs text-[#111827] whitespace-pre-wrap font-sans leading-relaxed">
                    {doc.extracted_text}
                  </pre>
                </div>
              )}
            </div>
          ) : isImage ? (
            <div className="rounded-xl border border-[#E2E8F0] bg-slate-50 p-4 flex justify-center overflow-auto">
              <img
                src={`/api/documents/${doc.id}/preview`}
                alt={doc.display_name}
                style={{ width: `${zoom}%` }}
                className="max-w-none rounded-lg"
              />
            </div>
          ) : (
            <div
              className="p-5 rounded-xl bg-[#F7F8FC] border border-[#E2E8F0] overflow-auto"
              style={{ fontSize: `${Math.round((zoom / 100) * 14)}px` }}
            >
              <pre className="whitespace-pre-wrap font-sans leading-relaxed text-[#111827]">
                {doc.extracted_text || 'No readable text available.'}
              </pre>
            </div>
          )}
        </div>

        {/* Side Metadata, Validity, Collections & Related Documents */}
        <div className="space-y-5">
          <div className="pp-card p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="font-bold text-sm text-[#111827]">Metadata & Validity</h2>
              <StatusBadge status={doc.indexing_status} />
            </div>

            {detail.category_suggestions.length > 0 && (
              <div className="text-xs text-[#64748B]">
                Suggested category: <strong>{detail.category_suggestions[0].category}</strong>
              </div>
            )}

            <div className="space-y-2.5 text-xs">
              <div>
                <label className="block font-medium text-[#64748B] mb-1">Display Name</label>
                <input
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-[#E2E8F0]"
                />
              </div>
              <div>
                <label className="block font-medium text-[#64748B] mb-1">Category</label>
                <select
                  value={category}
                  onChange={(e) => setCategory(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-[#E2E8F0] bg-white"
                >
                  {categories.map((c) => (
                    <option key={c.id} value={c.name}>
                      {c.name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block font-medium text-[#64748B] mb-1">Document Type</label>
                <input
                  value={docType}
                  onChange={(e) => setDocType(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-[#E2E8F0]"
                />
              </div>
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="block font-medium text-[#64748B] mb-1">Issue Date</label>
                  <input
                    type="date"
                    value={issueDate}
                    onChange={(e) => setIssueDate(e.target.value)}
                    className="w-full px-2.5 py-2 rounded-xl border border-[#E2E8F0]"
                  />
                </div>
                <div>
                  <label className="block font-medium text-[#64748B] mb-1">Expiry Date</label>
                  <input
                    type="date"
                    value={expiryDate}
                    onChange={(e) => setExpiryDate(e.target.value)}
                    className="w-full px-2.5 py-2 rounded-xl border border-[#E2E8F0]"
                  />
                </div>
              </div>
              <div>
                <label className="block font-medium text-[#64748B] mb-1">Issuer</label>
                <input
                  value={issuer}
                  onChange={(e) => setIssuer(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-[#E2E8F0]"
                />
              </div>
            </div>

            {saveNote && <div className="text-xs text-[#4F46E5] font-medium">{saveNote}</div>}

            <div className="flex flex-wrap gap-2 pt-1">
              <button
                type="button"
                onClick={() => updateMutation.mutate()}
                className="px-3.5 py-2 rounded-xl bg-[#4F46E5] text-white text-xs font-semibold flex items-center gap-1.5"
              >
                <Save className="w-3.5 h-3.5" />
                <span>Save Changes</span>
              </button>
              <button
                type="button"
                onClick={() => reindexMutation.mutate()}
                className="px-3.5 py-2 rounded-xl border border-[#E2E8F0] text-xs font-semibold flex items-center gap-1.5"
              >
                <RefreshCw className="w-3.5 h-3.5" />
                <span>Reindex</span>
              </button>
            </div>
          </div>

          {/* Add to Collection */}
          <div className="pp-card p-5 space-y-3">
            <h2 className="font-bold text-sm text-[#111827]">Collections</h2>
            <div className="flex gap-2">
              <select
                value={selectedCollectionId}
                onChange={(e) => setSelectedCollectionId(e.target.value)}
                className="flex-1 px-3 py-2 rounded-xl border border-[#E2E8F0] text-xs bg-white"
              >
                <option value="">Select a collection...</option>
                {collections.map((col) => (
                  <option key={col.id} value={col.id}>
                    {col.collection_name} ({col.document_count})
                  </option>
                ))}
              </select>
              <button
                type="button"
                disabled={!selectedCollectionId}
                onClick={async () => {
                  await addDocToCollectionApi(selectedCollectionId, doc.id);
                  setSaveNote('Added to collection.');
                  qc.invalidateQueries({ queryKey: ['collections'] });
                }}
                className="px-3 py-2 rounded-xl bg-[#EEF2FF] text-[#4F46E5] text-xs font-semibold flex items-center gap-1 disabled:opacity-50"
              >
                <FolderPlus className="w-3.5 h-3.5" />
                <span>Add</span>
              </button>
            </div>
          </div>

          {/* Related Documents */}
          <div className="pp-card p-5 space-y-3">
            <h2 className="font-bold text-sm text-[#111827]">Related Documents</h2>
            {related.length === 0 ? (
              <p className="text-xs text-[#64748B]">No related documents discovered yet.</p>
            ) : (
              <div className="space-y-2.5">
                {related.map((rel) => (
                  <div key={rel.document.id} className="p-3 rounded-xl border border-[#E2E8F0] space-y-1.5">
                    <div className="flex items-start justify-between gap-2">
                      <button
                        type="button"
                        onClick={() => navigate(`/documents/${rel.document.id}`)}
                        className="text-left font-semibold text-xs text-[#4F46E5] hover:underline"
                      >
                        {rel.document.display_name}
                      </button>
                      <button
                        type="button"
                        onClick={() => setCompareDoc(rel.document)}
                        className="text-[11px] px-2 py-0.5 rounded-lg bg-slate-100 text-[#111827] flex items-center gap-1 shrink-0"
                      >
                        <Columns className="w-3 h-3" />
                        <span>Compare</span>
                      </button>
                    </div>
                    <div className="text-[11px] text-[#64748B]">{rel.shared_signals.join(' • ')}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Side-by-side comparison modal */}
      {compareDoc && (
        <div className="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4">
          <div className="pp-card max-w-4xl w-full p-6 space-y-4 max-h-[85vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-[#E2E8F0] pb-3">
              <h3 className="font-bold text-base">Side-by-Side Document Comparison</h3>
              <button
                type="button"
                onClick={() => setCompareDoc(null)}
                className="px-3 py-1 rounded-lg border border-[#E2E8F0] text-xs font-semibold"
              >
                Close
              </button>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
              <div className="p-4 rounded-xl bg-[#F7F8FC] border border-[#E2E8F0] space-y-2">
                <div className="font-bold text-sm">{doc.display_name}</div>
                <div className="text-[#64748B]">File: {doc.original_filename} • Issue: {doc.issue_date || 'N/A'}</div>
                <pre className="whitespace-pre-wrap font-sans leading-relaxed">{doc.extracted_text}</pre>
              </div>
              <div className="p-4 rounded-xl bg-[#F7F8FC] border border-[#E2E8F0] space-y-2">
                <div className="font-bold text-sm">{compareDoc.display_name}</div>
                <div className="text-[#64748B]">File: {compareDoc.original_filename} • Issue: {compareDoc.issue_date || 'N/A'}</div>
                <p className="leading-relaxed">{compareDoc.text_snippet || 'Open document to view full text.'}</p>
                <button
                  type="button"
                  onClick={() => {
                    setCompareDoc(null);
                    navigate(`/documents/${compareDoc.id}`);
                  }}
                  className="text-[#4F46E5] font-semibold hover:underline"
                >
                  Open full document →
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

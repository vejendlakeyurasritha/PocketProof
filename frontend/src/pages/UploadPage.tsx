import React, { useCallback, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { useNavigate } from 'react-router-dom';
import { AlertTriangle, CheckCircle2, Lock, RefreshCw, ShieldAlert, UploadCloud } from 'lucide-react';
import { api, indexDocument, updateDocument } from '../services/api';
import { StatusBadge } from '../components/common/StatusBadge';
import type { DocumentFull } from '../types';

interface UploadEntry {
  filename: string;
  status: string;
  document?: DocumentFull;
  duplicate_of_id?: string | null;
  duplicate_of_name?: string | null;
  pii_findings: string[];
  editedText: string;
  error?: string;
}

export const UploadPage: React.FC = () => {
  const navigate = useNavigate();
  const [localOnly, setLocalOnly] = useState(false);
  const [grantConsent, setGrantConsent] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [entries, setEntries] = useState<UploadEntry[]>([]);

  const onDrop = useCallback(
    async (acceptedFiles: File[]) => {
      if (!acceptedFiles.length) return;
      setUploading(true);
      try {
        const formData = new FormData();
        acceptedFiles.forEach((f) => formData.append('files', f));
        formData.append('local_only', String(localOnly));
        formData.append('grant_consent', String(grantConsent && !localOnly));

        const { data } = await api.post('/documents/upload-batch', formData, {
          headers: { 'Content-Type': 'multipart/form-data' },
        });

        const mapped: UploadEntry[] = data.items.map((item: any) => ({
          filename: item.filename,
          status: item.status,
          document: item.document,
          duplicate_of_id: item.duplicate_of_id,
          duplicate_of_name: item.duplicate_of_name,
          pii_findings: item.pii_findings || [],
          editedText: item.document?.redacted_preview_text || '',
          error: item.error,
        }));
        setEntries((prev) => [...mapped, ...prev]);
      } catch (err: any) {
        setEntries((prev) => [
          {
            filename: 'Batch Upload',
            status: 'failed',
            pii_findings: [],
            editedText: '',
            error: err?.response?.data?.detail || 'Upload failed.',
          },
          ...prev,
        ]);
      } finally {
        setUploading(false);
      }
    },
    [localOnly, grantConsent]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({ onDrop });

  const handleConfirmIndex = async (idx: number) => {
    const item = entries[idx];
    if (!item.document) return;
    try {
      const updated = await indexDocument(item.document.id, {
        consent_granted: true,
        edited_embedding_text: item.editedText,
        local_only: false,
      });
      setEntries((prev) =>
        prev.map((e, i) => (i === idx ? { ...e, document: updated, status: updated.indexing_status, error: undefined } : e))
      );
    } catch (err: any) {
      setEntries((prev) =>
        prev.map((e, i) =>
          i === idx
            ? { ...e, status: 'failed', error: err?.response?.data?.detail || 'Param 2 indexing failed.' }
            : e
        )
      );
    }
  };

  const handleSaveManualDescription = async (idx: number) => {
    const item = entries[idx];
    if (!item.document) return;
    const updated = await updateDocument(item.document.id, {
      extracted_text: item.editedText,
      redacted_preview_text: item.editedText,
    });
    setEntries((prev) =>
      prev.map((e, i) => (i === idx ? { ...e, document: updated, status: updated.indexing_status } : e))
    );
  };

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <div>
        <h1 className="text-2xl font-bold text-[#111827]">Upload Personal Documents</h1>
        <p className="text-sm text-[#64748B]">
          Files are stored locally on your machine. Review redacted text before granting Param 2 semantic indexing consent.
        </p>
      </div>

      {/* Privacy & Consent Controls */}
      <div className="pp-card p-5 space-y-3 bg-[#EEF2FF]/40 border-[#C7D2FE]">
        <div className="flex items-start gap-3">
          <Lock className="w-5 h-5 text-[#4F46E5] shrink-0 mt-0.5" />
          <div className="text-xs sm:text-sm text-[#111827] space-y-1">
            <div className="font-semibold">Privacy-First Local Processing</div>
            <p className="text-[#64748B]">
              Emails, phone numbers, Aadhaar/PAN-like IDs, and bank account numbers are automatically masked before
              creating an embedding preview. Regex redaction cannot guarantee 100% PII removal—you can inspect and edit
              the exact text below before sending anything to the Param 2 Embedding API.
            </p>
          </div>
        </div>

        <div className="flex flex-wrap gap-4 pt-2">
          <label className="flex items-center gap-2 text-sm font-medium cursor-pointer">
            <input
              type="checkbox"
              checked={localOnly}
              onChange={(e) => {
                setLocalOnly(e.target.checked);
                if (e.target.checked) setGrantConsent(false);
              }}
              className="rounded border-slate-300 text-[#4F46E5]"
            />
            <span>Local-only storage (no external semantic indexing)</span>
          </label>

          <label className="flex items-center gap-2 text-sm font-medium cursor-pointer">
            <input
              type="checkbox"
              disabled={localOnly}
              checked={grantConsent}
              onChange={(e) => setGrantConsent(e.target.checked)}
              className="rounded border-slate-300 text-[#4F46E5]"
            />
            <span>Auto-index redacted text with Param 2 after upload</span>
          </label>
        </div>
      </div>

      {/* Dropzone */}
      <div
        {...getRootProps()}
        className={`pp-card p-10 border-2 border-dashed text-center cursor-pointer transition-colors ${
          isDragActive ? 'border-[#4F46E5] bg-[#EEF2FF]/60' : 'border-[#CBD5E1] hover:border-[#4F46E5]'
        }`}
      >
        <input {...getInputProps()} />
        <UploadCloud className="w-10 h-10 text-[#4F46E5] mx-auto mb-3" />
        <p className="font-semibold text-sm sm:text-base text-[#111827]">
          {uploading ? 'Uploading and extracting text locally...' : 'Drag & drop PDF, DOCX, TXT, CSV, or image files here'}
        </p>
        <p className="text-xs text-[#64748B] mt-1">Supports multiple files & bulk import (up to 25 MB per file)</p>
      </div>

      {/* Results List */}
      <div className="space-y-4">
        {entries.map((item, idx) => (
          <div key={idx} className="pp-card p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <div className="font-semibold text-sm text-[#111827]">{item.filename}</div>
                {item.document && (
                  <div className="text-xs text-[#64748B]">
                    Category: {item.document.document_category} • Pages: {item.document.page_count} • Script: {item.document.detected_script}
                  </div>
                )}
              </div>
              <StatusBadge status={item.status} />
            </div>

            {item.error && (
              <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-xs text-red-700 flex items-center gap-2">
                <ShieldAlert className="w-4 h-4 shrink-0" />
                <span>{item.error}</span>
              </div>
            )}

            {item.duplicate_of_id && (
              <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-800 flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 shrink-0" />
                <span>
                  Exact SHA-256 duplicate of <strong>{item.duplicate_of_name}</strong>.
                </span>
              </div>
            )}

            {item.pii_findings.length > 0 && (
              <div className="text-xs text-emerald-700 bg-emerald-50 border border-emerald-200 rounded-xl px-3 py-2 flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                <span>Privacy masking applied: {item.pii_findings.join(', ')}</span>
              </div>
            )}

            {item.document && (
              <div className="space-y-2">
                <label className="block text-xs font-semibold text-[#64748B]">
                  {item.status === 'manual_description_required'
                    ? 'Enter manual searchable description (no OCR is performed):'
                    : 'Editable Embedding Preview Text (sent to Param 2 only if you consent):'}
                </label>
                <textarea
                  rows={4}
                  value={item.editedText}
                  onChange={(e) =>
                    setEntries((prev) => prev.map((x, i) => (i === idx ? { ...x, editedText: e.target.value } : x)))
                  }
                  className="w-full p-3 rounded-xl border border-[#E2E8F0] text-xs font-mono bg-slate-50 focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#4F46E5]"
                />
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => handleSaveManualDescription(idx)}
                    className="px-3.5 py-2 rounded-xl border border-[#E2E8F0] text-xs font-semibold hover:bg-slate-50"
                  >
                    Save Edited Text Locally
                  </button>
                  {!item.document.local_only && (
                    <button
                      type="button"
                      onClick={() => handleConfirmIndex(idx)}
                      className="px-3.5 py-2 rounded-xl bg-[#4F46E5] hover:bg-[#3730A3] text-white text-xs font-semibold flex items-center gap-1.5"
                    >
                      <RefreshCw className="w-3.5 h-3.5" />
                      <span>Consent & Generate Param 2 Embedding</span>
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => navigate(`/documents/${item.document!.id}`)}
                    className="px-3.5 py-2 rounded-xl bg-slate-100 text-xs font-semibold text-[#111827]"
                  >
                    Open Preview →
                  </button>
                </div>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};

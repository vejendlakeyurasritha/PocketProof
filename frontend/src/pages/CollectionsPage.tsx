import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { Download, FolderPlus, Trash2 } from 'lucide-react';
import {
  createCollectionApi,
  deleteCollectionApi,
  downloadBundleZip,
  fetchCollections,
  fetchDocuments,
} from '../services/api';

export const CollectionsPage: React.FC = () => {
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [name, setName] = useState('');
  const [desc, setDesc] = useState('');

  const { data: collections = [] } = useQuery({ queryKey: ['collections'], queryFn: fetchCollections });
  const { data: docs = [] } = useQuery({ queryKey: ['documents'], queryFn: () => fetchDocuments() });
  const docMap = new Map(docs.map((d) => [d.id, d]));

  const createMut = useMutation({
    mutationFn: () => createCollectionApi({ collection_name: name, description: desc || undefined, document_ids: [] }),
    onSuccess: () => {
      setName('');
      setDesc('');
      qc.invalidateQueries({ queryKey: ['collections'] });
    },
  });

  const delMut = useMutation({
    mutationFn: deleteCollectionApi,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['collections'] }),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#111827]">Document Collections</h1>
        <p className="text-sm text-[#64748B]">Group related documents into portable folders and export ZIP bundles.</p>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (name.trim()) createMut.mutate();
        }}
        className="pp-card p-5 grid grid-cols-1 sm:grid-cols-3 gap-3"
      >
        <input
          required
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="New collection name..."
          className="px-3 py-2 rounded-xl border border-[#E2E8F0] text-sm"
        />
        <input
          value={desc}
          onChange={(e) => setDesc(e.target.value)}
          placeholder="Optional description..."
          className="px-3 py-2 rounded-xl border border-[#E2E8F0] text-sm"
        />
        <button
          type="submit"
          className="px-4 py-2 rounded-xl bg-[#4F46E5] text-white text-sm font-semibold flex items-center justify-center gap-1.5"
        >
          <FolderPlus className="w-4 h-4" />
          <span>Create Collection</span>
        </button>
      </form>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {collections.map((col) => (
          <div key={col.id} className="pp-card p-5 space-y-3">
            <div className="flex items-start justify-between gap-2">
              <div>
                <h2 className="font-bold text-base text-[#111827]">{col.collection_name}</h2>
                {col.description && <p className="text-xs text-[#64748B]">{col.description}</p>}
              </div>
              <div className="flex items-center gap-1.5">
                {col.document_ids.length > 0 && (
                  <button
                    type="button"
                    onClick={async () => {
                      const blob = await downloadBundleZip(col.collection_name, col.document_ids);
                      const url = URL.createObjectURL(blob);
                      const a = document.createElement('a');
                      a.href = url;
                      a.download = `${col.collection_name.replace(/\s+/g, '_')}.zip`;
                      a.click();
                      URL.revokeObjectURL(url);
                    }}
                    className="p-1.5 rounded-lg bg-[#EEF2FF] text-[#4F46E5]"
                    aria-label="Download collection ZIP"
                  >
                    <Download className="w-4 h-4" />
                  </button>
                )}
                <button
                  type="button"
                  onClick={() => delMut.mutate(col.id)}
                  className="p-1.5 rounded-lg border border-[#E2E8F0] text-red-600"
                  aria-label="Delete collection"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>

            <div className="space-y-1.5">
              {col.document_ids.length === 0 ? (
                <p className="text-xs text-[#64748B]">No documents added yet. Add from any Document Preview page.</p>
              ) : (
                col.document_ids.map((did) => {
                  const doc = docMap.get(did);
                  return (
                    <button
                      key={did}
                      type="button"
                      onClick={() => navigate(`/documents/${did}`)}
                      className="block w-full text-left px-3 py-2 rounded-lg bg-[#F7F8FC] hover:bg-[#EEF2FF] text-xs font-medium text-[#111827]"
                    >
                      {doc ? `${doc.display_name} (${doc.original_filename})` : did}
                    </button>
                  );
                })
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

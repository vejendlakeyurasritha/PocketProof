import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Download, RefreshCw, RotateCcw } from 'lucide-react';
import { useLocale } from '../hooks/useLocale';
import { fetchSettings, reindexAllApi, resetDemoApi, updateSettingsApi } from '../services/api';
import { StatusBadge } from '../components/common/StatusBadge';
import type { UILanguage } from '../types';

export const SettingsPage: React.FC = () => {
  const { lang, setLang } = useLocale();
  const qc = useQueryClient();
  const [actionMsg, setActionMsg] = useState('');

  const { data } = useQuery({ queryKey: ['settings'], queryFn: fetchSettings });

  const handleLangChange = async (next: UILanguage) => {
    setLang(next);
    await updateSettingsApi({ language: next });
    setActionMsg('Language preference saved.');
  };

  const handleReindex = async () => {
    try {
      const res = await reindexAllApi();
      setActionMsg(`Reindexed ${res.indexed_documents} documents (${res.new_api_embeddings} new embeddings).`);
      qc.invalidateQueries({ queryKey: ['dashboard'] });
    } catch (err: any) {
      setActionMsg(err?.response?.data?.detail || 'Reindex unavailable.');
    }
  };

  const handleResetDemo = async () => {
    const res = await resetDemoApi();
    setActionMsg(`Demo dataset reset: ${res.loaded} documents loaded.`);
    qc.invalidateQueries({ queryKey: ['documents'] });
    qc.invalidateQueries({ queryKey: ['dashboard'] });
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl font-bold text-[#111827]">Settings & Privacy</h1>
        <p className="text-sm text-[#64748B]">Configure interface language, local storage, and BharatGen Param 2 connectivity.</p>
      </div>

      {actionMsg && (
        <div className="p-3.5 rounded-xl bg-[#EEF2FF] border border-[#C7D2FE] text-xs font-medium text-[#3730A3]">
          {actionMsg}
        </div>
      )}

      {/* Language */}
      <div className="pp-card p-5 space-y-3">
        <h2 className="font-bold text-sm text-[#111827]">Preferred Interface Language</h2>
        <p className="text-xs text-[#64748B]">
          Query language is always independent of interface language—you can search in Telugu, Hindi, or English anytime.
        </p>
        <div className="flex flex-wrap gap-2">
          {[
            { code: 'en', label: 'English' },
            { code: 'te', label: 'తెలుగు (Telugu)' },
            { code: 'hi', label: 'हिन्दी (Hindi)' },
          ].map((opt) => (
            <button
              key={opt.code}
              type="button"
              onClick={() => handleLangChange(opt.code as UILanguage)}
              className={`px-4 py-2 rounded-xl text-xs font-semibold border ${
                lang === opt.code
                  ? 'bg-[#4F46E5] text-white border-[#4F46E5]'
                  : 'bg-white text-[#111827] border-[#E2E8F0]'
              }`}
            >
              {opt.label}
            </button>
          ))}
        </div>
      </div>

      {/* Param 2 API Connectivity */}
      <div className="pp-card p-5 space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="font-bold text-sm text-[#111827]">BharatGen Param 2 Connectivity</h2>
          <StatusBadge
            status={data?.param2?.status === 'ready' ? 'completed' : 'pending_api'}
            label={data?.param2?.status === 'ready' ? 'Connected' : 'Awaiting Configuration'}
          />
        </div>
        <div className="text-xs text-[#64748B] space-y-1">
          <div>Model ID: {data?.param2?.model_identifier || 'Not set'}</div>
          <div>Detected Embedding Dimension: {data?.param2?.detected_dimension || 'Pending live check'}</div>
          <div>Status: {data?.param2?.message}</div>
        </div>
      </div>

      {/* Local Storage Info */}
      <div className="pp-card p-5 space-y-2 text-xs text-[#64748B]">
        <h2 className="font-bold text-sm text-[#111827]">Local Storage & Timezone</h2>
        <div>Documents Directory: <code>{data?.storage?.documents_directory}</code></div>
        <div>SQLite Database: <code>{data?.storage?.database_path}</code></div>
        <div>Timezone: <code>{data?.storage?.timezone}</code></div>
      </div>

      {/* Maintenance Actions */}
      <div className="pp-card p-5 flex flex-wrap gap-3">
        <button
          type="button"
          onClick={handleReindex}
          className="px-4 py-2 rounded-xl bg-[#4F46E5] text-white text-xs font-semibold flex items-center gap-1.5"
        >
          <RefreshCw className="w-4 h-4" />
          <span>Reindex Consented Docs</span>
        </button>

        <form method="post" action="/api/settings/export">
          <button
            type="submit"
            className="px-4 py-2 rounded-xl border border-[#E2E8F0] bg-white text-xs font-semibold flex items-center gap-1.5"
          >
            <Download className="w-4 h-4" />
            <span>Export All Documents (ZIP)</span>
          </button>
        </form>

        <button
          type="button"
          onClick={handleResetDemo}
          className="px-4 py-2 rounded-xl border border-[#E2E8F0] bg-white text-xs font-semibold flex items-center gap-1.5 text-amber-700"
        >
          <RotateCcw className="w-4 h-4" />
          <span>Reset Synthetic Demo Data</span>
        </button>
      </div>
    </div>
  );
};

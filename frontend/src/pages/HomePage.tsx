import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Activity,
  ArrowRight,
  CheckSquare,
  CopyCheck,
  FileText,
  Folder,
  Search,
  Sparkles,
  UploadCloud,
} from 'lucide-react';
import { fetchDashboard } from '../services/api';
import { useLocale } from '../hooks/useLocale';
import { StatusBadge } from '../components/common/StatusBadge';

const SAMPLE_QUERIES = [
  {
    lang: 'Telugu',
    text: 'గత సంవత్సరం నేను ఇంటర్న్‌షిప్ పూర్తి చేసిన సర్టిఫికెట్ ఎక్కడ ఉంది?',
  },
  {
    lang: 'English',
    text: 'Show me the document proving that I completed my internship last summer.',
  },
  {
    lang: 'Hindi',
    text: 'मुझे अपना इंटर्नशिप पूरा करने का प्रमाण पत्र दिखाओ।',
  },
  {
    lang: 'Telugu',
    text: 'నా ల్యాప్‌టాప్ కొన్న బిల్లు చూపించు.',
  },
  {
    lang: 'Hindi',
    text: 'मेरा आय प्रमाण पत्र दिखाओ।',
  },
  {
    lang: 'English',
    text: 'Find the bill for my hospital visit last year.',
  },
];

export const HomePage: React.FC = () => {
  const { t, lang } = useLocale();
  const [query, setQuery] = useState('');
  const navigate = useNavigate();

  const { data, isLoading } = useQuery({
    queryKey: ['dashboard'],
    queryFn: fetchDashboard,
  });

  const handleSearch = (qText?: string) => {
    const trimmed = (qText ?? query).trim();
    if (!trimmed) return;
    navigate(`/search?q=${encodeURIComponent(trimmed)}`);
  };

  return (
    <div className="space-y-8">
      {/* Hero Semantic Search */}
      <motion.section
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.25 }}
        className="pp-card p-6 sm:p-10 bg-gradient-to-br from-white via-white to-[#EEF2FF]/60"
      >
        <div className="max-w-3xl mx-auto text-center space-y-4">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#EEF2FF] text-[#3730A3] text-xs font-semibold">
            <Sparkles className="w-3.5 h-3.5" />
            <span>
              BharatGen Param 2 Embedding •{' '}
              {data?.param2.status === 'ready' ? 'Live Connected' : 'Local Keyword Ready / Awaiting API Spec'}
            </span>
          </div>

          <h1 className="text-2xl sm:text-4xl font-bold tracking-tight text-[#111827]">
            {t.home.heading}
          </h1>
          <p className="text-sm sm:text-base text-[#64748B]">{t.home.subheading}</p>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSearch();
            }}
            className="mt-4 flex flex-col sm:flex-row gap-2.5"
          >
            <div className="relative flex-1">
              <Search className="w-5 h-5 text-[#64748B] absolute left-4 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder={t.home.searchPlaceholder}
                className="w-full pl-11 pr-4 py-3.5 rounded-2xl border border-[#CBD5E1] bg-white text-sm sm:text-base text-[#111827] shadow-sm focus:outline-none focus:ring-2 focus:ring-[#4F46E5] focus:border-transparent"
              />
            </div>
            <button
              type="submit"
              className="px-6 py-3.5 rounded-2xl bg-[#4F46E5] hover:bg-[#3730A3] text-white font-semibold text-sm sm:text-base shadow-sm transition-colors flex items-center justify-center gap-2"
            >
              <span>{t.home.searchButton}</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </form>

          {/* Sample Multilingual Queries */}
          <div className="pt-3">
            <p className="text-xs font-medium text-[#64748B] mb-2">{t.home.sampleQueriesTitle}</p>
            <div className="flex flex-wrap justify-center gap-2">
              {SAMPLE_QUERIES.map((sq, idx) => (
                <button
                  key={idx}
                  type="button"
                  onClick={() => handleSearch(sq.text)}
                  className="text-left px-3 py-1.5 rounded-xl bg-white hover:bg-[#EEF2FF] border border-[#E2E8F0] hover:border-[#C7D2FE] text-xs text-[#111827] transition-colors"
                >
                  <span className="font-semibold text-[#4F46E5] mr-1.5">{sq.lang}:</span>
                  <span>{sq.text}</span>
                </button>
              ))}
            </div>
          </div>
        </div>
      </motion.section>

      {/* Dashboard Live Stats */}
      <section className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: t.home.statsTotal, value: data?.stats.total_documents ?? 0, to: '/documents', color: 'text-[#111827]' },
          { label: t.home.statsIndexed, value: data?.stats.indexed_documents ?? 0, to: '/documents', color: 'text-[#059669]' },
          { label: t.home.statsExpiring, value: data?.stats.expiring_soon ?? 0, to: '/health', color: 'text-[#D97706]' },
          { label: t.home.statsDuplicates, value: data?.stats.potential_duplicates ?? 0, to: '/duplicates', color: 'text-[#4F46E5]' },
        ].map((stat, idx) => (
          <button
            key={idx}
            type="button"
            onClick={() => navigate(stat.to)}
            className="pp-card p-5 text-left hover:border-[#C7D2FE] transition-colors"
          >
            <div className="text-xs font-medium text-[#64748B]">{stat.label}</div>
            <div className={`text-2xl sm:text-3xl font-bold mt-1 ${stat.color}`}>
              {isLoading ? '—' : stat.value}
            </div>
          </button>
        ))}
      </section>

      {/* Quick Action Cards */}
      <section className="space-y-3">
        <h2 className="text-base font-semibold text-[#111827]">{t.home.quickActionsTitle}</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
          {[
            { title: t.home.actionUpload, desc: t.home.actionUploadDesc, icon: UploadCloud, to: '/upload' },
            { title: t.home.actionReadiness, desc: t.home.actionReadinessDesc, icon: CheckSquare, to: '/readiness' },
            { title: t.home.actionDuplicates, desc: t.home.actionDuplicatesDesc, icon: CopyCheck, to: '/duplicates' },
            { title: t.home.actionHealth, desc: t.home.actionHealthDesc, icon: Activity, to: '/health' },
          ].map((act, idx) => {
            const Icon = act.icon;
            return (
              <button
                key={idx}
                type="button"
                onClick={() => navigate(act.to)}
                className="pp-card p-5 text-left hover:border-[#4F46E5] transition-all group"
              >
                <div className="w-10 h-10 rounded-xl bg-[#EEF2FF] text-[#4F46E5] flex items-center justify-center mb-3 group-hover:bg-[#4F46E5] group-hover:text-white transition-colors">
                  <Icon className="w-5 h-5" />
                </div>
                <div className="font-semibold text-sm text-[#111827]">{act.title}</div>
                <div className="text-xs text-[#64748B] mt-1 leading-relaxed">{act.desc}</div>
              </button>
            );
          })}
        </div>
      </section>

      {/* Recent Documents & Category Shortcuts */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <section className="xl:col-span-2 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-[#111827]">{t.home.recentDocs}</h2>
            <button
              type="button"
              onClick={() => navigate('/documents')}
              className="text-xs font-semibold text-[#4F46E5] hover:underline"
            >
              View all →
            </button>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {(data?.recent_documents ?? []).map((doc) => (
              <button
                key={doc.id}
                type="button"
                onClick={() => navigate(`/documents/${doc.id}`)}
                className="pp-card p-4 text-left hover:border-[#C7D2FE] transition-colors flex flex-col justify-between gap-2"
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2.5 min-w-0">
                    <FileText className="w-4 h-4 text-[#4F46E5] shrink-0" />
                    <span className="font-semibold text-sm text-[#111827] truncate">{doc.display_name}</span>
                  </div>
                  <StatusBadge status={doc.indexing_status} />
                </div>
                <div className="text-xs text-[#64748B] truncate">
                  {doc.original_filename} • {doc.document_category}
                </div>
              </button>
            ))}
          </div>
        </section>

        <section className="space-y-3">
          <h2 className="text-base font-semibold text-[#111827]">{t.home.categoriesTitle}</h2>
          <div className="pp-card p-3 divide-y divide-[#E2E8F0]">
            {(data?.categories ?? []).slice(0, 8).map((cat) => (
              <button
                key={cat.id}
                type="button"
                onClick={() => navigate(`/documents?category=${encodeURIComponent(cat.name)}`)}
                className="w-full flex items-center justify-between py-2.5 px-2 rounded-lg hover:bg-slate-50 text-sm"
              >
                <span className="flex items-center gap-2 text-[#111827] font-medium">
                  <Folder className="w-4 h-4 text-[#4F46E5]" />
                  <span>{cat.translated_labels?.[lang] || cat.name}</span>
                </span>
                <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-slate-100 text-[#64748B]">
                  {cat.document_count}
                </span>
              </button>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
};

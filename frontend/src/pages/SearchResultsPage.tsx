import React, { useEffect, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { AlertCircle, Download, Eye, FileText, Search, Sparkles, X } from 'lucide-react';
import { fetchCategories, searchDocumentsApi } from '../services/api';
import { StatusBadge } from '../components/common/StatusBadge';
import type { DateFilterChip } from '../types';

export const SearchResultsPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const navigate = useNavigate();

  const initialQ = searchParams.get('q') || '';
  const [inputQ, setInputQ] = useState(initialQ);
  const [activeQ, setActiveQ] = useState(initialQ);
  const [mode, setMode] = useState<'auto' | 'semantic' | 'keyword'>('auto');
  const [category, setCategory] = useState('');
  const [sortBy, setSortBy] = useState('relevance');
  const [activeDateChip, setActiveDateChip] = useState<DateFilterChip | null>(null);

  useEffect(() => {
    const qParam = searchParams.get('q') || '';
    setInputQ(qParam);
    setActiveQ(qParam);
  }, [searchParams]);

  const { data: categories = [] } = useQuery({ queryKey: ['categories'], queryFn: fetchCategories });

  const { data, isFetching, error } = useQuery({
    queryKey: ['search', activeQ, mode, category, sortBy, activeDateChip?.label],
    queryFn: () =>
      searchDocumentsApi(
        activeQ,
        mode,
        {
          category: category || undefined,
          date_from: activeDateChip?.date_from || undefined,
          date_to: activeDateChip?.date_to || undefined,
          year: activeDateChip?.year || undefined,
        },
        sortBy
      ),
    enabled: Boolean(activeQ.trim()),
  });

  const submitSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputQ.trim()) return;
    setActiveDateChip(null);
    setSearchParams({ q: inputQ.trim() });
    setActiveQ(inputQ.trim());
  };

  return (
    <div className="space-y-6">
      {/* Search Bar */}
      <form onSubmit={submitSearch} className="pp-card p-4 flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="w-5 h-5 text-[#64748B] absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={inputQ}
            onChange={(e) => setInputQ(e.target.value)}
            placeholder="Describe the document you remember (English / తెలుగు / हिन्दी)..."
            className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-[#E2E8F0] text-sm focus:outline-none focus:ring-2 focus:ring-[#4F46E5]"
          />
        </div>
        <button
          type="submit"
          className="px-5 py-2.5 rounded-xl bg-[#4F46E5] hover:bg-[#3730A3] text-white text-sm font-semibold"
        >
          Search
        </button>
      </form>

      {/* Controls & Filters */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <select
            value={mode}
            onChange={(e) => setMode(e.target.value as any)}
            className="px-3 py-1.5 rounded-xl border border-[#E2E8F0] bg-white text-xs font-medium"
          >
            <option value="auto">Auto (Param 2 when ready)</option>
            <option value="semantic">Param 2 Semantic Only</option>
            <option value="keyword">Keyword / BM25 Only</option>
          </select>

          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="px-3 py-1.5 rounded-xl border border-[#E2E8F0] bg-white text-xs font-medium"
          >
            <option value="">All Categories</option>
            {categories.map((c) => (
              <option key={c.id} value={c.name}>
                {c.name}
              </option>
            ))}
          </select>

          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value)}
            className="px-3 py-1.5 rounded-xl border border-[#E2E8F0] bg-white text-xs font-medium"
          >
            <option value="relevance">Sort: Relevance</option>
            <option value="date_desc">Sort: Issue Date (Newest)</option>
            <option value="date_asc">Sort: Issue Date (Oldest)</option>
          </select>

          {(category || activeDateChip) && (
            <button
              type="button"
              onClick={() => {
                setCategory('');
                setActiveDateChip(null);
              }}
              className="px-2.5 py-1.5 rounded-xl bg-slate-100 text-xs font-medium flex items-center gap-1"
            >
              <X className="w-3.5 h-3.5" />
              <span>Clear filters</span>
            </button>
          )}
        </div>

        {data && (
          <div className="flex items-center gap-2 text-xs text-[#64748B]">
            <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-[#EEF2FF] text-[#3730A3] font-semibold">
              <Sparkles className="w-3.5 h-3.5" />
              <span>{data.param2_used ? 'Param 2 Semantic' : 'Keyword / BM25'}</span>
            </span>
            <span>
              {data.total_matches} results ({data.latency_ms} ms)
            </span>
          </div>
        )}
      </div>

      {/* Date Filter Chips */}
      {data && data.date_chips.length > 0 && (
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-medium text-[#64748B]">Confirm timeframe:</span>
          {data.date_chips.map((chip, idx) => {
            const selected = activeDateChip?.label === chip.label;
            return (
              <button
                key={idx}
                type="button"
                onClick={() => setActiveDateChip(selected ? null : chip)}
                className={`px-3 py-1 rounded-full text-xs font-medium border transition-colors ${
                  selected
                    ? 'bg-[#4F46E5] text-white border-[#4F46E5]'
                    : 'bg-white text-[#111827] border-[#E2E8F0] hover:border-[#4F46E5]'
                }`}
              >
                {chip.label}
              </button>
            );
          })}
        </div>
      )}

      {data?.message && (
        <div className="p-3.5 rounded-2xl bg-amber-50 border border-amber-200 text-xs text-amber-800 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{data.message}</span>
        </div>
      )}

      {data?.ambiguous && data.results.length >= 2 && (
        <div className="p-3.5 rounded-2xl bg-[#EEF2FF] border border-[#C7D2FE] text-xs text-[#3730A3]">
          Top matches have very close similarity scores. Inspect the highlighted passages or apply a date/category filter above.
        </div>
      )}

      {error && (
        <div className="pp-card p-6 text-sm text-red-700 bg-red-50 border-red-200">
          {(error as any)?.response?.data?.detail || 'Search request failed.'}
        </div>
      )}

      {!activeQ.trim() ? (
        <div className="pp-card p-10 text-center text-sm text-[#64748B]">
          Enter a description in English, Telugu, or Hindi above to search your documents.
        </div>
      ) : isFetching ? (
        <div className="pp-card p-10 text-center text-sm text-[#64748B]">Searching documents...</div>
      ) : data && data.results.length === 0 ? (
        <div className="pp-card p-10 text-center space-y-2">
          <p className="font-semibold text-[#111827]">No matching documents found</p>
          <p className="text-xs text-[#64748B]">
            No document in your collection passed the relevance threshold for "{data.query}".
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {data?.results.map((item, idx) => (
            <div key={item.document.id} className="pp-card p-5 space-y-3 hover:border-[#C7D2FE] transition-colors">
              <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                <div className="space-y-1 min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="text-xs font-bold px-2 py-0.5 rounded-md bg-slate-100 text-[#64748B]">
                      #{idx + 1}
                    </span>
                    <FileText className="w-4 h-4 text-[#4F46E5]" />
                    <h3 className="font-bold text-base text-[#111827]">{item.document.display_name}</h3>
                    <StatusBadge status={item.document.indexing_status} />
                  </div>
                  <div className="text-xs text-[#64748B] flex flex-wrap gap-x-3 gap-y-1">
                    <span>File: {item.document.original_filename}</span>
                    <span>Category: {item.document.document_category}</span>
                    {item.document.document_type && <span>Type: {item.document.document_type}</span>}
                    {item.document.issue_date && <span>Issued: {item.document.issue_date}</span>}
                  </div>
                </div>

                <div className="flex items-center gap-2 shrink-0">
                  {item.semantic_score !== null && (
                    <span
                      title="Cosine similarity score (not a probability)"
                      className="px-2.5 py-1 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-700 text-xs font-semibold"
                    >
                      Similarity: {item.semantic_score.toFixed(3)}
                    </span>
                  )}
                  <button
                    type="button"
                    onClick={() => navigate(`/documents/${item.document.id}?highlight=${encodeURIComponent(activeQ)}`)}
                    className="px-3 py-1.5 rounded-xl bg-[#4F46E5] text-white text-xs font-semibold flex items-center gap-1"
                  >
                    <Eye className="w-3.5 h-3.5" />
                    <span>Preview</span>
                  </button>
                  <a
                    href={`/api/documents/${item.document.id}/download`}
                    className="p-2 rounded-xl border border-[#E2E8F0] text-[#64748B] hover:text-[#111827]"
                    aria-label="Download"
                  >
                    <Download className="w-4 h-4" />
                  </a>
                </div>
              </div>

              {/* Transparent Evidence Passages */}
              {item.matching_passages.length > 0 && (
                <div className="space-y-2">
                  {item.matching_passages.map((p, pidx) => (
                    <div key={pidx} className="p-3 rounded-xl bg-[#F7F8FC] border border-[#E2E8F0] text-xs space-y-1">
                      <div className="flex items-center justify-between text-[#64748B] font-medium">
                        <span>
                          Page {p.page_number}
                          {p.section_heading ? ` • ${p.section_heading}` : ''}
                        </span>
                        {p.similarity_score > 0 && <span>Chunk sim: {p.similarity_score.toFixed(3)}</span>}
                      </div>
                      <p className="text-[#111827] leading-relaxed whitespace-pre-line">{p.text}</p>
                    </div>
                  ))}
                </div>
              )}

              <div className="text-[11px] text-[#64748B]">Ranking evidence: {item.explanation}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

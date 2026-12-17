import React from 'react';

export const StatusBadge: React.FC<{ status: string | null | undefined; label?: string }> = ({ status, label }) => {
  const s = (status || 'unknown').toLowerCase();
  let cls = 'bg-slate-100 text-slate-700 border-slate-200';
  let text = label || status || 'Unknown';

  if (['indexed', 'valid', 'found_and_confirmed', 'completed'].includes(s)) {
    cls = 'bg-emerald-50 text-emerald-700 border-emerald-200';
    if (!label) {
      text = s === 'found_and_confirmed' ? 'Found & Confirmed' : s === 'indexed' ? 'Indexed' : s === 'valid' ? 'Valid' : 'Completed';
    }
  } else if (['expiring_7d', 'expiring_30d', 'possible_match', 'awaiting_indexing_consent', 'manual_review_required', 'pending_api'].includes(s)) {
    cls = 'bg-amber-50 text-amber-700 border-amber-200';
    if (!label) {
      text =
        s === 'expiring_7d'
          ? 'Expiring ≤7d'
          : s === 'expiring_30d'
          ? 'Expiring ≤30d'
          : s === 'possible_match'
          ? 'Possible Match'
          : s === 'awaiting_indexing_consent'
          ? 'Awaiting Consent'
          : s === 'pending_api'
          ? 'Pending API'
          : 'Review Required';
    }
  } else if (['expired', 'failed', 'not_found_in_indexed_documents'].includes(s)) {
    cls = 'bg-red-50 text-red-700 border-red-200';
    if (!label) {
      text =
        s === 'expired'
          ? 'Expired'
          : s === 'failed'
          ? 'Failed'
          : 'Not Found in Indexed Docs';
    }
  } else if (s === 'local_only') {
    cls = 'bg-indigo-50 text-indigo-700 border-indigo-200';
    if (!label) text = 'Local Only';
  } else if (s === 'manual_description_required') {
    cls = 'bg-amber-50 text-amber-700 border-amber-200';
    if (!label) text = 'Manual Description Needed';
  }

  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${cls}`}>
      {text}
    </span>
  );
};

import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { Calendar, Download, Plus, Trash2 } from 'lucide-react';
import {
  createReminderApi,
  deleteReminderApi,
  fetchDocumentHealth,
  fetchDocuments,
  fetchReminders,
} from '../services/api';
import { StatusBadge } from '../components/common/StatusBadge';
import type { DocumentSummary } from '../types';

export const DocumentHealthPage: React.FC = () => {
  const navigate = useNavigate();
  const qc = useQueryClient();

  const { data: health, isLoading } = useQuery({ queryKey: ['doc-health'], queryFn: fetchDocumentHealth });
  const { data: reminders = [] } = useQuery({ queryKey: ['reminders'], queryFn: fetchReminders });
  const { data: docs = [] } = useQuery({ queryKey: ['documents'], queryFn: () => fetchDocuments() });

  const [docId, setDocId] = useState('');
  const [remDate, setRemDate] = useState('');
  const [notes, setNotes] = useState('');

  const addMutation = useMutation({
    mutationFn: () =>
      createReminderApi({
        document_id: docId,
        reminder_date: remDate,
        reminder_type: 'custom',
        notes: notes || undefined,
      }),
    onSuccess: () => {
      setDocId('');
      setRemDate('');
      setNotes('');
      qc.invalidateQueries({ queryKey: ['reminders'] });
    },
  });

  const delMutation = useMutation({
    mutationFn: deleteReminderApi,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['reminders'] }),
  });

  if (isLoading || !health) {
    return <div className="pp-card p-10 text-center text-sm text-[#64748B]">Loading document health...</div>;
  }

  const counts = health.counts;
  const buckets: Record<string, DocumentSummary[]> = health.buckets;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#111827]">Document Expiry & Health</h1>
        <p className="text-sm text-[#64748B]">
          Calculated deterministically using timezone <strong>{health.timezone}</strong> (Reference date:{' '}
          {health.reference_date}). Expiry dates are never fabricated.
        </p>
      </div>

      {/* Health Summary Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        {[
          { label: 'Valid', val: counts.valid, cls: 'text-emerald-700' },
          { label: 'Expiring ≤7d', val: counts.expiring_7d, cls: 'text-amber-600' },
          { label: 'Expiring ≤30d', val: counts.expiring_30d, cls: 'text-amber-700' },
          { label: 'Expired', val: counts.expired, cls: 'text-red-600' },
          { label: 'Unknown Validity', val: counts.unknown, cls: 'text-slate-600' },
          { label: 'Needs Review', val: counts.requires_review, cls: 'text-[#4F46E5]' },
        ].map((card, i) => (
          <div key={i} className="pp-card p-4">
            <div className="text-xs text-[#64748B] font-medium">{card.label}</div>
            <div className={`text-2xl font-bold mt-1 ${card.cls}`}>{card.val}</div>
          </div>
        ))}
      </div>

      {/* Urgent & Expired Documents */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {[
          { title: 'Expiring Soon (≤ 30 Days)', list: [...buckets.expiring_7d, ...buckets.expiring_30d] },
          { title: 'Expired Documents', list: buckets.expired },
        ].map((section, idx) => (
          <div key={idx} className="pp-card p-5 space-y-3">
            <h2 className="font-bold text-sm text-[#111827]">{section.title}</h2>
            {section.list.length === 0 ? (
              <p className="text-xs text-[#64748B]">None in this category.</p>
            ) : (
              <div className="space-y-2.5">
                {section.list.map((d) => (
                  <div
                    key={d.id}
                    className="p-3 rounded-xl border border-[#E2E8F0] flex items-center justify-between gap-2"
                  >
                    <div className="min-w-0">
                      <button
                        type="button"
                        onClick={() => navigate(`/documents/${d.id}`)}
                        className="font-semibold text-xs text-[#4F46E5] hover:underline truncate block"
                      >
                        {d.display_name}
                      </button>
                      <div className="text-[11px] text-[#64748B]">
                        Expiry: {d.expiry_date} ({d.days_until_expiry} days)
                      </div>
                    </div>
                    <StatusBadge status={d.validity_status} />
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>

      {/* Reminders & ICS Calendar Export */}
      <div className="pp-card p-5 space-y-4">
        <h2 className="font-bold text-base text-[#111827]">Reminders & Calendar (.ics) Export</h2>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (docId && remDate) addMutation.mutate();
          }}
          className="grid grid-cols-1 sm:grid-cols-4 gap-3"
        >
          <select
            required
            value={docId}
            onChange={(e) => setDocId(e.target.value)}
            className="px-3 py-2 rounded-xl border border-[#E2E8F0] text-xs bg-white"
          >
            <option value="">Select document...</option>
            {docs.map((d) => (
              <option key={d.id} value={d.id}>
                {d.display_name}
              </option>
            ))}
          </select>
          <input
            required
            type="date"
            value={remDate}
            onChange={(e) => setRemDate(e.target.value)}
            className="px-3 py-2 rounded-xl border border-[#E2E8F0] text-xs"
          />
          <input
            type="text"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Reminder note..."
            className="px-3 py-2 rounded-xl border border-[#E2E8F0] text-xs"
          />
          <button
            type="submit"
            className="px-4 py-2 rounded-xl bg-[#4F46E5] text-white text-xs font-semibold flex items-center justify-center gap-1.5"
          >
            <Plus className="w-4 h-4" />
            <span>Add Reminder</span>
          </button>
        </form>

        <div className="divide-y divide-[#E2E8F0]">
          {reminders.map((r) => (
            <div key={r.id} className="py-3 flex flex-wrap items-center justify-between gap-3 text-xs">
              <div className="flex items-center gap-3">
                <Calendar className="w-4 h-4 text-[#4F46E5]" />
                <div>
                  <div className="font-semibold text-[#111827]">
                    {r.document_name || r.document_id} — {r.reminder_date}
                  </div>
                  {r.notes && <div className="text-[#64748B]">{r.notes}</div>}
                </div>
              </div>
              <div className="flex items-center gap-2">
                <a
                  href={`/api/reminders/${r.id}/ics`}
                  className="px-3 py-1.5 rounded-lg bg-[#EEF2FF] text-[#4F46E5] font-semibold flex items-center gap-1"
                >
                  <Download className="w-3.5 h-3.5" />
                  <span>Export .ICS</span>
                </a>
                <button
                  type="button"
                  onClick={() => delMutation.mutate(r.id)}
                  className="p-1.5 rounded-lg border border-[#E2E8F0] text-red-600"
                  aria-label="Delete reminder"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

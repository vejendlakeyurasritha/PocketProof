import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { CheckCircle2, Download, Plus, Sparkles } from 'lucide-react';
import {
  createTaskApi,
  downloadBundleZip,
  evaluateReadinessApi,
  fetchDocuments,
  fetchTasks,
  matchTasksApi,
} from '../services/api';
import { StatusBadge } from '../components/common/StatusBadge';
import type { ReadinessReport } from '../types';

export const TaskReadinessPage: React.FC = () => {
  const navigate = useNavigate();
  const qc = useQueryClient();

  const [goalQuery, setGoalQuery] = useState('');
  const [selectedTaskId, setSelectedTaskId] = useState('task-scholarship');
  const [manualOverrides, setManualOverrides] = useState<Record<string, string | null>>({});
  const [showCustomModal, setShowCustomModal] = useState(false);

  const [customName, setCustomName] = useState('');
  const [customDesc, setCustomDesc] = useState('');
  const [customReqName, setCustomReqName] = useState('');
  const [customReqDesc, setCustomReqDesc] = useState('');

  const { data: tasks = [] } = useQuery({ queryKey: ['tasks'], queryFn: fetchTasks });
  const { data: allDocs = [] } = useQuery({ queryKey: ['documents'], queryFn: () => fetchDocuments() });

  const { data: report, isFetching } = useQuery<ReadinessReport>({
    queryKey: ['readiness', selectedTaskId, manualOverrides],
    queryFn: () => evaluateReadinessApi(selectedTaskId, manualOverrides),
    enabled: Boolean(selectedTaskId),
  });

  const handleGoalMatch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!goalQuery.trim()) return;
    const matches = await matchTasksApi(goalQuery.trim());
    if (matches.length > 0) {
      setManualOverrides({});
      setSelectedTaskId(matches[0].task.id);
    }
  };

  const handleDownloadZip = async () => {
    if (!report || report.confirmed_document_ids.length === 0) return;
    const blob = await downloadBundleZip(report.task.task_name, report.confirmed_document_ids);
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${report.task.task_name.replace(/\s+/g, '_')}_Bundle.zip`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleCreateCustom = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!customName.trim() || !customReqName.trim()) return;
    const created = await createTaskApi({
      task_name: customName.trim(),
      task_description: customDesc.trim() || customName.trim(),
      requirements: [
        {
          requirement_name: customReqName.trim(),
          requirement_description: customReqDesc.trim() || customReqName.trim(),
          accepted_document_types: [],
          required_or_optional: 'required',
          validity_requirement: 'any',
        },
      ],
    });
    setShowCustomModal(false);
    setCustomName('');
    setCustomDesc('');
    setCustomReqName('');
    setCustomReqDesc('');
    qc.invalidateQueries({ queryKey: ['tasks'] });
    setSelectedTaskId(created.id);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-[#111827]">Purpose-Based Document Readiness</h1>
          <p className="text-sm text-[#64748B]">
            Describe what you are applying for in English, Telugu, or Hindi, or select a checklist below.
          </p>
        </div>
        <button
          type="button"
          onClick={() => setShowCustomModal(true)}
          className="px-4 py-2 rounded-xl border border-[#E2E8F0] bg-white text-xs font-semibold flex items-center gap-1.5 hover:bg-slate-50"
        >
          <Plus className="w-4 h-4" />
          <span>Create Custom Checklist</span>
        </button>
      </div>

      {/* Stage 1: Natural Language Goal Matcher & Predefined Selector */}
      <div className="pp-card p-5 space-y-4">
        <form onSubmit={handleGoalMatch} className="flex flex-col sm:flex-row gap-2.5">
          <input
            type="text"
            value={goalQuery}
            onChange={(e) => setGoalQuery(e.target.value)}
            placeholder="e.g. I want to apply for a scholarship / నాకు స్కాలర్‌షిప్ అప్లై చేయాలి / मुझे नौकरी के लिए दस्तावेज़ तैयार करने हैं"
            className="flex-1 px-4 py-2.5 rounded-xl border border-[#E2E8F0] text-sm focus:outline-none focus:ring-2 focus:ring-[#4F46E5]"
          />
          <button
            type="submit"
            className="px-5 py-2.5 rounded-xl bg-[#4F46E5] hover:bg-[#3730A3] text-white text-sm font-semibold flex items-center justify-center gap-1.5"
          >
            <Sparkles className="w-4 h-4" />
            <span>Match Task</span>
          </button>
        </form>

        <div className="flex flex-wrap gap-2">
          {tasks.map((task) => (
            <button
              key={task.id}
              type="button"
              onClick={() => {
                setManualOverrides({});
                setSelectedTaskId(task.id);
              }}
              className={`px-3 py-1.5 rounded-xl text-xs font-semibold border transition-colors ${
                selectedTaskId === task.id
                  ? 'bg-[#4F46E5] text-white border-[#4F46E5]'
                  : 'bg-white text-[#111827] border-[#E2E8F0] hover:border-[#4F46E5]'
              }`}
            >
              {task.task_name}
            </button>
          ))}
        </div>
      </div>

      {/* Stage 2: Readiness Report */}
      {isFetching || !report ? (
        <div className="pp-card p-10 text-center text-sm text-[#64748B]">Evaluating readiness...</div>
      ) : (
        <div className="space-y-5">
          {/* Summary Banner */}
          <div className="pp-card p-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div className="space-y-1.5">
              <div className="flex items-center gap-2 flex-wrap">
                <h2 className="text-xl font-bold text-[#111827]">{report.task.task_name}</h2>
                <span className="text-xs px-2.5 py-0.5 rounded-full bg-[#EEF2FF] text-[#3730A3] font-medium">
                  {report.matching_mode === 'param2_semantic' ? 'Param 2 Semantic Match' : 'Deterministic Match'}
                </span>
              </div>
              <p className="text-xs text-[#64748B]">
                {report.task.source_reference} (v{report.task.checklist_version})
              </p>
              <div className="text-sm font-medium text-[#111827] pt-1">
                Readiness: <strong>{report.confirmed_required_count}</strong> out of{' '}
                <strong>{report.total_required_count}</strong> mandatory documents confirmed (
                <strong>{report.readiness_percentage}%</strong>)
              </div>
              <div className="w-full max-w-md h-2.5 bg-slate-100 rounded-full overflow-hidden">
                <div
                  className="h-full bg-[#059669] transition-all duration-300"
                  style={{ width: `${report.readiness_percentage}%` }}
                />
              </div>
            </div>

            <button
              type="button"
              disabled={report.confirmed_document_ids.length === 0}
              onClick={handleDownloadZip}
              className="px-5 py-2.5 rounded-xl bg-[#059669] hover:bg-emerald-700 text-white text-sm font-semibold flex items-center gap-2 disabled:opacity-50 shrink-0"
            >
              <Download className="w-4 h-4" />
              <span>Download Confirmed Bundle ({report.confirmed_document_ids.length})</span>
            </button>
          </div>

          {/* Checklist Items */}
          <div className="space-y-3">
            {report.items.map((item) => (
              <div key={item.requirement.id} className="pp-card p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                <div className="space-y-1.5 flex-1">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-bold text-sm text-[#111827]">{item.requirement.requirement_name}</span>
                    <span className="text-[11px] px-2 py-0.5 rounded bg-slate-100 text-[#64748B] uppercase">
                      {item.requirement.required_or_optional}
                    </span>
                    <StatusBadge status={item.status} />
                  </div>
                  <p className="text-xs text-[#64748B]">{item.requirement.requirement_description}</p>
                  <p className="text-xs text-[#111827]">{item.evidence}</p>
                </div>

                <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2 shrink-0">
                  {item.matched_document && (
                    <button
                      type="button"
                      onClick={() => navigate(`/documents/${item.matched_document!.id}`)}
                      className="px-3 py-2 rounded-xl bg-[#EEF2FF] text-[#4F46E5] text-xs font-semibold flex items-center gap-1.5"
                    >
                      <CheckCircle2 className="w-3.5 h-3.5" />
                      <span className="truncate max-w-[180px]">{item.matched_document.display_name}</span>
                    </button>
                  )}

                  <select
                    aria-label={`Select document for ${item.requirement.requirement_name}`}
                    value={manualOverrides[item.requirement.id] ?? item.matched_document?.id ?? ''}
                    onChange={(e) =>
                      setManualOverrides((prev) => ({
                        ...prev,
                        [item.requirement.id]: e.target.value || null,
                      }))
                    }
                    className="px-3 py-2 rounded-xl border border-[#E2E8F0] bg-white text-xs max-w-[240px]"
                  >
                    <option value="">-- Replace / Assign manually --</option>
                    {allDocs.map((d) => (
                      <option key={d.id} value={d.id}>
                        {d.display_name} ({d.original_filename})
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Custom Checklist Modal */}
      {showCustomModal && (
        <div className="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4">
          <form onSubmit={handleCreateCustom} className="pp-card max-w-md w-full p-6 space-y-4">
            <h3 className="font-bold text-lg">Create Custom Checklist</h3>
            <input
              required
              value={customName}
              onChange={(e) => setCustomName(e.target.value)}
              placeholder="Task Name (e.g. Passport Renewal)"
              className="w-full px-3 py-2 rounded-xl border border-[#E2E8F0] text-sm"
            />
            <textarea
              value={customDesc}
              onChange={(e) => setCustomDesc(e.target.value)}
              placeholder="Task description..."
              rows={2}
              className="w-full px-3 py-2 rounded-xl border border-[#E2E8F0] text-sm"
            />
            <input
              required
              value={customReqName}
              onChange={(e) => setCustomReqName(e.target.value)}
              placeholder="First Required Document (e.g. Address Proof)"
              className="w-full px-3 py-2 rounded-xl border border-[#E2E8F0] text-sm"
            />
            <input
              value={customReqDesc}
              onChange={(e) => setCustomReqDesc(e.target.value)}
              placeholder="Requirement description"
              className="w-full px-3 py-2 rounded-xl border border-[#E2E8F0] text-sm"
            />
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setShowCustomModal(false)}
                className="px-4 py-2 rounded-xl border border-[#E2E8F0] text-sm"
              >
                Cancel
              </button>
              <button type="submit" className="px-4 py-2 rounded-xl bg-[#4F46E5] text-white text-sm font-semibold">
                Save Checklist
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
};

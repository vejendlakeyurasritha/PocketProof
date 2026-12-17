import axios from 'axios';
import type {
  CategoryInfo,
  CollectionItem,
  DocumentChunk,
  DocumentFull,
  DocumentSummary,
  DuplicateGroup,
  EvaluationModelResult,
  ReadinessReport,
  RelatedDocument,
  ReminderItem,
  SearchResponse,
  TaskItem,
} from '../types';

export const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
});

export interface DashboardPayload {
  stats: {
    total_documents: number;
    indexed_documents: number;
    expiring_soon: number;
    expired_documents: number;
    potential_duplicates: number;
    collections_count: number;
  };
  recent_documents: DocumentSummary[];
  categories: CategoryInfo[];
  param2: {
    configured: boolean;
    spec_present: boolean;
    spec_confirmed: boolean;
    status: string;
    model_identifier: string | null;
    detected_dimension: number | null;
    message: string;
  };
}

export const fetchDashboard = async (): Promise<DashboardPayload> => {
  const { data } = await api.get('/dashboard');
  return data;
};

export const fetchHealth = async () => {
  const { data } = await api.get('/health');
  return data;
};

export const fetchDocuments = async (params?: Record<string, string | boolean | undefined>): Promise<DocumentSummary[]> => {
  const { data } = await api.get('/documents', { params });
  return data;
};

export const fetchDocumentDetail = async (
  id: string
): Promise<{
  document: DocumentFull;
  chunks: DocumentChunk[];
  category_suggestions: Array<{ category: string; similarity: number | null; method: string; ambiguous: boolean }>;
}> => {
  const { data } = await api.get(`/documents/${id}`);
  return data;
};

export const updateDocument = async (id: string, payload: Partial<DocumentFull>): Promise<DocumentFull> => {
  const { data } = await api.patch(`/documents/${id}`, payload);
  return data;
};

export const deleteDocument = async (id: string): Promise<void> => {
  await api.delete(`/documents/${id}`);
};

export const indexDocument = async (
  id: string,
  payload: { consent_granted: boolean; edited_embedding_text?: string; local_only?: boolean }
): Promise<DocumentFull> => {
  const { data } = await api.post(`/documents/${id}/index`, payload);
  return data;
};

export const fetchRelatedDocuments = async (id: string): Promise<RelatedDocument[]> => {
  const { data } = await api.get(`/documents/${id}/related`);
  return data;
};

export const searchDocumentsApi = async (
  query: string,
  mode: 'auto' | 'semantic' | 'keyword' = 'auto',
  filters?: Record<string, unknown>,
  sortBy: string = 'relevance'
): Promise<SearchResponse> => {
  const endpoint = mode === 'keyword' ? '/search/keyword' : mode === 'semantic' ? '/search/semantic' : '/search';
  const { data } = await api.post(endpoint, { query, top_k: 20, filters, sort_by: sortBy });
  return data;
};

export const fetchCategories = async (): Promise<CategoryInfo[]> => {
  const { data } = await api.get('/categories');
  return data;
};

export const fetchDuplicates = async (): Promise<DuplicateGroup[]> => {
  const { data } = await api.get('/duplicates');
  return data;
};

export const scanDuplicatesApi = async (): Promise<DuplicateGroup[]> => {
  const { data } = await api.post('/duplicates/scan');
  return data;
};

export const fetchTasks = async (): Promise<TaskItem[]> => {
  const { data } = await api.get('/tasks');
  return data;
};

export const matchTasksApi = async (query: string) => {
  const { data } = await api.post('/tasks/match', { query });
  return data as Array<{ task: TaskItem; similarity_score: number; match_method: string }>;
};

export const createTaskApi = async (payload: {
  task_name: string;
  task_description: string;
  requirements: Array<{
    requirement_name: string;
    requirement_description: string;
    accepted_document_types: string[];
    required_or_optional: 'required' | 'optional';
    validity_requirement: string;
  }>;
}): Promise<TaskItem> => {
  const { data } = await api.post('/tasks', payload);
  return data;
};

export const evaluateReadinessApi = async (
  taskId: string,
  manualOverrides: Record<string, string | null> = {}
): Promise<ReadinessReport> => {
  const { data } = await api.post(`/tasks/${taskId}/readiness`, { manual_overrides: manualOverrides });
  return data;
};

export const downloadBundleZip = async (bundleName: string, documentIds: string[]): Promise<Blob> => {
  const { data } = await api.post(
    '/bundles/download',
    { bundle_name: bundleName, document_ids: documentIds },
    { responseType: 'blob' }
  );
  return data;
};

export const fetchDocumentHealth = async () => {
  const { data } = await api.get('/document-health');
  return data;
};

export const fetchReminders = async (): Promise<ReminderItem[]> => {
  const { data } = await api.get('/reminders');
  return data;
};

export const createReminderApi = async (payload: {
  document_id: string;
  reminder_date: string;
  reminder_type: string;
  notes?: string;
}): Promise<ReminderItem> => {
  const { data } = await api.post('/reminders', payload);
  return data;
};

export const deleteReminderApi = async (id: string): Promise<void> => {
  await api.delete(`/reminders/${id}`);
};

export const fetchCollections = async (): Promise<CollectionItem[]> => {
  const { data } = await api.get('/collections');
  return data;
};

export const createCollectionApi = async (payload: {
  collection_name: string;
  description?: string;
  document_ids: string[];
}): Promise<CollectionItem> => {
  const { data } = await api.post('/collections', payload);
  return data;
};

export const addDocToCollectionApi = async (collectionId: string, documentId: string) => {
  const { data } = await api.post(`/collections/${collectionId}/documents/${documentId}`);
  return data;
};

export const deleteCollectionApi = async (id: string): Promise<void> => {
  await api.delete(`/collections/${id}`);
};

export const fetchEvaluationResults = async (): Promise<{
  evaluated: boolean;
  status?: string;
  message?: string;
  run_id?: string;
  models: EvaluationModelResult[];
}> => {
  const { data } = await api.get('/evaluation/results');
  return data;
};

export const fetchSettings = async () => {
  const { data } = await api.get('/settings');
  return data;
};

export const updateSettingsApi = async (payload: Record<string, unknown>) => {
  const { data } = await api.patch('/settings', payload);
  return data;
};

export const reindexAllApi = async () => {
  const { data } = await api.post('/settings/reindex-all', {}, { timeout: 180000 });
  return data;
};

export const resetDemoApi = async () => {
  const { data } = await api.post('/settings/reset-demo', {}, { timeout: 180000 });
  return data;
};

export type UILanguage = 'en' | 'te' | 'hi';

export interface DocumentSummary {
  id: string;
  original_filename: string;
  display_name: string;
  file_size: number;
  mime_type: string;
  page_count: number;
  document_category: string;
  document_type: string | null;
  detected_script: string;
  issue_date: string | null;
  expiry_date: string | null;
  issuer: string | null;
  owner_label: string | null;
  indexing_status: string;
  processing_error: string | null;
  local_only: boolean;
  created_at: string;
  updated_at: string;
  is_favourite: boolean;
  is_demo: boolean;
  validity_status: string | null;
  days_until_expiry: number | null;
  text_snippet: string | null;
}

export interface DocumentFull extends DocumentSummary {
  stored_filename: string;
  file_hash: string;
  extracted_text: string;
  redacted_preview_text: string;
  indexing_consent: boolean;
}

export interface DocumentChunk {
  id: string;
  document_id: string;
  chunk_index: number;
  chunk_text: string;
  page_number: number;
  section_heading: string | null;
  character_start: number;
  character_end: number;
}

export interface CategoryInfo {
  id: string;
  name: string;
  description: string;
  translated_labels: Record<string, string>;
  icon: string;
  document_count: number;
}

export interface MatchingPassage {
  chunk_id: string | null;
  text: string;
  page_number: number;
  section_heading: string | null;
  similarity_score: number;
  matched_terms: string[];
}

export interface SearchResultItem {
  document: DocumentSummary;
  score: number;
  semantic_score: number | null;
  document_similarity: number | null;
  chunk_similarity: number | null;
  keyword_score: number;
  metadata_boost: number;
  matching_passages: MatchingPassage[];
  explanation: string;
}

export interface DateFilterChip {
  label: string;
  year: number | null;
  date_from: string | null;
  date_to: string | null;
}

export interface SearchResponse {
  query: string;
  search_mode: string;
  param2_used: boolean;
  detected_filters: Record<string, unknown>;
  date_chips: DateFilterChip[];
  total_matches: number;
  latency_ms: number;
  ambiguous: boolean;
  message: string | null;
  results: SearchResultItem[];
}

export interface RelatedDocument {
  document: DocumentSummary;
  similarity_score: number;
  shared_signals: string[];
}

export interface ChecklistRequirement {
  id: string;
  task_id: string;
  requirement_name: string;
  requirement_description: string;
  accepted_document_types: string[];
  required_or_optional: string;
  validity_requirement: string;
  source_reference: string;
}

export interface TaskItem {
  id: string;
  task_name: string;
  task_description: string;
  translated_labels: Record<string, string>;
  source_reference: string;
  checklist_version: string;
  is_custom: boolean;
  requirements: ChecklistRequirement[];
}

export interface ReadinessRequirementResult {
  requirement: ChecklistRequirement;
  status: string;
  matched_document: DocumentSummary | null;
  candidate_documents: DocumentSummary[];
  similarity_score: number | null;
  evidence: string;
}

export interface ReadinessReport {
  task: TaskItem;
  matching_mode: string;
  confirmed_required_count: number;
  total_required_count: number;
  readiness_percentage: number;
  items: ReadinessRequirementResult[];
  confirmed_document_ids: string[];
}

export interface DuplicateGroup {
  group_id: string;
  duplicate_type: string;
  label: string;
  reason: string;
  items: {
    document: DocumentSummary;
    similarity_score: number;
    comparison_notes: string;
  }[];
}

export interface CollectionItem {
  id: string;
  collection_name: string;
  description: string | null;
  created_at: string;
  document_ids: string[];
  document_count: number;
}

export interface ReminderItem {
  id: string;
  document_id: string;
  document_name: string | null;
  reminder_date: string;
  reminder_type: string;
  status: string;
  notes: string | null;
  created_at: string;
}

export interface EvaluationModelResult {
  model_name: string;
  dataset_size: number;
  query_count: number;
  metrics: Record<string, number>;
  language_breakdown: Record<string, { count: number; top1_accuracy: number; recall_at_3: number; mrr: number }>;
  failure_examples: Array<{ query_id: string; query: string; language: string; expected: string[]; predicted: string[]; reason: string }>;
  conditions: Record<string, unknown>;
  status: string;
}

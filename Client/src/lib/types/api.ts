export type ProjectStatus = "active" | "archived";

export interface Project {
  id: string;
  name: string;
  description?: string | null;
  goal?: string | null;
  status: ProjectStatus;
  created_at: string;
  updated_at?: string;
  recent_run_count?: number;
}

export interface Mode {
  key: string;
  name: string;
  description?: string;
  required_inputs?: string[];
  retrieval?: {
    folders?: string[];
    tags?: string[];
    max_chunks?: number;
  };
  generation?: {
    concepts_count?: number;
    output_format?: string[];
  };
  clarification?: {
    max_questions?: number;
    question_focus?: string[];
  };
  quality_criteria?: Array<{
    key: string;
    description: string;
  }>;
}

export type RunStatus =
  | "created"
  | "analyzing_input"
  | "retrieving_context"
  | "concepts_generated"
  | "waiting_for_user_answers"
  | "refining"
  | "evaluating"
  | "needs_improvement"
  | "finalized"
  | "failed";

export interface WorkflowRun {
  id: string;
  project_id: string;
  mode_proposal_id?: string | null;
  mode_key: string;
  input_prompt: string;
  status: RunStatus;
  extracted_intent?: Record<string, unknown> | null;
  retrieved_context?: RetrievedContext | null;
  final_output?: string | null;
  metadata?: Record<string, unknown> | null;
  created_at: string;
  updated_at?: string;
  concepts?: Concept[];
  questions?: Question[];
  answers?: Answer[];
  evaluations?: Evaluation[];
}

export interface Concept {
  id: string;
  run_id: string;
  title: string;
  angle?: string | null;
  summary?: string | null;
  status: "draft" | "selected" | "rejected" | "approved" | "final";
  selected: boolean;
  score?: number | null;
  metadata?: Record<string, unknown> | null;
  created_at: string;
  versions?: ConceptVersion[];
}

export interface ConceptVersion {
  id: string;
  concept_id: string;
  version_number: number;
  content: string;
  change_reason?: string | null;
  metadata?: Record<string, unknown> | null;
  created_at: string;
}

export interface Question {
  id: string;
  run_id: string;
  concept_id?: string | null;
  question_text: string;
  reason?: string | null;
  status: "open" | "answered" | "skipped";
  created_at: string;
}

export interface Answer {
  id: string;
  question_id: string;
  answer_text: string;
  created_at: string;
}

export interface Evaluation {
  id: string;
  concept_version_id: string;
  total_score?: number | null;
  criteria: Record<
    string,
    {
      score: number;
      reason: string;
    }
  >;
  critique?: string | null;
  suggestions?: string | null;
  created_at: string;
}

export interface RetrievedChunk {
  chunk_id: string;
  source_id?: string;
  source_path: string;
  title?: string | null;
  text: string;
  score: number;
  metadata?: Record<string, unknown>;
}

export interface RetrievedContext {
  chunks?: RetrievedChunk[];
  summary?: string;
  sources?: Array<{
    source_path: string;
    title?: string | null;
  }>;
}

export interface HealthResponse {
  status?: string;
  ok?: boolean;
  version?: string;
  model_provider?: string;
  knowledge_vault_path?: string;
  [key: string]: unknown;
}

export interface CreateProjectInput {
  name: string;
  description?: string | null;
  goal?: string | null;
}

export interface CreateRunInput {
  project_id: string;
  mode_key: string;
  input_prompt: string;
  mode_proposal_id?: string | null;
}

export interface CreateRunResponse extends Partial<WorkflowRun> {
  run_id?: string;
  mode_proposal_id?: string | null;
}

export interface RunStartResponse {
  run_id: string;
  status: RunStatus;
  concepts: Concept[];
  questions: Question[];
  retrieved_context?: RetrievedContext | null;
}

export interface KnowledgeIndexInput {
  path: string;
  force: boolean;
}

export interface KnowledgeIndexResponse {
  indexed_files?: number;
  skipped_files?: number;
  chunks_created?: number;
  [key: string]: unknown;
}

export interface KnowledgeSearchInput {
  query: string;
  mode_key?: string;
  project_id?: string;
  limit: number;
}

export interface KnowledgeSearchResponse {
  chunks: RetrievedChunk[];
  summary?: string;
}

export interface GeneratedModeConfig {
  key: string;
  name: string;
  description?: string | null;
  auto_generated: boolean;
  required_inputs: string[];
  retrieval: {
    folders: string[];
    tags: string[];
    max_chunks: number;
  };
  research: {
    web_search_enabled: boolean;
    max_results: number;
    search_depth: "basic" | "advanced" | string;
  };
  generation: {
    concepts_count: number;
    output_format: string[];
  };
  clarification: {
    max_questions: number;
    question_focus: string[];
  };
  refinement: {
    style_rules: string[];
  };
  quality_criteria: Array<{
    key: string;
    description: string;
  }>;
  save: {
    output_folder: string;
    filename_template: string;
  };
}

export interface ModeProposal {
  id: string;
  project_id: string;
  input_prompt: string;
  status: "proposed" | "edited" | "accepted" | string;
  revision: number;
  mode_config: GeneratedModeConfig;
  metadata?: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

export interface ModeProposalAccepted {
  proposal: ModeProposal;
  run: {
    run_id: string;
    status: RunStatus | string;
    mode_proposal_id?: string | null;
  };
}

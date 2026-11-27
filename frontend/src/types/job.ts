export type JobSource =
  | "france_travail"
  | "wttj"
  | "indeed"
  | "hellowork"
  | "meteojob";

export type JobStatus =
  | "new"
  | "draft_ready"
  | "pending_approval"
  | "applied"
  | "dismissed";

export interface FitEvaluation {
  score: number;
  summary: string;
  matching_strengths: string[];
  gaps_or_risks: string[];
  recommended_contract_fit: string;
  recommended_location_fit: string;
  scored_by: string;
  evaluated_at: string;
}

export interface ApplicationDraft {
  cover_letter: string;
  email_subject: string;
  cv_update_suggestions: string[];
  recipient_email: string;
  generated_at: string;
  approved: boolean;
  approved_at?: string | null;
  sent_at?: string | null;
  gmail_message_id?: string | null;
}

export interface JobListing {
  job_id: string;
  source: JobSource;
  title: string;
  company: string;
  location: string;
  url: string;
  description: string;
  contract_type: string;
  salary: string;
  remote_policy: string;
  language_requirement: string;
  contact_email: string;
  external_id: string;
  posted_at: string;
  collected_at: string;
  status: JobStatus;
  evaluation?: FitEvaluation | null;
  draft?: ApplicationDraft | null;
}

export interface SourceStatusInfo {
  last_sync_at: string | null;
  last_count: number;
  status: string;
  error: string | null;
}

export interface HealthStatus {
  status: string;
  brand: string;
  database_mode: "postgresql" | "json_local";
  gemini_configured: boolean;
  gemini_model: string;
  france_travail_configured: boolean;
  gmail_configured: boolean;
  gmail_auth_mode: string;
}

export interface CandidateProfileResponse {
  candidate: {
    name: string;
    email: string;
    location: string;
    english_level: string;
  };
  criteria: {
    roles: string[];
    contracts: string[];
    locations: string[];
    languages: string[];
  };
  cv: {
    filename: string;
    text: string;
    updated_at: string;
  };
}

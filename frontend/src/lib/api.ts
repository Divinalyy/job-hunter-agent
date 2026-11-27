import {
  CandidateProfileResponse,
  HealthStatus,
  JobListing,
  SourceStatusInfo,
} from "@/types/job";

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") || "";

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      ...(init?.body instanceof FormData
        ? {}
        : { "Content-Type": "application/json" }),
      ...(init?.headers || {}),
    },
  });

  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `HTTP ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export async function fetchHealth(): Promise<HealthStatus> {
  return apiFetch("/api/health");
}

export async function fetchJobs(params?: {
  source?: string;
  status?: string;
  min_score?: number;
  contract?: string;
  search?: string;
}): Promise<{ count: number; jobs: JobListing[] }> {
  const sp = new URLSearchParams();
  if (params?.source && params.source !== "all") sp.set("source", params.source);
  if (params?.status && params.status !== "all") sp.set("status", params.status);
  if (params?.min_score) sp.set("min_score", String(params.min_score));
  if (params?.contract && params.contract !== "all")
    sp.set("contract", params.contract);
  if (params?.search) sp.set("search", params.search);
  const qs = sp.toString();
  return apiFetch(`/api/jobs${qs ? `?${qs}` : ""}`);
}

export async function fetchSourcesStatus(): Promise<{
  sources: Record<string, SourceStatusInfo>;
  recent_runs: Array<{
    trigger: string;
    timestamp: string;
    summary: Record<string, unknown>;
  }>;
}> {
  return apiFetch("/api/sources/status");
}

export async function fetchProfile(): Promise<CandidateProfileResponse> {
  return apiFetch("/api/profile");
}

export async function uploadCvFile(
  file: File
): Promise<{ status: string; cv: CandidateProfileResponse["cv"] }> {
  const form = new FormData();
  form.append("file", file);
  return apiFetch("/api/profile/cv", { method: "POST", body: form });
}

export async function triggerManualSearch(): Promise<Record<string, unknown>> {
  return apiFetch("/api/cron/run-search?manual=true", { method: "POST" });
}

export async function seedDemoJobs(): Promise<Record<string, unknown>> {
  return apiFetch("/api/jobs/seed-demo", { method: "POST" });
}

export async function testAnalyzeJob(payload: {
  title: string;
  company: string;
  location: string;
  contract_type: string;
  description: string;
  url?: string;
  source?: string;
  save_to_board?: boolean;
}): Promise<JobListing> {
  return apiFetch("/api/jobs/test-analyze", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function generateJobDraft(jobId: string): Promise<JobListing> {
  return apiFetch(`/api/jobs/${jobId}/draft`, { method: "POST" });
}

export async function reEvaluateJob(jobId: string): Promise<JobListing> {
  return apiFetch(`/api/jobs/{jobId}/evaluate`.replace("{jobId}", jobId), {
    method: "POST",
  });
}

export async function approveAndSendApplication(
  jobId: string,
  payload: {
    approved: boolean;
    recipient_email: string;
    email_subject: string;
    cover_letter: string;
  }
): Promise<{ job: JobListing; delivery: { provider: string; message_id: string } }> {
  return apiFetch(`/api/jobs/${jobId}/approve-and-send`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function approveDraftOnly(
  jobId: string,
  payload: {
    approved: boolean;
    recipient_email: string;
    email_subject: string;
    cover_letter: string;
  }
): Promise<{ job: JobListing; delivery: { provider: string; message_id: string } }> {
  return apiFetch(`/api/jobs/${jobId}/approve-draft`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function dismissJob(jobId: string): Promise<JobListing> {
  return apiFetch(`/api/jobs/${jobId}/dismiss`, { method: "POST" });
}

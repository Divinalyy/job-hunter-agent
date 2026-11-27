"use client";

import { useCallback, useEffect, useState } from "react";
import { Header } from "@/components/Header";
import { StatsRow } from "@/components/StatsRow";
import { SourceFilterBar } from "@/components/SourceFilterBar";
import { JobCard } from "@/components/JobCard";
import { ApprovalModal } from "@/components/ApprovalModal";
import { TestAnalyzeModal } from "@/components/TestAnalyzeModal";
import { CvPanel } from "@/components/CvPanel";
import {
  approveAndSendApplication,
  approveDraftOnly,
  dismissJob,
  fetchHealth,
  fetchJobs,
  fetchProfile,
  fetchSourcesStatus,
  generateJobDraft,
  reEvaluateJob,
  seedDemoJobs,
  testAnalyzeJob,
  triggerManualSearch,
  uploadCvFile,
} from "@/lib/api";
import {
  CandidateProfileResponse,
  HealthStatus,
  JobListing,
  SourceStatusInfo,
} from "@/types/job";

export default function DashboardPage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [jobs, setJobs] = useState<JobListing[]>([]);
  const [sources, setSources] = useState<Record<string, SourceStatusInfo>>({});
  const [profile, setProfile] = useState<CandidateProfileResponse | null>(null);

  const [sourceFilter, setSourceFilter] = useState("all");
  const [contractFilter, setContractFilter] = useState("all");
  const [minScore, setMinScore] = useState(1);
  const [searchQuery, setSearchQuery] = useState("");

  const [loading, setLoading] = useState(true);
  const [runningSearch, setRunningSearch] = useState(false);
  const [seeding, setSeeding] = useState(false);
  const [busyJobId, setBusyJobId] = useState<string | null>(null);
  const [activeModalJob, setActiveModalJob] = useState<JobListing | null>(null);
  const [showTestAnalyze, setShowTestAnalyze] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    try {
      const [healthRes, jobsRes, srcRes, profRes] = await Promise.all([
        fetchHealth(),
        fetchJobs({
          source: sourceFilter,
          contract: contractFilter,
          min_score: minScore,
          search: searchQuery,
        }),
        fetchSourcesStatus(),
        fetchProfile(),
      ]);
      setHealth(healthRes);
      setJobs(jobsRes.jobs.filter((j) => j.status !== "dismissed"));
      setSources(srcRes.sources);
      setProfile(profRes);
    } catch (err) {
      setToast(
        err instanceof Error
          ? `Connexion API en attente : ${err.message}`
          : "Impossible de joindre le backend."
      );
    } finally {
      setLoading(false);
    }
  }, [sourceFilter, contractFilter, minScore, searchQuery]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  async function handleRunSearch() {
    setRunningSearch(true);
    try {
      const res = await triggerManualSearch();
      if (res.status === "optional_disabled") {
        setToast(
          "France Travail ignoré (optionnel). Offres existantes vérifiées & scorées !"
        );
      } else {
        setToast(
          `Collecte France Travail terminée (${res.collected ?? 0} offres).`
        );
      }
      await loadAll();
    } catch (err) {
      setToast(err instanceof Error ? err.message : "Échec de la collecte");
    } finally {
      setRunningSearch(false);
    }
  }

  async function handleSeedDemo() {
    setSeeding(true);
    try {
      await seedDemoJobs();
      setToast("Offres de démonstration (WTTJ, Indeed, HelloWork, Meteojob) chargées et notées.");
      await loadAll();
    } catch (err) {
      setToast(err instanceof Error ? err.message : "Échec chargement démo");
    } finally {
      setSeeding(false);
    }
  }

  async function handleTestAnalyze(payload: {
    title: string;
    company: string;
    location: string;
    contract_type: string;
    description: string;
    save_to_board: boolean;
  }) {
    const analyzed = await testAnalyzeJob(payload);
    if (payload.save_to_board) {
      await loadAll();
    }
    setToast(
      `Analyse terminée : ${analyzed.evaluation?.score ?? "—"}/10 (${analyzed.evaluation?.scored_by ?? "gemini"}).`
    );
    return analyzed;
  }

  async function handleGenerateDraft(job: JobListing) {
    if (job.draft) {
      setActiveModalJob(job);
      return;
    }
    setBusyJobId(job.job_id);
    try {
      const updated = await generateJobDraft(job.job_id);
      setJobs((prev) =>
        prev.map((j) => (j.job_id === updated.job_id ? updated : j))
      );
      setActiveModalJob(updated);
    } catch (err) {
      setToast(err instanceof Error ? err.message : "Erreur génération brouillon");
    } finally {
      setBusyJobId(null);
    }
  }

  async function handleReEvaluate(jobId: string) {
    setBusyJobId(jobId);
    try {
      const updated = await reEvaluateJob(jobId);
      setJobs((prev) =>
        prev.map((j) => (j.job_id === updated.job_id ? updated : j))
      );
      setToast(`Offre ré-évaluée : ${updated.evaluation?.score ?? "—"}/10.`);
    } finally {
      setBusyJobId(null);
    }
  }

  async function handleDismiss(jobId: string) {
    setBusyJobId(jobId);
    try {
      await dismissJob(jobId);
      setJobs((prev) => prev.filter((j) => j.job_id !== jobId));
    } finally {
      setBusyJobId(null);
    }
  }

  async function handleApproveAndSend(
    jobId: string,
    payload: {
      approved: boolean;
      recipient_email: string;
      email_subject: string;
      cover_letter: string;
    }
  ) {
    const res = await approveAndSendApplication(jobId, payload);
    setJobs((prev) =>
      prev.map((j) => (j.job_id === res.job.job_id ? res.job : j))
    );
    setToast(`Candidature approuvée et envoyée via ${res.delivery.provider} !`);
  }

  async function handleApproveDraftOnly(
    jobId: string,
    payload: {
      approved: boolean;
      recipient_email: string;
      email_subject: string;
      cover_letter: string;
    }
  ) {
    const res = await approveDraftOnly(jobId, payload);
    setJobs((prev) =>
      prev.map((j) => (j.job_id === res.job.job_id ? res.job : j))
    );
    setToast("Brouillon validé et enregistré (mode copie manuelle).");
  }

  async function handleUploadCv(file: File) {
    await uploadCvFile(file);
    await loadAll();
  }

  return (
    <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <Header
        health={health}
        onRunSearch={handleRunSearch}
        onSeedDemo={handleSeedDemo}
        onOpenTestAnalyze={() => setShowTestAnalyze(true)}
        runningSearch={runningSearch}
        seeding={seeding}
      />

      {toast && (
        <div className="glass-panel rounded-2xl px-4 py-3 text-xs sm:text-sm text-emerald-200 border border-emerald-400/30 flex items-center justify-between">
          <span>{toast}</span>
          <button
            onClick={() => setToast(null)}
            className="text-slate-400 hover:text-white ml-4"
          >
            Fermer
          </button>
        </div>
      )}

      <StatsRow
        jobs={jobs}
        sources={sources}
        franceTravailConfigured={Boolean(health?.france_travail_configured)}
      />

      <div className="grid lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-8 space-y-4">
          <SourceFilterBar
            source={sourceFilter}
            setSource={setSourceFilter}
            contract={contractFilter}
            setContract={setContractFilter}
            minScore={minScore}
            setMinScore={setMinScore}
            search={searchQuery}
            setSearch={setSearchQuery}
          />

          {loading ? (
            <div className="glass-panel rounded-3xl p-10 text-center text-sm text-slate-400">
              Chargement des offres et scores Gemini...
            </div>
          ) : jobs.length === 0 ? (
            <div className="glass-panel rounded-3xl p-10 text-center space-y-3">
              <p className="text-sm text-slate-300">
                Aucune offre ne correspond aux filtres actuels.
              </p>
              <p className="text-xs text-slate-400">
                Cliquez sur <strong>Tester une analyse IA</strong>,{" "}
                <strong>Charger démo</strong> ou synchronisez WTTJ / Indeed / HelloWork /
                Meteojob via l&apos;extension Chrome MV3.
              </p>
            </div>
          ) : (
            <div className="grid md:grid-cols-2 gap-4">
              {jobs.map((job) => (
                <JobCard
                  key={job.job_id}
                  job={job}
                  onGenerateDraft={handleGenerateDraft}
                  onReEvaluate={handleReEvaluate}
                  onDismiss={handleDismiss}
                  busyJobId={busyJobId}
                />
              ))}
            </div>
          )}
        </div>

        <div className="lg:col-span-4">
          <CvPanel profile={profile} onUploadCv={handleUploadCv} />
        </div>
      </div>

      {activeModalJob && (
        <ApprovalModal
          job={activeModalJob}
          gmailConfigured={Boolean(health?.gmail_configured)}
          onClose={() => setActiveModalJob(null)}
          onApproveAndSend={handleApproveAndSend}
          onApproveDraftOnly={handleApproveDraftOnly}
        />
      )}

      {showTestAnalyze && (
        <TestAnalyzeModal
          onClose={() => setShowTestAnalyze(false)}
          onAnalyze={handleTestAnalyze}
        />
      )}
    </main>
  );
}

"use client";

import { useState } from "react";
import { JobListing } from "@/types/job";
import { FlaskConical, Sparkles, X } from "lucide-react";

interface TestAnalyzeModalProps {
  onClose: () => void;
  onAnalyze: (payload: {
    title: string;
    company: string;
    location: string;
    contract_type: string;
    description: string;
    save_to_board: boolean;
  }) => Promise<JobListing>;
}

export function TestAnalyzeModal({ onClose, onAnalyze }: TestAnalyzeModalProps) {
  const [title, setTitle] = useState(
    "Coordinatrice de projet & Assistante administrative (Alternance)"
  );
  const [company, setCompany] = useState("Studio Horizon Île-de-France");
  const [location, setLocation] = useState("Paris 12e / Télétravail 2j");
  const [contractType, setContractType] = useState("Alternance (12-24 mois)");
  const [description, setDescription] = useState(
    "Rattachée à la direction des opérations, vous gérez la coordination administrative des projets, le suivi des devis et factures clients, la préparation des éléments de TVA, l'organisation d'agenda et les comptes rendus sur Word/Excel/PowerPoint. Français courant, anglais B1 apprécié."
  );
  const [saveToBoard, setSaveToBoard] = useState(true);
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState<JobListing | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setRunning(true);
    setError(null);
    try {
      const analyzed = await onAnalyze({
        title,
        company,
        location,
        contract_type: contractType,
        description,
        save_to_board: saveToBoard,
      });
      setResult(analyzed);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Échec de l'analyse IA.");
    } finally {
      setRunning(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-md flex items-center justify-center p-4">
      <div className="glass-panel rounded-3xl max-w-2xl w-full max-h-[90vh] overflow-y-auto p-6 space-y-5">
        <div className="flex items-start justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-1.5 text-xs font-semibold text-indigo-300 uppercase tracking-wider">
              <FlaskConical className="w-3.5 h-3.5" />
              Test manuel • Gemini 2.5 Flash vs CV 2026.pdf.pdf
            </div>
            <h2 className="text-xl font-bold text-white mt-1">
              Tester l&apos;analyse IA d&apos;une offre
            </h2>
          </div>
          <button
            onClick={onClose}
            className="glass-subtle p-2 rounded-xl text-slate-300 hover:text-white"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3.5">
          <div className="grid sm:grid-cols-2 gap-3">
            <label className="block space-y-1 text-xs text-slate-300">
              <span>Intitulé du poste</span>
              <input
                required
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                className="w-full bg-slate-900/80 border border-slate-700 rounded-xl px-3 py-2 text-sm text-white"
              />
            </label>
            <label className="block space-y-1 text-xs text-slate-300">
              <span>Entreprise</span>
              <input
                required
                value={company}
                onChange={(e) => setCompany(e.target.value)}
                className="w-full bg-slate-900/80 border border-slate-700 rounded-xl px-3 py-2 text-sm text-white"
              />
            </label>
            <label className="block space-y-1 text-xs text-slate-300">
              <span>Localisation</span>
              <input
                required
                value={location}
                onChange={(e) => setLocation(e.target.value)}
                className="w-full bg-slate-900/80 border border-slate-700 rounded-xl px-3 py-2 text-sm text-white"
              />
            </label>
            <label className="block space-y-1 text-xs text-slate-300">
              <span>Type de contrat</span>
              <input
                required
                value={contractType}
                onChange={(e) => setContractType(e.target.value)}
                className="w-full bg-slate-900/80 border border-slate-700 rounded-xl px-3 py-2 text-sm text-white"
              />
            </label>
          </div>

          <label className="block space-y-1 text-xs text-slate-300">
            <span>Description de l&apos;offre</span>
            <textarea
              required
              rows={5}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="w-full bg-slate-900/80 border border-slate-700 rounded-2xl p-3 text-sm text-slate-100"
            />
          </label>

          <label className="flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={saveToBoard}
              onChange={(e) => setSaveToBoard(e.target.checked)}
              className="accent-emerald-500"
            />
            Ajouter l&apos;offre notée au tableau de bord
          </label>

          {error && (
            <div className="text-xs text-rose-300 bg-rose-500/15 border border-rose-400/30 rounded-xl p-3">
              {error}
            </div>
          )}

          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={onClose}
              className="glass-subtle px-4 py-2 rounded-xl text-xs font-semibold text-slate-200"
            >
              Fermer
            </button>
            <button
              type="submit"
              disabled={running}
              className="bg-gradient-to-r from-indigo-500 to-emerald-500 text-white font-semibold text-xs sm:text-sm px-5 py-2.5 rounded-xl inline-flex items-center gap-2 disabled:opacity-50"
            >
              <Sparkles className="w-4 h-4" />
              {running ? "Analyse Gemini en cours..." : "Analyser maintenant (1-10)"}
            </button>
          </div>
        </form>

        {result?.evaluation && (
          <div className="glass-subtle rounded-2xl p-4 space-y-3 border border-emerald-400/30">
            <div className="flex items-center justify-between">
              <div className="text-sm font-bold text-white">
                Résultat : {result.evaluation.score} / 10
              </div>
              <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300">
                {result.evaluation.scored_by}
              </span>
            </div>
            <p className="text-xs text-slate-200 leading-relaxed">
              {result.evaluation.summary}
            </p>
            <div className="flex flex-wrap gap-1.5">
              {result.evaluation.matching_strengths.map((s, i) => (
                <span
                  key={i}
                  className="text-[11px] px-2 py-0.5 rounded-md bg-emerald-500/15 text-emerald-200"
                >
                  + {s}
                </span>
              ))}
              {result.evaluation.gaps_or_risks.map((g, i) => (
                <span
                  key={i}
                  className="text-[11px] px-2 py-0.5 rounded-md bg-amber-500/15 text-amber-200"
                >
                  ! {g}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

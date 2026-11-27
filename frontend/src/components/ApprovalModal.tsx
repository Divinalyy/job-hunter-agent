"use client";

import { useState } from "react";
import { JobListing } from "@/types/job";
import { Check, CheckSquare, Copy, Send, Sparkles, X } from "lucide-react";

interface ApprovalModalProps {
  job: JobListing;
  gmailConfigured: boolean;
  onClose: () => void;
  onApproveAndSend: (
    jobId: string,
    payload: {
      approved: boolean;
      recipient_email: string;
      email_subject: string;
      cover_letter: string;
    }
  ) => Promise<void>;
  onApproveDraftOnly: (
    jobId: string,
    payload: {
      approved: boolean;
      recipient_email: string;
      email_subject: string;
      cover_letter: string;
    }
  ) => Promise<void>;
}

export function ApprovalModal({
  job,
  gmailConfigured,
  onClose,
  onApproveAndSend,
  onApproveDraftOnly,
}: ApprovalModalProps) {
  const [recipientEmail, setRecipientEmail] = useState(
    job.draft?.recipient_email || job.contact_email || ""
  );
  const [subject, setSubject] = useState(
    job.draft?.email_subject || `Candidature — ${job.title} — Divina Luyeye`
  );
  const [coverLetter, setCoverLetter] = useState(job.draft?.cover_letter || "");
  const [confirmed, setConfirmed] = useState(false);
  const [copied, setCopied] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleCopy() {
    const content = `Objet : ${subject}\n\n${coverLetter}`;
    await navigator.clipboard.writeText(content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!confirmed) {
      setError("Cochez la case de validation explicite avant de confirmer.");
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const payload = {
        approved: true,
        recipient_email: recipientEmail,
        email_subject: subject,
        cover_letter: coverLetter,
      };
      if (gmailConfigured) {
        await onApproveAndSend(job.job_id, payload);
      } else {
        await onApproveDraftOnly(job.job_id, payload);
      }
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur lors de l'action.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-md flex items-center justify-center p-4">
      <div className="glass-panel rounded-3xl max-w-3xl w-full max-h-[90vh] overflow-y-auto p-6 space-y-5">
        <div className="flex items-start justify-between gap-4">
          <div>
            <div className="text-xs font-semibold text-emerald-300 uppercase tracking-wider">
              {gmailConfigured
                ? "Validation humaine requise avant envoi Gmail"
                : "Mode brouillon (Gmail OAuth optionnel non configuré)"}
            </div>
            <h2 className="text-xl font-bold text-white mt-1">
              {job.title} — {job.company}
            </h2>
          </div>
          <button
            onClick={onClose}
            className="glass-subtle p-2 rounded-xl text-slate-300 hover:text-white"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {!gmailConfigured && (
          <div className="text-xs text-sky-200 bg-sky-500/15 border border-sky-400/30 rounded-2xl p-3.5">
            Les identifiants Gmail OAuth ne sont pas encore renseignés dans <code>.env</code>.
            Vous pouvez modifier ce brouillon, le copier en 1 clic et le sauvegarder comme validé sans blocage.
          </div>
        )}

        {job.draft?.cv_update_suggestions &&
          job.draft.cv_update_suggestions.length > 0 && (
            <div className="glass-subtle rounded-2xl p-4 space-y-2 border border-indigo-400/25">
              <div className="flex items-center gap-2 text-xs font-semibold text-indigo-300 uppercase">
                <Sparkles className="w-4 h-4" />
                Suggestions d&apos;adaptation du CV (Gemini)
              </div>
              <ul className="space-y-1.5 text-xs text-slate-200 list-disc list-inside">
                {job.draft.cv_update_suggestions.map((tip, idx) => (
                  <li key={idx}>{tip}</li>
                ))}
              </ul>
            </div>
          )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid sm:grid-cols-2 gap-3">
            <label className="block space-y-1 text-xs text-slate-300">
              <span>
                Destinataire {gmailConfigured ? "(requis pour Gmail)" : "(optionnel)"}
              </span>
              <input
                required={gmailConfigured}
                type="email"
                value={recipientEmail}
                onChange={(e) => setRecipientEmail(e.target.value)}
                placeholder="recrutement@entreprise.fr"
                className="w-full bg-slate-900/80 border border-slate-700 rounded-xl px-3 py-2 text-sm text-white"
              />
            </label>

            <label className="block space-y-1 text-xs text-slate-300">
              <span>Objet de l&apos;e-mail</span>
              <input
                required
                type="text"
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                className="w-full bg-slate-900/80 border border-slate-700 rounded-xl px-3 py-2 text-sm text-white"
              />
            </label>
          </div>

          <label className="block space-y-1 text-xs text-slate-300">
            <span>Lettre de motivation personnalisée (modifiable)</span>
            <textarea
              required
              rows={10}
              value={coverLetter}
              onChange={(e) => setCoverLetter(e.target.value)}
              className="w-full bg-slate-900/80 border border-slate-700 rounded-2xl p-3.5 text-sm text-slate-100 leading-relaxed"
            />
          </label>

          <label className="flex items-start gap-2.5 text-xs text-slate-200 glass-subtle p-3 rounded-xl cursor-pointer">
            <input
              type="checkbox"
              checked={confirmed}
              onChange={(e) => setConfirmed(e.target.checked)}
              className="mt-0.5 accent-emerald-500"
            />
            <span className="inline-flex items-center gap-1.5">
              <CheckSquare className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
              {gmailConfigured
                ? "J'approuve ce message et autorise l'envoi depuis mon compte Gmail (divinaluyeye@gmail.com)."
                : "J'approuve ce brouillon de candidature et l'enregistre dans mon suivi."}
            </span>
          </label>

          {error && (
            <div className="text-xs text-rose-300 bg-rose-500/15 border border-rose-400/30 rounded-xl p-3">
              {error}
            </div>
          )}

          <div className="flex flex-wrap justify-between gap-3">
            <button
              type="button"
              onClick={handleCopy}
              className="glass-subtle hover:bg-slate-700/60 px-4 py-2 rounded-xl text-xs font-semibold text-slate-200 inline-flex items-center gap-1.5"
            >
              {copied ? <Check className="w-4 h-4 text-emerald-400" /> : <Copy className="w-4 h-4" />}
              {copied ? "Copié !" : "Copier lettre + objet"}
            </button>

            <div className="flex gap-3">
              <button
                type="button"
                onClick={onClose}
                className="glass-subtle px-4 py-2 rounded-xl text-xs font-semibold text-slate-200"
              >
                Annuler
              </button>
              <button
                type="submit"
                disabled={submitting || !confirmed}
                className="bg-gradient-to-r from-emerald-500 to-teal-400 text-slate-950 font-semibold text-xs sm:text-sm px-5 py-2.5 rounded-xl inline-flex items-center gap-2 disabled:opacity-40"
              >
                <Send className="w-4 h-4" />
                {submitting
                  ? "Validation..."
                  : gmailConfigured
                  ? "Approuver & Envoyer via Gmail"
                  : "Valider le brouillon"}
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
}

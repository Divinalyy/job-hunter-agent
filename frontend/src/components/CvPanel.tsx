"use client";

import { useState } from "react";
import { CandidateProfileResponse } from "@/types/job";
import { FileText, ShieldCheck, Upload } from "lucide-react";

interface CvPanelProps {
  profile: CandidateProfileResponse | null;
  onUploadCv: (file: File) => Promise<void>;
}

export function CvPanel({ profile, onUploadCv }: CvPanelProps) {
  const [uploading, setUploading] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  async function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setNotice(null);
    try {
      await onUploadCv(file);
      setNotice(`CV « ${file.name} » mis à jour pour le scoring Gemini.`);
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Erreur d'import du CV");
    } finally {
      setUploading(false);
    }
  }

  return (
    <aside className="glass-panel rounded-3xl p-5 space-y-5">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-sm font-semibold text-white">
          <FileText className="w-4 h-4 text-emerald-400" />
          Profil &amp; CV de référence
        </div>
        <label className="cursor-pointer bg-emerald-500/15 hover:bg-emerald-500/25 border border-emerald-400/30 text-emerald-200 text-xs font-semibold px-3 py-1.5 rounded-xl inline-flex items-center gap-1.5">
          <Upload className="w-3.5 h-3.5" />
          {uploading ? "Import..." : "Importer PDF/DOCX"}
          <input
            type="file"
            accept=".pdf,.docx,.txt"
            onChange={handleFileChange}
            className="hidden"
          />
        </label>
      </div>

      {notice && (
        <div className="text-xs text-emerald-200 bg-emerald-500/15 border border-emerald-400/30 rounded-xl px-3 py-2">
          {notice}
        </div>
      )}

      <div className="glass-subtle rounded-2xl p-3.5 space-y-2 text-xs">
        <div className="flex items-center justify-between text-slate-300">
          <span className="font-semibold text-white">
            {profile?.cv.filename || "CV 2026.pdf.pdf"}
          </span>
          <span className="text-slate-400">
            {profile?.candidate.english_level || "Anglais B1"}
          </span>
        </div>
        <p className="text-slate-400 leading-relaxed line-clamp-6 whitespace-pre-line">
          {profile?.cv.text ||
            "Divina Luyeye — Programme Grande École (Istec Paris, 120 ECTS), Secrétaire administrative (SODEFOR, KMCL), Facturation / Devis / TVA."}
        </p>
      </div>

      <div className="space-y-2">
        <div className="text-xs font-semibold text-slate-300 uppercase tracking-wider">
          Rôles ciblés
        </div>
        <div className="flex flex-wrap gap-1.5">
          {(
            profile?.criteria.roles || [
              "Assistante administrative",
              "Office Manager",
              "Coordinatrice de projet",
              "Assistante de gestion",
              "Assistante de direction",
              "Facturation / Devis / TVA",
            ]
          ).map((role) => (
            <span
              key={role}
              className="text-[11px] px-2.5 py-1 rounded-lg bg-slate-800/80 border border-slate-700 text-slate-200"
            >
              {role}
            </span>
          ))}
        </div>
      </div>

      <div className="glass-subtle rounded-2xl p-3.5 flex items-start gap-2.5 text-xs text-slate-300">
        <ShieldCheck className="w-4 h-4 text-sky-400 shrink-0 mt-0.5" />
        <div>
          <span className="font-semibold text-white">Extension Chrome MV3 :</span>{" "}
          envoie directement les offres WTTJ, Indeed, HelloWork et Meteojob vers{" "}
          <code>http://localhost:3000/api/ingest/extension</code> (ou votre URL Vercel).
        </div>
      </div>
    </aside>
  );
}

'use client';

import { useCallback, useEffect, useState } from 'react';
import { BookOpen, FileText, RefreshCw, Trash2, Sparkles } from 'lucide-react';
import {
  fetchStats,
  ingestFile,
  ingestText,
  resetStore,
  type StoreStats,
} from '@/lib/api';

export default function Sidebar() {
  const [text, setText] = useState('');
  const [stats, setStats] = useState<StoreStats>({
    total_documents: 0,
    collection_name: 'knowledge_base',
  });
  const [ingesting, setIngesting] = useState(false);
  const [notice, setNotice] = useState<{ text: string; error?: boolean } | null>(null);

  const loadStats = useCallback(async (showToast = false) => {
    try {
      const data = await fetchStats();
      setStats(data);
      if (showToast) setNotice({ text: 'Store refreshed' });
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Unable to reach API';
      if (showToast) {
        setNotice({ text: `${msg} (start backend with: python main.py api)`, error: true });
      }
    }
  }, []);

  useEffect(() => {
    void loadStats(false);
  }, [loadStats]);

  const handleIngestFiles = async (files: FileList) => {
    setIngesting(true);
    setNotice(null);
    try {
      let totalChunks = 0;
      for (const file of Array.from(files)) {
        const res = await ingestFile(file);
        totalChunks += res.chunks_stored;
      }
      await loadStats(false);
      setNotice({
        text: `Ingested ${files.length} file(s) into ${totalChunks} chunk(s)`,
      });
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'File ingestion failed';
      setNotice({ text: msg, error: true });
    } finally {
      setIngesting(false);
    }
  };

  const handleIngestText = async () => {
    if (!text.trim()) return;
    setIngesting(true);
    setNotice(null);
    try {
      const res = await ingestText(text.trim());
      await loadStats(false);
      setNotice({ text: res.message });
      setText('');
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Text ingestion failed';
      setNotice({ text: msg, error: true });
    } finally {
      setIngesting(false);
    }
  };

  const handleReset = async () => {
    setNotice(null);
    try {
      const res = await resetStore();
      await loadStats(false);
      setNotice({ text: res.message });
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Reset failed';
      setNotice({ text: msg, error: true });
    }
  };

  return (
    <aside className="flex h-full w-full flex-col gap-4 rounded-xl border border-indigo-500/10 bg-[#0d0d26]/80 p-5 backdrop-blur-xl">
      <div className="flex items-center gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500/20 to-fuchsia-500/20 ring-1 ring-indigo-400/30">
          <Sparkles className="h-5 w-5 text-indigo-300" />
        </div>
        <div>
          <div className="text-sm font-bold tracking-[0.18em] text-violet-300">
            SELF-HEALING RAG
          </div>
          <div className="text-[11px] text-slate-500">Control Panel</div>
        </div>
      </div>

      <div className="h-px bg-white/5" />

      <section>
        <h3 className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-indigo-300">
          <BookOpen className="h-3.5 w-3.5" /> Knowledge Base
        </h3>
        <label className="flex cursor-pointer flex-col items-center justify-center gap-1 rounded-lg border border-dashed border-indigo-400/25 bg-indigo-500/5 px-4 py-5 text-center transition hover:border-indigo-400/50 hover:bg-indigo-500/10">
          <FileText className="h-5 w-5 text-indigo-300" />
          <span className="text-xs font-medium text-slate-300">
            Drop PDFs, TXT, MD or DOCX
          </span>
          <span className="text-[10px] text-slate-500">
            or click to browse files
          </span>
          <input
            type="file"
            multiple
            disabled={ingesting}
            className="hidden"
            onChange={(e) => {
              const files = e.target.files;
              if (files && files.length > 0) void handleIngestFiles(files);
              e.target.value = '';
            }}
          />
        </label>
      </section>

      <section>
        <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-indigo-300">
          Paste Text
        </h3>
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Paste your knowledge text here..."
          rows={4}
          className="w-full resize-none rounded-lg border border-white/10 bg-white/5 px-3 py-2 text-xs text-slate-200 outline-none transition placeholder:text-slate-600 focus:border-indigo-400/50"
        />
        <button
          onClick={() => void handleIngestText()}
          disabled={!text.trim() || ingesting}
          className="mt-2 w-full rounded-lg bg-gradient-to-r from-indigo-500 to-violet-500 py-2 text-xs font-semibold text-white transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-40"
        >
          {ingesting ? 'Ingesting…' : 'Ingest Text'}
        </button>
      </section>

      {notice && (
        <div
          className={`rounded-lg border px-3 py-2 text-[11px] ${
            notice.error
              ? 'border-rose-400/20 bg-rose-400/10 text-rose-300'
              : 'border-emerald-400/20 bg-emerald-400/10 text-emerald-300'
          }`}
        >
          {notice.text}
        </div>
      )}

      <div className="h-px bg-white/5" />

      <section>
        <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-indigo-300">
          Store Status
        </h3>
        <div className="flex flex-wrap gap-2">
          <span className="flex items-center gap-1.5 rounded-lg border border-indigo-400/15 bg-indigo-500/10 px-3 py-1.5 text-[11px]">
            <span className="font-bold text-violet-300">{stats.total_documents}</span>
            <span className="text-slate-500">indexed chunks</span>
          </span>
          <span className="flex items-center gap-1.5 rounded-lg border border-indigo-400/15 bg-indigo-500/10 px-3 py-1.5 text-[11px]">
            <span className="font-mono text-slate-400">{stats.collection_name}</span>
          </span>
        </div>
        <div className="mt-3 flex gap-2">
          <button
            onClick={() => void loadStats(true)}
            className="flex flex-1 items-center justify-center gap-1.5 rounded-lg border border-white/10 bg-white/5 py-1.5 text-[11px] font-medium text-slate-300 transition hover:bg-white/10"
          >
            <RefreshCw className="h-3 w-3" /> Refresh
          </button>
          <button
            onClick={() => void handleReset()}
            className="flex flex-1 items-center justify-center gap-1.5 rounded-lg border border-rose-400/20 bg-rose-500/10 py-1.5 text-[11px] font-medium text-rose-300 transition hover:bg-rose-500/20"
          >
            <Trash2 className="h-3 w-3" /> Reset
          </button>
        </div>
      </section>

      <div className="mt-auto pt-4">
        <div className="mb-2 text-center text-[10px] font-semibold uppercase tracking-wider text-slate-600">
          Powered By
        </div>
        <div className="flex flex-wrap justify-center gap-1.5">
          {[
            ['LangChain', 'text-emerald-300 bg-emerald-500/10'],
            ['LangGraph', 'text-indigo-300 bg-indigo-500/10'],
            ['Groq', 'text-orange-300 bg-orange-500/10'],
            ['ChromaDB', 'text-sky-300 bg-sky-500/10'],
            ['RAGAS', 'text-pink-300 bg-pink-500/10'],
          ].map(([name, cls]) => (
            <span
              key={name}
              className={`rounded-md px-2 py-0.5 text-[10px] font-semibold ${cls}`}
            >
              {name}
            </span>
          ))}
        </div>
      </div>
    </aside>
  );
}

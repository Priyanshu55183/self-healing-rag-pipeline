'use client';

import { useCallback, useEffect, useState } from 'react';
import { BookOpen, FileText, RefreshCw, Trash2 } from 'lucide-react';
import {
  fetchStats,
  ingestFile,
  ingestText,
  resetStore,
  type StoreStats,
} from '@/lib/api';

export default function KnowledgePage() {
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
    <div className="mx-auto max-w-3xl space-y-5">
      <div>
        <h1 className="gradient-text text-2xl font-black tracking-tight sm:text-3xl">
          Knowledge Base
        </h1>
        <p className="mt-1 text-sm text-slate-400">
          Upload documents or paste text to build the index your questions are answered from.
        </p>
      </div>

      <div className="grid gap-3 sm:grid-cols-2">
        <div className="glass-card p-4">
          <div className="text-2xl font-extrabold text-slate-100">{stats.total_documents}</div>
          <div className="mt-1 text-[11px] font-semibold uppercase tracking-widest text-slate-500">
            Indexed chunks
          </div>
        </div>
        <div className="glass-card p-4">
          <div className="font-mono text-lg font-bold text-violet-300">{stats.collection_name}</div>
          <div className="mt-1 text-[11px] font-semibold uppercase tracking-widest text-slate-500">
            Collection
          </div>
        </div>
      </div>

      <div className="glass-card p-5">
        <h3 className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-indigo-300">
          <BookOpen className="h-3.5 w-3.5" /> Upload Files
        </h3>
        <label className="flex cursor-pointer flex-col items-center justify-center gap-1 rounded-lg border border-dashed border-indigo-400/25 bg-indigo-500/5 px-4 py-10 text-center transition hover:border-indigo-400/50 hover:bg-indigo-500/10">
          <FileText className="h-6 w-6 text-indigo-300" />
          <span className="text-sm font-medium text-slate-300">
            Drop PDFs, TXT, MD or DOCX
          </span>
          <span className="text-[11px] text-slate-500">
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
      </div>

      <div className="glass-card p-5">
        <h3 className="mb-3 text-xs font-semibold uppercase tracking-wider text-indigo-300">
          Paste Text
        </h3>
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Paste your knowledge text here..."
          rows={6}
          className="w-full resize-none rounded-lg border border-white/10 bg-white/5 px-3 py-2 text-sm text-slate-200 outline-none transition placeholder:text-slate-600 focus:border-indigo-400/50"
        />
        <button
          onClick={() => void handleIngestText()}
          disabled={!text.trim() || ingesting}
          className="mt-3 w-full rounded-lg bg-gradient-to-r from-indigo-500 to-violet-500 py-2.5 text-sm font-semibold text-white transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-40"
        >
          {ingesting ? 'Ingesting…' : 'Ingest Text'}
        </button>
      </div>

      {notice && (
        <div
          className={`rounded-lg border px-3 py-2 text-xs ${
            notice.error
              ? 'border-rose-400/20 bg-rose-400/10 text-rose-300'
              : 'border-emerald-400/20 bg-emerald-400/10 text-emerald-300'
          }`}
        >
          {notice.text}
        </div>
      )}

      <div className="glass-card flex flex-wrap items-center justify-between gap-3 p-5">
        <h3 className="text-xs font-semibold uppercase tracking-wider text-indigo-300">
          Store Maintenance
        </h3>
        <div className="flex w-full gap-2 sm:w-auto">
          <button
            onClick={() => void loadStats(true)}
            className="flex flex-1 items-center justify-center gap-1.5 rounded-lg border border-white/10 bg-white/5 px-4 py-2 text-xs font-medium text-slate-300 transition hover:bg-white/10"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Refresh
          </button>
          <button
            onClick={() => void handleReset()}
            className="flex flex-1 items-center justify-center gap-1.5 rounded-lg border border-rose-400/20 bg-rose-500/10 px-4 py-2 text-xs font-medium text-rose-300 transition hover:bg-rose-500/20"
          >
            <Trash2 className="h-3.5 w-3.5" /> Reset Store
          </button>
        </div>
      </div>
    </div>
  );
}

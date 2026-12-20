'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import Sidebar from '@/components/Sidebar';
import ChatPanel from '@/components/ChatPanel';
import AnalyticsPanel from '@/components/AnalyticsPanel';
import { queryPipeline, type PipelineResult, type StepRun } from '@/lib/api';

export default function Home() {
  const [results, setResults] = useState<PipelineResult[]>([]);
  const [steps, setSteps] = useState<StepRun[]>([]);
  const [animate, setAnimate] = useState(false);
  const [busy, setBusy] = useState(false);
  const [phase, setPhase] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const phaseTimerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    return () => {
      if (phaseTimerRef.current) clearInterval(phaseTimerRef.current);
    };
  }, []);

  const ask = useCallback(
    async (question: string) => {
      if (busy) return;
      setBusy(true);
      setPhase(10);
      setError(null);

      if (phaseTimerRef.current) clearInterval(phaseTimerRef.current);
      phaseTimerRef.current = setInterval(() => {
        setPhase((prev) => (prev < 85 ? prev + 15 : prev));
      }, 1400);

      try {
        const { steps: runSteps, result } = await queryPipeline(question);
        setResults((prev) => [...prev, result]);
        setSteps(runSteps);
        setAnimate(true);
      } catch (err) {
        const message =
          err instanceof Error ? err.message : 'Failed to reach the RAG API server.';
        setError(
          `${message} Make sure the FastAPI server is running (python main.py api).`
        );
      } finally {
        if (phaseTimerRef.current) {
          clearInterval(phaseTimerRef.current);
          phaseTimerRef.current = null;
        }
        setBusy(false);
      }
    },
    [busy]
  );

  return (
    <div className="relative z-10 mx-auto flex h-screen max-w-[1600px] flex-col p-4 lg:p-6">
      <header className="mb-4 shrink-0 text-center">
        <h1 className="gradient-text text-3xl font-black tracking-tight sm:text-4xl">
          Self-Healing RAG Pipeline
        </h1>
        <p className="mt-1 text-sm text-slate-400">
          An AI system that detects and corrects its own mistakes automatically
        </p>
        <div className="mt-3 inline-flex items-center gap-2 rounded-full border border-indigo-400/20 bg-indigo-500/10 px-4 py-1.5 text-[11px] font-medium text-indigo-200">
          HyDE → CRAG → Rerank → LLM-as-Judge → Self-Heal
        </div>
      </header>

      <main className="grid min-h-0 flex-1 gap-4 lg:grid-cols-[280px_minmax(0,1fr)_minmax(0,1fr)] xl:gap-5">
        <div className="hidden min-h-0 lg:block">
          <Sidebar />
        </div>

        <div className="glass-card min-h-0 p-4">
          <ChatPanel entries={results} onAsk={ask} busy={busy} phase={phase} error={error} />
        </div>

        <div className="scrollbar-slim min-h-0 overflow-y-auto pr-1">
          <AnalyticsPanel latest={results[results.length - 1] ?? null} steps={steps} animate={animate} />
        </div>
      </main>

      <footer className="mt-3 shrink-0 border-t border-white/5 pt-3 text-center">
        <p className="text-[11px] text-slate-600">
          Built with LangChain · LangGraph · Groq · ChromaDB · Sentence-Transformers · RAGAS
        </p>
        <p className="mt-0.5 text-[10px] text-slate-800">
          Self-Healing RAG Pipeline — Closed-loop AI with 4 healing layers
        </p>
      </footer>
    </div>
  );
}

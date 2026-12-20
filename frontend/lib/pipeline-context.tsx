'use client';

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from 'react';
import {
  queryPipeline,
  type PipelineResult,
  type StepRun,
} from '@/lib/api';

interface PipelineContextValue {
  results: PipelineResult[];
  steps: StepRun[];
  animate: boolean;
  busy: boolean;
  phase: number;
  error: string | null;
  ask: (question: string) => Promise<void>;
}

const PipelineContext = createContext<PipelineContextValue | null>(null);

export function PipelineProvider({ children }: { children: ReactNode }) {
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
    <PipelineContext.Provider
      value={{ results, steps, animate, busy, phase, error, ask }}
    >
      {children}
    </PipelineContext.Provider>
  );
}

export function usePipeline(): PipelineContextValue {
  const ctx = useContext(PipelineContext);
  if (!ctx) {
    throw new Error('usePipeline must be used within PipelineProvider');
  }
  return ctx;
}

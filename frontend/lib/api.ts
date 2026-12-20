export interface HealingEvent {
  type: 'web_fallback' | 'hallucination' | 'irrelevant' | 'rewrite';
  title: string;
  detail: string;
}

export interface Source {
  name: string;
  snippet: string;
  score: number | null;
}

export interface PipelineMetrics {
  totalMs: number;
  stepTimings: Record<string, number>;
  docsRetrieved: number;
  docsRelevant: number;
  docsReranked: number;
  hallucinationScore: number;
  relevancyScore: number;
  retries: number;
  rewrites: number;
  healingEvents: HealingEvent[];
  usedWebFallback: boolean;
}

export interface PipelineResult {
  id: string;
  question: string;
  answer: string;
  status: 'pass' | 'healed';
  metrics: PipelineMetrics;
  sources: Source[];
}

export interface StepRun {
  key: string;
  label: string;
  color: string;
  ms: number;
}

export interface StoreStats {
  total_documents: number;
  collection_name: string;
  persist_directory?: string;
}

export interface IngestResponse {
  chunks_stored: number;
  message: string;
}

export const SUGGESTED_QUESTIONS = [
  'What is RAG and how does self-healing work?',
  'Explain the key concepts in my indexed documents.',
  'Summarize the main findings from the uploaded files.',
  'What are the benefits of corrective RAG?',
];

export function getApiBaseUrl(): string {
  if (process.env.NEXT_PUBLIC_API_URL) {
    return process.env.NEXT_PUBLIC_API_URL.replace(/\/$/, '');
  }
  if (typeof window !== 'undefined') {
    return `${window.location.protocol}//${window.location.hostname}:8000`;
  }
  return 'http://127.0.0.1:8000';
}

export function formatStepMeta(key: string): { label: string; color: string } {
  if (key === 'enhance_query' || key === 'enhance') {
    return { label: 'Query Enhance', color: '#38bdf8' };
  }
  if (key === 'retrieve') {
    return { label: 'Retrieve', color: '#22d3ee' };
  }
  if (key === 'grade_documents' || key === 'grade') {
    return { label: 'CRAG Grade', color: '#60a5fa' };
  }
  if (key === 'web_search') {
    return { label: 'Web Fallback', color: '#fb923c' };
  }
  if (key === 'rerank') {
    return { label: 'Rerank', color: '#2dd4bf' };
  }
  if (key.startsWith('generate')) {
    const suffix = key.split('_')[1];
    const retry = suffix ? Number(suffix) : 0;
    return {
      label: retry > 0 ? `Generate (Retry ${retry})` : 'Generate',
      color: '#fb7185',
    };
  }
  if (key.startsWith('hallucination_check')) {
    const suffix = key.split('_')[2];
    const retry = suffix ? Number(suffix) : 0;
    return {
      label: retry > 0 ? `Hallucination Check (Retry ${retry})` : 'Hallucination Check',
      color: '#fbbf24',
    };
  }
  if (key === 'validate_answer' || key === 'validate') {
    return { label: 'Validate Answer', color: '#34d399' };
  }
  if (key.startsWith('rewrite')) {
    return { label: 'Query Rewrite', color: '#fbbf24' };
  }
  return {
    label: key.replace(/_/g, ' '),
    color: '#818cf8',
  };
}

function mapHealingEvent(raw: Record<string, unknown>): HealingEvent {
  const rawType = String(raw.type ?? '');
  if (rawType === 'web_fallback') {
    const reason = String(raw.reason ?? 'Local documents insufficient');
    const webResults = raw.web_results != null ? ` (${raw.web_results} web results fetched)` : '';
    return {
      type: 'web_fallback',
      title: 'Web Search Fallback',
      detail: `${reason}${webResults}.`,
    };
  }
  if (rawType === 'hallucination_detected') {
    const attempt = raw.attempt ?? 1;
    const confidence = Math.round(Number(raw.confidence ?? 0) * 100);
    const claims = Array.isArray(raw.claims) && raw.claims.length > 0
      ? ` Ungrounded claims: ${raw.claims.slice(0, 2).join('; ')}`
      : '';
    return {
      type: 'hallucination',
      title: 'Hallucination Detected',
      detail: `Attempt #${attempt} flagged with ${confidence}% grounding confidence.${claims}`,
    };
  }
  if (rawType === 'answer_not_relevant') {
    const reason = String(raw.reason ?? 'Answer drifted from the question');
    const confidence = Math.round(Number(raw.confidence ?? 0) * 100);
    return {
      type: 'irrelevant',
      title: 'Answer Off-Topic',
      detail: `${reason} (${confidence}% relevancy confidence).`,
    };
  }
  return {
    type: 'rewrite',
    title: 'Query Rewritten',
    detail: `Rewrote query (attempt #${raw.attempt ?? 1}): "${String(raw.new_query ?? '')}"`,
  };
}

async function parseErrorDetail(res: Response): Promise<string> {
  try {
    const data = await res.json();
    if (typeof data?.detail === 'string') return data.detail;
  } catch {
    // Ignore JSON parse errors on non-JSON error responses
  }
  return `Request failed with status ${res.status}`;
}

export async function queryPipeline(
  question: string
): Promise<{ steps: StepRun[]; result: PipelineResult }> {
  const res = await fetch(`${getApiBaseUrl()}/query`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  });

  if (!res.ok) {
    throw new Error(await parseErrorDetail(res));
  }

  const data = await res.json();
  const rawMetrics = data.metrics ?? {};
  const rawTimings: Record<string, number> = rawMetrics.step_timings ?? {};

  const stepTimings: Record<string, number> = {};
  const steps: StepRun[] = Object.entries(rawTimings).map(([key, ms]) => {
    const roundedMs = Math.round(Number(ms) || 0);
    stepTimings[key] = roundedMs;
    const meta = formatStepMeta(key);
    return {
      key,
      label: meta.label,
      color: meta.color,
      ms: roundedMs,
    };
  });

  const healingEvents: HealingEvent[] = Array.isArray(rawMetrics.healing_events)
    ? rawMetrics.healing_events.map((evt: Record<string, unknown>) => mapHealingEvent(evt))
    : [];

  const sources: Source[] = Array.isArray(data.sources)
    ? data.sources.map((s: Record<string, unknown>) => ({
        name: String(s.source ?? 'Unknown'),
        snippet: String(s.content ?? ''),
        score: typeof s.score === 'number' ? s.score : null,
      }))
    : [];

  const metrics: PipelineMetrics = {
    totalMs: Math.round(Number(data.total_time_ms) || 0),
    stepTimings,
    docsRetrieved: Number(rawMetrics.docs_retrieved ?? 0),
    docsRelevant: Number(rawMetrics.docs_relevant ?? 0),
    docsReranked: Number(rawMetrics.docs_reranked ?? 0),
    hallucinationScore: Number(rawMetrics.hallucination_score ?? 0),
    relevancyScore: Number(rawMetrics.answer_relevancy_score ?? 0),
    retries: Number(rawMetrics.generation_retries ?? 0),
    rewrites: Number(rawMetrics.query_rewrites ?? 0),
    healingEvents,
    usedWebFallback: Boolean(rawMetrics.used_web_fallback),
  };

  const result: PipelineResult = {
    id: `${Date.now()}`,
    question: String(data.question ?? question),
    answer: String(data.answer ?? ''),
    status: healingEvents.length > 0 ? 'healed' : 'pass',
    metrics,
    sources,
  };

  return { steps, result };
}

export async function fetchStats(): Promise<StoreStats> {
  const res = await fetch(`${getApiBaseUrl()}/stats`);
  if (!res.ok) {
    throw new Error(await parseErrorDetail(res));
  }
  return res.json();
}

export async function ingestText(
  text: string,
  source = 'ui_input'
): Promise<IngestResponse> {
  const res = await fetch(`${getApiBaseUrl()}/ingest/text`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, source }),
  });
  if (!res.ok) {
    throw new Error(await parseErrorDetail(res));
  }
  return res.json();
}

export async function ingestFile(file: File): Promise<IngestResponse> {
  const formData = new FormData();
  formData.append('file', file);
  const res = await fetch(`${getApiBaseUrl()}/ingest/file`, {
    method: 'POST',
    body: formData,
  });
  if (!res.ok) {
    throw new Error(await parseErrorDetail(res));
  }
  return res.json();
}

export async function resetStore(): Promise<{ message: string }> {
  const res = await fetch(`${getApiBaseUrl()}/reset`, {
    method: 'DELETE',
  });
  if (!res.ok) {
    throw new Error(await parseErrorDetail(res));
  }
  return res.json();
}

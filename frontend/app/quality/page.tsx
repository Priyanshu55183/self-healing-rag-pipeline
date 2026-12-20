'use client';

import { Gauge } from 'lucide-react';
import { usePipeline } from '@/lib/pipeline-context';
import { ConfidenceGauge, DocumentFunnel } from '@/components/Visualizers';
import PagePlaceholder from '@/components/PagePlaceholder';
import PageHeader from '@/components/PageHeader';

export default function QualityPage() {
  const { results } = usePipeline();
  const latest = results[results.length - 1] ?? null;

  if (!latest) {
    return (
      <PagePlaceholder
        icon={<Gauge className="h-8 w-8 text-slate-600" />}
        title="Quality Scores"
        description="Ask a question on the Chat page to see grounding and relevancy assessments from the LLM-as-Judge layers."
      />
    );
  }

  const m = latest.metrics;

  return (
    <div className="mx-auto max-w-4xl space-y-5">
      <PageHeader
        title="Quality"
        subtitle="LLM-as-Judge confidence assessments for the most recent answer"
      />

      <div className="glass-card p-6">
        <p className="mb-6 truncate text-center text-xs text-slate-500">
          Question: <span className="font-medium text-slate-300">{latest.question}</span>
        </p>
        <div className="flex flex-wrap items-start justify-center gap-14 py-4">
          <ConfidenceGauge
            value={m.hallucinationScore}
            label="Groundedness"
            sub="Hallucination Check"
          />
          <ConfidenceGauge
            value={m.relevancyScore}
            label="Relevancy"
            sub="Answer Validation"
          />
        </div>
      </div>

      <div className="glass-card p-6">
        <h3 className="mb-4 text-xs font-semibold uppercase tracking-wider text-violet-300">
          Document Funnel — Retrieval → CRAG → Reranking
        </h3>
        <DocumentFunnel
          retrieved={m.docsRetrieved}
          relevant={m.docsRelevant}
          reranked={m.docsReranked}
        />
      </div>
    </div>
  );
}

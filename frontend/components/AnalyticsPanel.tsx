'use client';

import { Activity, Gauge, Layers, Stethoscope, Timer } from 'lucide-react';
import type { PipelineResult, StepRun } from '@/lib/api';
import {
  ConfidenceGauge,
  DocumentFunnel,
  HealingTimeline,
  PerformanceBars,
  PipelineFlow,
} from './Visualizers';

function SectionHeader({
  icon,
  title,
  subtitle,
  tone,
}: {
  icon: React.ReactNode;
  title: string;
  subtitle: string;
  tone: string;
}) {
  return (
    <div className="mb-3 flex items-center gap-2.5">
      <div
        className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg ${tone}`}
      >
        {icon}
      </div>
      <div>
        <h3 className="text-sm font-bold text-slate-100">{title}</h3>
        <p className="text-[11px] text-slate-500">{subtitle}</p>
      </div>
    </div>
  );
}

function EmptyAnalytics() {
  return (
    <div className="glass-card flex flex-col items-center justify-center px-6 py-14 text-center">
      <Gauge className="mb-3 h-8 w-8 text-slate-600" />
      <p className="text-sm font-semibold text-slate-400">Analytics Dashboard</p>
      <p className="mt-1 max-w-xs text-xs leading-relaxed text-slate-600">
        Ask a question to see real-time pipeline metrics, confidence gauges,
        document funnel, and healing traces.
      </p>
    </div>
  );
}

export default function AnalyticsPanel({
  latest,
  steps,
  animate,
}: {
  latest: PipelineResult | null;
  steps: StepRun[];
  animate: boolean;
}) {
  if (!latest) return <EmptyAnalytics />;

  const m = latest.metrics;
  const healedKeys = steps
    .filter(
      (s) =>
        (m.healingEvents.some((e) => e.type === 'web_fallback') && s.key === 'web_search') ||
        (m.healingEvents.some((e) => e.type === 'hallucination') &&
          s.key.startsWith('hallucination_check')) ||
        (m.healingEvents.some((e) => e.type === 'irrelevant' || e.type === 'rewrite') &&
          (s.key === 'validate_answer' || s.key.startsWith('rewrite')))
    )
    .map((s) => s.key);

  return (
    <div className="space-y-4">
      <div className="glass-card p-5">
        <SectionHeader
          icon={<Activity className="h-4 w-4 text-indigo-300" />}
          title="Pipeline Flow"
          subtitle="Step-by-step execution with timing"
          tone="border border-indigo-400/20 bg-indigo-500/10"
        />
        <PipelineFlow steps={steps} healedKeys={healedKeys} animate={animate} />
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        {[
          { value: Math.round(m.totalMs), label: 'Time (ms)' },
          { value: m.retries, label: 'Retries' },
          { value: m.rewrites, label: 'Rewrites' },
          { value: m.healingEvents.length, label: 'Heals' },
        ].map((card, i) => (
          <div
            key={card.label}
            className="glass-card animate-float-in p-4 text-center"
            style={{ animationDelay: `${i * 0.06}s` }}
          >
            <div className="text-xl font-extrabold text-slate-100">{card.value}</div>
            <div className="mt-1 text-[10px] font-semibold uppercase tracking-widest text-slate-500">
              {card.label}
            </div>
          </div>
        ))}
      </div>

      <div className="glass-card p-5">
        <SectionHeader
          icon={<Gauge className="h-4 w-4 text-emerald-300" />}
          title="Quality Scores"
          subtitle="LLM-as-Judge confidence assessments"
          tone="border border-emerald-400/20 bg-emerald-500/10"
        />
        <div className="flex flex-wrap justify-center gap-10 py-2">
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

      <div className="glass-card p-5">
        <SectionHeader
          icon={<Layers className="h-4 w-4 text-violet-300" />}
          title="Document Funnel"
          subtitle="Retrieval → CRAG → Reranking"
          tone="border border-violet-400/20 bg-violet-500/10"
        />
        <DocumentFunnel
          retrieved={m.docsRetrieved}
          relevant={m.docsRelevant}
          reranked={m.docsReranked}
        />
      </div>

      <div className="glass-card p-5">
        <SectionHeader
          icon={<Timer className="h-4 w-4 text-sky-300" />}
          title="Performance Breakdown"
          subtitle="Time spent in each pipeline step"
          tone="border border-sky-400/20 bg-sky-500/10"
        />
        <PerformanceBars timings={m.stepTimings} />
      </div>

      {m.healingEvents.length > 0 && (
        <div
          className="glass-card animate-float-in p-5"
          style={{ borderColor: 'rgba(251,146,60,0.2)' }}
        >
          <SectionHeader
            icon={<Stethoscope className="h-4 w-4 text-orange-300" />}
            title="Healing Timeline"
            subtitle={`${m.healingEvents.length} corrective action(s) taken`}
            tone="border border-orange-400/20 bg-orange-500/10"
          />
          <HealingTimeline events={m.healingEvents} />
        </div>
      )}
    </div>
  );
}

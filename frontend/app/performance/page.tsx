'use client';

import { Activity } from 'lucide-react';
import { usePipeline } from '@/lib/pipeline-context';
import { PipelineFlow, PerformanceBars } from '@/components/Visualizers';
import PagePlaceholder from '@/components/PagePlaceholder';
import PageHeader from '@/components/PageHeader';

export default function PerformancePage() {
  const { results, steps, animate } = usePipeline();
  const latest = results[results.length - 1] ?? null;

  if (!latest) {
    return (
      <PagePlaceholder
        icon={<Activity className="h-8 w-8 text-slate-600" />}
        title="Performance Breakdown"
        description="Ask a question on the Chat page to see step-by-step execution timing and throughput metrics."
      />
    );
  }

  const m = latest.metrics;

  return (
    <div className="mx-auto max-w-5xl space-y-5">
      <PageHeader
        title="Performance Breakdown"
        subtitle="How the pipeline spent its time on the most recent question"
      />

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

      <div className="glass-card p-6">
        <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-indigo-300">
          Pipeline Flow — step-by-step execution
        </h3>
        <PipelineFlow steps={steps} healedKeys={[]} animate={animate} />
      </div>

      <div className="glass-card p-6">
        <h3 className="mb-4 text-xs font-semibold uppercase tracking-wider text-sky-300">
          Time per Step
        </h3>
        <PerformanceBars timings={m.stepTimings} />
      </div>
    </div>
  );
}

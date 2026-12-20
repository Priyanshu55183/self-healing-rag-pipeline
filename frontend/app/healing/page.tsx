'use client';

import { Stethoscope } from 'lucide-react';
import { usePipeline } from '@/lib/pipeline-context';
import { HealingTimeline } from '@/components/Visualizers';
import PagePlaceholder from '@/components/PagePlaceholder';
import PageHeader from '@/components/PageHeader';

export default function HealingPage() {
  const { results } = usePipeline();
  const latest = results[results.length - 1] ?? null;

  if (!latest) {
    return (
      <PagePlaceholder
        icon={<Stethoscope className="h-8 w-8 text-slate-600" />}
        title="Healing Timeline"
        description="Ask a question on the Chat page to see the corrective actions the pipeline took — web fallbacks, rewrites, and regeneration."
      />
    );
  }

  const m = latest.metrics;

  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <PageHeader
        title="Self-Healing"
        subtitle="Every corrective action the pipeline took to save the answer"
      />

      {m.healingEvents.length === 0 ? (
        <div className="glass-card p-6 text-center">
          <p className="text-sm font-semibold text-emerald-300">Clean Pass</p>
          <p className="mt-1 text-xs text-slate-500">
            The last answer passed all checks with no healing needed.
          </p>
        </div>
      ) : (
        <div
          className="glass-card animate-float-in p-6"
          style={{ borderColor: 'rgba(251,146,60,0.2)' }}
        >
          <h3 className="mb-5 text-xs font-semibold uppercase tracking-wider text-orange-300">
            {m.healingEvents.length} corrective action(s) taken
          </h3>
          <HealingTimeline events={m.healingEvents} />
        </div>
      )}
    </div>
  );
}

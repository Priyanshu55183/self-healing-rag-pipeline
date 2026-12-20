'use client';

import { useEffect, useState } from 'react';
import { formatStepMeta, type PipelineMetrics } from '@/lib/api';

export interface FlowStep {
  key: string;
  label: string;
  color: string;
  ms: number;
}

export function PipelineFlow({
  steps,
  healedKeys,
  animate,
}: {
  steps: FlowStep[];
  healedKeys: string[];
  animate: boolean;
}) {
  const [visible, setVisible] = useState(animate ? 0 : steps.length);

  useEffect(() => {
    if (!animate) {
      setVisible(steps.length);
      return;
    }
    setVisible(0);
    let i = 0;
    const timer = setInterval(() => {
      i += 1;
      setVisible(i);
      if (i >= steps.length) clearInterval(timer);
    }, 220);
    return () => clearInterval(timer);
  }, [steps, animate]);

  return (
    <div className="flex flex-wrap items-start gap-y-4 py-2">
      {steps.map((step, i) => {
        const healed = healedKeys.includes(step.key);
        const shown = i < visible;
        return (
          <div key={step.key} className="flex items-center">
            <div
              className={`flex min-w-[76px] flex-col items-center gap-1.5 transition-all duration-500 ${
                shown ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-2'
              }`}
            >
              <div
                className={`flex h-11 w-11 items-center justify-center rounded-xl text-xs font-bold ${
                  shown ? 'animate-pulse-ring' : ''
                }`}
                style={{
                  background: healed
                    ? 'rgba(251, 146, 60, 0.15)'
                    : `${step.color}1a`,
                  border: `1.5px solid ${healed ? 'rgba(251,146,60,0.45)' : `${step.color}44`}`,
                  color: step.color,
                }}
              >
                {i + 1}
              </div>
              <span className="text-center text-[10px] font-semibold uppercase leading-tight tracking-wide text-slate-500">
                {step.label}
              </span>
              <span className="font-mono text-[10px] text-slate-600">
                {step.ms}ms
              </span>
            </div>
            {i < steps.length - 1 && (
              <svg
                width="28"
                height="12"
                viewBox="0 0 28 12"
                className={`mx-1 mb-6 shrink-0 transition-opacity duration-500 ${
                  shown ? 'opacity-100' : 'opacity-0'
                }`}
              >
                <line
                  x1="0"
                  y1="6"
                  x2="20"
                  y2="6"
                  stroke={step.color}
                  strokeWidth="2"
                  strokeDasharray="4 4"
                  style={{ animation: 'dash-flow 0.8s linear infinite' }}
                />
                <path d="M20 1 L27 6 L20 11" fill="none" stroke={step.color} strokeWidth="2" strokeLinejoin="round" />
              </svg>
            )}
          </div>
        );
      })}
    </div>
  );
}

export function ConfidenceGauge({
  value,
  label,
  sub,
}: {
  value: number;
  label: string;
  sub: string;
}) {
  const [progress, setProgress] = useState(0);
  useEffect(() => {
    const t = setTimeout(() => setProgress(value), 100);
    return () => clearTimeout(t);
  }, [value]);

  const radius = 40;
  const circumference = 2 * Math.PI * radius;
  const color =
    value >= 0.8 ? '#4ade80' : value >= 0.5 ? '#fbbf24' : '#f87171';

  return (
    <div className="flex flex-col items-center">
      <div className="relative h-[100px] w-[100px]">
        <svg width="100" height="100" viewBox="0 0 100 100" className="-rotate-90">
          <circle cx="50" cy="50" r={radius} fill="none" stroke="rgba(255,255,255,0.06)" strokeWidth="8" />
          <circle
            cx="50"
            cy="50"
            r={radius}
            fill="none"
            stroke={color}
            strokeWidth="8"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={circumference * (1 - progress)}
            style={{ transition: 'stroke-dashoffset 1.1s ease' }}
          />
        </svg>
        <div className="absolute inset-0 flex items-center justify-center text-lg font-extrabold text-slate-100">
          {Math.round(progress * 100)}%
        </div>
      </div>
      <div className="mt-1.5 text-xs font-semibold text-slate-300">{label}</div>
      <div className="text-[10px] text-slate-500">{sub}</div>
    </div>
  );
}

export function DocumentFunnel({
  retrieved,
  relevant,
  reranked,
}: {
  retrieved: number;
  relevant: number;
  reranked: number;
}) {
  const max = Math.max(retrieved, 1);
  const rows = [
    { label: 'Retrieved', count: retrieved, gradient: 'from-indigo-400 to-indigo-600' },
    { label: 'After CRAG', count: relevant, gradient: 'from-violet-400 to-purple-600' },
    { label: 'After Rerank', count: reranked, gradient: 'from-emerald-400 to-emerald-600' },
  ];
  return (
    <div className="space-y-2 py-1">
      {rows.map((row, i) => (
        <div key={row.label} className="flex items-center gap-3">
          <span className="w-20 shrink-0 text-right text-[11px] font-medium text-slate-400">
            {row.label}
          </span>
          <div className="h-7 flex-1 overflow-hidden rounded-lg bg-white/[0.03]">
            <div
              className={`flex h-full items-center rounded-lg bg-gradient-to-r px-3 ${row.gradient}`}
              style={{
                width: `${Math.max((row.count / max) * 100, 8)}%`,
                transition: `width 0.9s ease ${i * 0.15}s`,
              }}
            >
              <span className="whitespace-nowrap text-[10px] font-bold text-white">
                {row.count} docs
              </span>
            </div>
          </div>
          <span className="w-7 text-right font-mono text-sm font-extrabold text-slate-100">
            {row.count}
          </span>
        </div>
      ))}
    </div>
  );
}

export function HealingTimeline({
  events,
}: {
  events: PipelineMetrics['healingEvents'];
}) {
  return (
    <div className="relative pl-6">
      <div className="absolute bottom-0 left-2 top-0 w-0.5 rounded bg-gradient-to-b from-orange-400/60 to-indigo-400/20" />
      <div className="space-y-3">
        {events.map((e, i) => (
          <div
            key={i}
            className="animate-float-in relative rounded-xl border border-orange-400/15 bg-orange-500/[0.05] p-3 transition hover:border-orange-400/30 hover:bg-orange-500/[0.09]"
            style={{ animationDelay: `${i * 0.12}s` }}
          >
            <span className="absolute -left-[19px] top-4 h-2.5 w-2.5 rounded-full bg-orange-400 shadow-[0_0_10px_rgba(251,146,60,0.6)]" />
            <div className="text-[11px] font-bold uppercase tracking-wide text-orange-300">
              {e.title}
            </div>
            <div className="mt-1 text-[11px] leading-relaxed text-slate-400">
              {e.detail}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export function PerformanceBars({ timings }: { timings: Record<string, number> }) {
  const entries = Object.entries(timings);
  if (entries.length === 0) return null;
  const max = Math.max(...entries.map(([, v]) => v), 1);
  const colors = ['#818cf8', '#38bdf8', '#a78bfa', '#22d3ee', '#34d399', '#f472b6', '#fb923c', '#fbbf24'];
  return (
    <div className="space-y-1.5 py-1">
      {entries.map(([key, ms], i) => {
        const color = colors[i % colors.length];
        const label = formatStepMeta(key).label;
        return (
          <div key={key} className="flex items-center gap-2.5">
            <span className="w-36 shrink-0 truncate text-right text-[11px] font-medium text-slate-400">
              {label}
            </span>
            <div className="h-[18px] flex-1 overflow-hidden rounded-md bg-white/[0.03]">
              <div
                className="flex h-full items-center rounded-md pl-2"
                style={{
                  width: `${Math.max((ms / max) * 100, 5)}%`,
                  background: `${color}44`,
                  borderLeft: `3px solid ${color}`,
                  transition: 'width 0.7s ease',
                }}
              >
                <span className="whitespace-nowrap font-mono text-[9px] font-semibold text-white/80">
                  {Math.round(ms)}ms
                </span>
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}

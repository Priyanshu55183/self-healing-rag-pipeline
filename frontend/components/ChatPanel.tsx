'use client';

import { useRef, useState } from 'react';
import { AlertCircle, Bot, FileText, Send, Sparkles, User } from 'lucide-react';
import type { PipelineResult } from '@/lib/api';
import { SUGGESTED_QUESTIONS } from '@/lib/api';

interface ChatEntry extends PipelineResult {}

export default function ChatPanel({
  entries,
  onAsk,
  busy,
  phase,
  error,
}: {
  entries: ChatEntry[];
  onAsk: (q: string) => void;
  busy: boolean;
  phase: number;
  error?: string | null;
}) {
  const [input, setInput] = useState('');
  const bottomRef = useRef<HTMLDivElement>(null);

  const submit = (q: string) => {
    if (!q.trim() || busy) return;
    onAsk(q.trim());
    setInput('');
    setTimeout(() => bottomRef.current?.scrollIntoView({ behavior: 'smooth' }), 100);
  };

  return (
    <div className="flex h-full min-h-0 flex-col gap-4">
      <div className="flex items-center gap-3">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-indigo-400/20 bg-indigo-500/10">
          <Sparkles className="h-4 w-4 text-indigo-300" />
        </div>
        <div>
          <h2 className="text-sm font-bold text-slate-100">Ask Your Knowledge Base</h2>
          <p className="text-[11px] text-slate-500">
            Questions are enhanced, graded, reranked, and self-healed automatically
          </p>
        </div>
      </div>

      <div className="scrollbar-slim min-h-0 flex-1 space-y-4 overflow-y-auto pr-1">
        {entries.length === 0 && (
          <div className="flex h-full flex-col items-center justify-center gap-3 rounded-xl border border-white/5 bg-white/[0.02] px-6 py-10 text-center">
            <Bot className="h-8 w-8 text-slate-600" />
            <p className="text-sm font-semibold text-slate-400">
              Start a conversation
            </p>
            <p className="max-w-sm text-xs leading-relaxed text-slate-600">
              Ask anything about your documents. Every answer passes grounding and
              relevancy checks before reaching you.
            </p>
          </div>
        )}

        {entries.map((entry, i) => (
          <div key={entry.id} className="space-y-3">
            <div className="animate-float-in flex justify-end">
              <div className="flex max-w-[85%] items-start gap-2.5">
                <div className="rounded-2xl rounded-tr-md border border-indigo-400/15 bg-indigo-500/10 px-4 py-2.5 text-sm leading-relaxed text-slate-100">
                  {entry.question}
                </div>
                <div className="mt-1 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-indigo-500/20">
                  <User className="h-3.5 w-3.5 text-indigo-300" />
                </div>
              </div>
            </div>

            <div className="animate-float-in flex justify-start" style={{ animationDelay: '0.1s' }}>
              <div className="flex max-w-[90%] items-start gap-2.5">
                <div className="mt-1 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-fuchsia-500/25 to-indigo-500/25">
                  <Bot className="h-3.5 w-3.5 text-fuchsia-300" />
                </div>
                <div className="flex-1 space-y-2.5 rounded-2xl rounded-tl-md border border-indigo-400/10 bg-[#0f0f23]/80 px-4 py-3">
                  <p className="whitespace-pre-wrap text-sm leading-relaxed text-slate-200">{entry.answer}</p>

                  <div className="flex flex-wrap gap-1.5">
                    {entry.status === 'healed' ? (
                      <span className="rounded-full border border-orange-400/20 bg-orange-500/10 px-2.5 py-0.5 text-[10px] font-semibold text-orange-300">
                        Self-Healed
                      </span>
                    ) : (
                      <span className="rounded-full border border-emerald-400/20 bg-emerald-500/10 px-2.5 py-0.5 text-[10px] font-semibold text-emerald-300">
                        Clean Pass
                      </span>
                    )}
                    {entry.metrics.usedWebFallback && (
                      <span className="rounded-full border border-sky-400/20 bg-sky-500/10 px-2.5 py-0.5 text-[10px] font-semibold text-sky-300">
                        Web Fallback
                      </span>
                    )}
                    <span className="rounded-full border border-white/10 bg-white/5 px-2.5 py-0.5 font-mono text-[10px] text-slate-400">
                      {entry.metrics.totalMs}ms
                    </span>
                  </div>

                  <details className="group rounded-lg border border-white/5 bg-white/[0.02]">
                    <summary className="flex cursor-pointer items-center gap-1.5 px-3 py-2 text-[11px] font-semibold text-indigo-300 transition hover:text-indigo-200">
                      <FileText className="h-3 w-3" /> View Source Documents (
                      {entry.sources.length})
                    </summary>
                    <div className="space-y-2 px-3 pb-3">
                      {entry.sources.map((s, j) => (
                        <div
                          key={j}
                          className="rounded-lg border border-white/5 bg-white/[0.02] p-2.5 transition hover:border-indigo-400/20"
                        >
                          <div className="mb-1 flex items-center justify-between gap-2">
                            <span className="truncate text-[11px] font-semibold text-indigo-300">
                              {s.name}
                            </span>
                            <span className="shrink-0 rounded bg-indigo-500/10 px-1.5 py-0.5 font-mono text-[9px] text-indigo-300">
                              {s.score != null ? s.score.toFixed(2) : 'N/A'}
                            </span>
                          </div>
                          <p className="border-l-2 border-indigo-400/20 pl-2 text-[11px] leading-relaxed text-slate-500">
                            {s.snippet}
                          </p>
                        </div>
                      ))}
                    </div>
                  </details>
                </div>
              </div>
            </div>
          </div>
        ))}

        {busy && (
          <div className="animate-float-in flex justify-start">
            <div className="flex items-center gap-2.5">
              <div className="flex h-7 w-7 items-center justify-center rounded-full bg-gradient-to-br from-fuchsia-500/25 to-indigo-500/25">
                <Bot className="h-3.5 w-3.5 text-fuchsia-300" />
              </div>
              <div className="rounded-2xl rounded-tl-md border border-indigo-400/10 bg-[#0f0f23]/80 px-4 py-3">
                <div className="flex items-center gap-2 text-[11px] font-medium text-indigo-300">
                  <span className="h-2 w-2 animate-ping rounded-full bg-indigo-400" />
                  {phase < 33
                    ? 'Retrieving & grading documents…'
                    : phase < 66
                      ? 'Reranking & generating…'
                      : 'Checking grounding & validating…'}
                </div>
              </div>
            </div>
          </div>
        )}
        {error && (
          <div className="animate-float-in flex items-start gap-2.5 rounded-xl border border-rose-400/25 bg-rose-500/10 px-4 py-3 text-xs text-rose-200">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
            <span>{error}</span>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {entries.length === 0 && !busy && (
        <div className="flex flex-wrap gap-2">
          {SUGGESTED_QUESTIONS.map((q) => (
            <button
              key={q}
              onClick={() => submit(q)}
              className="rounded-full border border-indigo-400/15 bg-indigo-500/[0.07] px-3 py-1.5 text-[11px] text-indigo-200 transition hover:border-indigo-400/40 hover:bg-indigo-500/15"
            >
              {q}
            </button>
          ))}
        </div>
      )}

      <form
        onSubmit={(e) => {
          e.preventDefault();
          submit(input);
        }}
        className="flex gap-2"
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask anything about your documents..."
          className="h-11 flex-1 rounded-xl border border-white/10 bg-white/5 px-4 text-sm text-slate-200 outline-none transition placeholder:text-slate-600 focus:border-indigo-400/50 focus:ring-2 focus:ring-indigo-500/20"
        />
        <button
          type="submit"
          disabled={busy || !input.trim()}
          className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-r from-indigo-500 to-violet-500 text-white transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-40"
        >
          <Send className="h-4 w-4" />
        </button>
      </form>
    </div>
  );
}

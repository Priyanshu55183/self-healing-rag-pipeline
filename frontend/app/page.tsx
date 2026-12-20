'use client';

import { usePipeline } from '@/lib/pipeline-context';
import ChatPanel from '@/components/ChatPanel';

export default function ChatPage() {
  const { results, busy, phase, error, ask } = usePipeline();

  return (
    <div className="mx-auto h-[calc(100vh-8rem)] max-w-3xl">
      <div className="mb-4">
        <h1 className="gradient-text text-2xl font-black tracking-tight sm:text-3xl">
          Ask Your Knowledge Base
        </h1>
        <p className="mt-1 text-sm text-slate-400">
          Every answer passes grounding and relevancy checks before reaching you.
        </p>
      </div>
      <div className="glass-card h-[calc(100%-6rem)] min-h-0 p-4 sm:p-5">
        <ChatPanel entries={results} onAsk={ask} busy={busy} phase={phase} error={error} />
      </div>
    </div>
  );
}

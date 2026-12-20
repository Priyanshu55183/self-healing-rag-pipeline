import './globals.css';
import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import Navbar from '@/components/Navbar';
import { PipelineProvider } from '@/lib/pipeline-context';

const inter = Inter({ subsets: ['latin'], variable: '--font-inter' });

export const metadata: Metadata = {
  title: 'Self-Healing RAG Pipeline',
  description:
    'An AI system that detects and corrects its own mistakes automatically — HyDE, CRAG, rerank, LLM-as-judge, and self-healing in one dashboard.',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className={`${inter.variable} antialiased`}>
        <PipelineProvider>
          <Navbar />
          <main className="relative z-10 mx-auto min-h-[calc(100vh-4rem)] max-w-[1600px] p-4 lg:p-6">
            {children}
          </main>
          <footer className="border-t border-white/5 py-4 text-center">
            <p className="text-[11px] text-slate-600">
              Built with LangChain · LangGraph · Groq · ChromaDB · Sentence-Transformers · RAGAS
            </p>
          </footer>
        </PipelineProvider>
      </body>
    </html>
  );
}

'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useState } from 'react';
import {
  Activity,
  Gauge,
  Menu,
  MessageSquare,
  Sparkles,
  Stethoscope,
  X,
} from 'lucide-react';

const NAV_ITEMS = [
  { href: '/', label: 'Chat', icon: MessageSquare },
  { href: '/knowledge', label: 'Knowledge Base', icon: Sparkles },
  { href: '/quality', label: 'Quality', icon: Gauge },
  { href: '/performance', label: 'Performance', icon: Activity },
  { href: '/healing', label: 'Healing', icon: Stethoscope },
];

export default function Navbar() {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);

  return (
    <header className="sticky top-0 z-50 border-b border-white/5 bg-[#0a0a1a]/85 backdrop-blur-xl">
      <div className="mx-auto flex h-16 max-w-[1600px] items-center justify-between px-4 lg:px-6">
        <Link href="/" className="flex items-center gap-3" onClick={() => setOpen(false)}>
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500/25 to-fuchsia-500/25 ring-1 ring-indigo-400/30">
            <Sparkles className="h-4.5 w-4.5 text-indigo-300" />
          </div>
          <div>
            <div className="gradient-text text-lg font-black leading-tight tracking-tight">
              Self-Healing RAG
            </div>
            <div className="text-[10px] uppercase tracking-[0.18em] text-slate-500">
              Pipeline Dashboard
            </div>
          </div>
        </Link>

        <nav className="hidden items-center gap-1 md:flex">
          {NAV_ITEMS.map(({ href, label, icon: Icon }) => {
            const active = pathname === href;
            return (
              <Link
                key={href}
                href={href}
                className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-sm font-medium transition ${
                  active
                    ? 'border border-indigo-400/30 bg-indigo-500/15 text-indigo-200'
                    : 'text-slate-400 hover:bg-white/5 hover:text-slate-200'
                }`}
              >
                <Icon className="h-4 w-4" />
                {label}
              </Link>
            );
          })}
        </nav>

        <button
          className="flex h-10 w-10 items-center justify-center rounded-lg border border-white/10 text-slate-300 md:hidden"
          onClick={() => setOpen((prev) => !prev)}
          aria-label="Toggle menu"
        >
          {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {open && (
        <nav className="border-t border-white/5 px-4 pb-4 pt-2 md:hidden">
          {NAV_ITEMS.map(({ href, label, icon: Icon }) => {
            const active = pathname === href;
            return (
              <Link
                key={href}
                href={href}
                onClick={() => setOpen(false)}
                className={`mb-1 flex items-center gap-2.5 rounded-lg px-3.5 py-2.5 text-sm font-medium transition ${
                  active
                    ? 'border border-indigo-400/30 bg-indigo-500/15 text-indigo-200'
                    : 'text-slate-400 hover:bg-white/5 hover:text-slate-200'
                }`}
              >
                <Icon className="h-4 w-4" />
                {label}
              </Link>
            );
          })}
        </nav>
      )}
    </header>
  );
}

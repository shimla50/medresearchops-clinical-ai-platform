"use client";

import Link from 'next/link';
import { BrainCircuit } from 'lucide-react';

export default function ForgotPasswordPage() {
  return (
    <div className="flex items-center justify-center min-h-screen px-4 bg-[#090d16]">
      <div className="w-full max-w-md flex flex-col gap-6">
        <div className="flex flex-col items-center gap-2 text-center">
          <div className="p-3 bg-cyan-950/50 border border-cyan-800 rounded-full text-cyan-400">
            <BrainCircuit className="w-8 h-8" />
          </div>
          <h1 className="text-2xl font-bold tracking-wider text-slate-100 uppercase">MedResearchOps</h1>
          <p className="text-sm text-slate-400">Password reset will be available in the next step.</p>
        </div>
        <div className="glass-card p-8 rounded-lg text-center text-sm text-slate-400">
          This placeholder is ready for the password reset flow in the next chunk.
          <div className="mt-4">
            <Link href="/login" className="text-cyan-400 hover:text-cyan-300 font-medium">
              Return to sign in
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}

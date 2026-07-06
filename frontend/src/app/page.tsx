import React from 'react';
import Link from 'next/link';
import { ShieldCheck, Activity, BrainCircuit, FileText, ChevronRight } from 'lucide-react';

export default function LandingPage() {
  return (
    <div className="flex flex-col min-h-screen">
      {/* Header */}
      <header className="glass-nav sticky top-0 z-50 px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <BrainCircuit className="w-7 h-7 text-cyan-400" />
          <span className="font-semibold text-lg tracking-wider text-slate-100 uppercase">MedResearchOps</span>
        </div>
        <nav className="flex items-center gap-6">
          <Link href="/register" className="px-4 py-2 text-sm font-medium text-slate-300 hover:text-white transition-colors">
            Sign Up
          </Link>
          <Link href="/login" className="px-4 py-2 text-sm font-medium text-slate-300 hover:text-white transition-colors">
            Sign In
          </Link>
          <Link href="/login" className="px-4 py-2 bg-cyan-600 hover:bg-cyan-500 rounded text-sm font-medium text-white transition-all shadow-lg shadow-cyan-900/30">
            Launch Platform
          </Link>
        </nav>
      </header>

      {/* Hero Section */}
      <main className="flex-grow flex flex-col justify-center max-w-6xl mx-auto px-6 py-16 gap-16">
        <div className="text-center flex flex-col items-center gap-6 max-w-3xl mx-auto">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-cyan-800 bg-cyan-950/30 text-xs font-semibold text-cyan-400">
            <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 animate-ping"></span>
            Research prototype
          </div>
          <h1 className="text-4xl md:text-5xl font-extrabold tracking-tight text-white leading-tight">
            Medical image <span className="text-transparent bg-clip-text bg-gradient-to-r from-cyan-400 to-teal-400">experiment management</span> for research platforms
          </h1>
          <p className="text-lg text-slate-400 leading-relaxed">
            A research platform for organizing medical imaging experiments, configuring preprocessing workflows, and reviewing model evaluation outputs. Research prototype only — not for clinical decision-making.
          </p>
          <div className="flex gap-4 mt-4">
            <Link href="/login" className="inline-flex items-center gap-2 px-6 py-3 bg-cyan-600 hover:bg-cyan-500 text-white font-medium rounded transition-all shadow-xl shadow-cyan-950/50">
              Access Workspace <ChevronRight className="w-4 h-4" />
            </Link>
            <a href="#features" className="px-6 py-3 border border-slate-700 hover:border-slate-500 text-slate-300 font-medium rounded transition-all">
              Learn More
            </a>
          </div>
        </div>

        {/* Feature Cards Grid */}
        <section id="features" className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 pt-10">
          <div className="glass-card p-6 rounded-lg flex flex-col gap-4">
            <div className="p-3 bg-cyan-950/50 border border-cyan-800 rounded-lg w-fit text-cyan-400">
              <ShieldCheck className="w-6 h-6" />
            </div>
            <h3 className="font-semibold text-lg text-slate-200">PHI Anonymization</h3>
            <p className="text-sm text-slate-400 leading-relaxed">
              Automated in-memory scrubbing of Patient Names, IDs, and Birthdates from DICOM metadata before storage.
            </p>
          </div>

          <div className="glass-card p-6 rounded-lg flex flex-col gap-4">
            <div className="p-3 bg-teal-950/50 border border-teal-800 rounded-lg w-fit text-teal-400">
              <Activity className="w-6 h-6" />
            </div>
            <h3 className="font-semibold text-lg text-slate-200">Preprocessing Sandbox</h3>
            <p className="text-sm text-slate-400 leading-relaxed">
              Configure CLAHE, resizing, and normalization filters in real-time, displaying side-by-side medical images.
            </p>
          </div>

          <div className="glass-card p-6 rounded-lg flex flex-col gap-4">
            <div className="p-3 bg-indigo-950/50 border border-indigo-800 rounded-lg w-fit text-indigo-400">
              <BrainCircuit className="w-6 h-6" />
            </div>
            <h3 className="font-semibold text-lg text-slate-200">Inference & Explainability</h3>
            <p className="text-sm text-slate-400 leading-relaxed">
              Evaluate classification outputs alongside a prototype explainability overlay (deterministic, not clinically validated Grad-CAM).
            </p>
          </div>

          <div className="glass-card p-6 rounded-lg flex flex-col gap-4">
            <div className="p-3 bg-emerald-950/50 border border-emerald-800 rounded-lg w-fit text-emerald-400">
              <FileText className="w-6 h-6" />
            </div>
            <h3 className="font-semibold text-lg text-slate-200">Lineage Reporting</h3>
            <p className="text-sm text-slate-400 leading-relaxed">
              Assemble reproducible experiment reports tracking raw images, model versions, and reviewer annotations.
            </p>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-900 px-6 py-8 mt-16 text-center text-xs text-slate-500">
        <p>© 2026 MedResearchOps Clinical Experiment Platform. Built for scientific research use only.</p>
      </footer>
    </div>
  );
}

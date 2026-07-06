"use client";

import React, { useState, useEffect } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import Link from 'next/link';
import { BrainCircuit, Lock, Mail, AlertCircle } from 'lucide-react';
import { loginWithCredentials } from '@/lib/api';

export default function LoginPage() {
  const router = useRouter();
  const params = useSearchParams();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (params.get('verified') === '1') {
      setError('Email verified. Please sign in.');
    }
  }, [params]);

  const submitLogin = async (loginEmail: string, loginPassword: string) => {
    setError('');
    setLoading(true);
    try {
      await loginWithCredentials(loginEmail, loginPassword);
      router.push('/dashboard');
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Login failed';
      if (message === 'Email not verified. Please verify your account.') {
        setError('This email is not verified. Please complete registration.');
      } else {
        setError(message);
      }
      setLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await submitLogin(email, password);
  };

  return (
    <div className="flex items-center justify-center min-h-screen px-4 bg-[#090d16]">
      <div className="w-full max-w-md flex flex-col gap-6">
        {/* Brand */}
        <div className="flex flex-col items-center gap-2 text-center">
          <div className="p-3 bg-cyan-950/50 border border-cyan-800 rounded-full text-cyan-400">
            <BrainCircuit className="w-8 h-8" />
          </div>
          <h1 className="text-2xl font-bold tracking-wider text-slate-100 uppercase">MedResearchOps</h1>
          <p className="text-sm text-slate-400">Clinical AI Experiment Workspace</p>
        </div>

        {/* Card */}
        <div className="glass-card p-8 rounded-lg flex flex-col gap-6">
          <h2 className="text-lg font-semibold text-slate-200 border-b border-slate-800 pb-3">Researcher Authentication</h2>
          
          {error && (
            <div className="flex items-center gap-2 p-3 bg-red-950/30 border border-red-950 text-red-400 rounded text-sm">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="flex flex-col gap-4">
            <div className="flex flex-col gap-1.5">
              <label htmlFor="email" className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Email Address</label>
              <div className="relative">
                <span className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500">
                  <Mail className="w-4 h-4" />
                </span>
                <input
                  id="email"
                  type="email"
                  required
                  placeholder="e.g. researcher@medops.ai"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full bg-[#0d1321] border border-slate-800 focus:border-cyan-500 text-slate-200 text-sm pl-10 pr-3 py-2 rounded focus:outline-none transition-colors"
                />
              </div>
            </div>

            <div className="flex flex-col gap-1.5">
              <label htmlFor="password" className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Security Password</label>
              <div className="relative">
                <span className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500">
                  <Lock className="w-4 h-4" />
                </span>
                <input
                  id="password"
                  type="password"
                  required
                  placeholder="••••••••"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full bg-[#0d1321] border border-slate-800 focus:border-cyan-500 text-slate-200 text-sm pl-10 pr-3 py-2 rounded focus:outline-none transition-colors"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-cyan-600 hover:bg-cyan-500 disabled:bg-cyan-800 text-white font-medium py-2 rounded transition-colors text-sm mt-2 shadow-lg shadow-cyan-900/20"
            >
              {loading ? 'Authenticating...' : 'Sign In'}
            </button>
          </form>

          <div className="flex flex-col gap-2 text-center text-xs text-slate-400">
            <p>
              New researcher?{' '}
              <Link href="/register" className="text-cyan-400 hover:text-cyan-300 font-medium">
                Create an account
              </Link>
            </p>
            <Link href="/forgot-password" className="text-cyan-400 hover:text-cyan-300 font-medium">
              Forgot password?
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}

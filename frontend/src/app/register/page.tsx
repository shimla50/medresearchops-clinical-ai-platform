"use client";

import React, { useMemo, useState } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { BrainCircuit, Lock, Mail, User, AlertCircle, CheckCircle2, ShieldCheck } from 'lucide-react';
import { completeRegistration, startRegistration, verifyRegistrationOtp } from '@/lib/api';

export default function RegisterPage() {
  const router = useRouter();
  const [step, setStep] = useState<'email' | 'otp' | 'details'>('email');
  const [email, setEmail] = useState('');
  const [otp, setOtp] = useState('');
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [registrationToken, setRegistrationToken] = useState('');
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [loading, setLoading] = useState(false);

  const passwordRules = useMemo(() => {
    const rules = [
      { label: 'At least 8 characters', passed: password.length >= 8 },
      { label: 'One uppercase letter', passed: /[A-Z]/.test(password) },
      { label: 'One lowercase letter', passed: /[a-z]/.test(password) },
      { label: 'One number', passed: /\d/.test(password) },
      { label: 'One special character', passed: /[^A-Za-z0-9]/.test(password) },
      { label: 'Passwords match', passed: password.length > 0 && password === confirmPassword },
    ];
    return rules;
  }, [password, confirmPassword]);

  const allPasswordRulesPassed = passwordRules.every((rule) => rule.passed);
  const canComplete = Boolean(fullName.trim()) && allPasswordRulesPassed && step === 'details';

  const handleStartRegistration = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setLoading(true);

    try {
      await startRegistration(email);
      setSuccess('Verification code sent.');
      setStep('otp');
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Unable to start registration.';
      setError(message);
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setLoading(true);

    try {
      const response = await verifyRegistrationOtp({ email, otp });
      setRegistrationToken(response.registration_token);
      setSuccess('Email verified. Please complete your account details.');
      setStep('details');
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Verification failed.';
      setError(message);
    } finally {
      setLoading(false);
    }
  };

  const handleCompleteRegistration = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setLoading(true);

    try {
      await completeRegistration({
        registration_token: registrationToken,
        full_name: fullName,
        password,
        confirm_password: confirmPassword,
      });
      router.push('/login?verified=1');
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Account creation failed.';
      setError(message);
      setLoading(false);
    }
  };

  return (
    <div className="flex items-center justify-center min-h-screen px-4 bg-[#090d16]">
      <div className="w-full max-w-md flex flex-col gap-6">
        <div className="flex flex-col items-center gap-2 text-center">
          <div className="p-3 bg-cyan-950/50 border border-cyan-800 rounded-full text-cyan-400">
            <BrainCircuit className="w-8 h-8" />
          </div>
          <h1 className="text-2xl font-bold tracking-wider text-slate-100 uppercase">MedResearchOps</h1>
          <p className="text-sm text-slate-400">Create your research workspace account</p>
        </div>

        <div className="glass-card p-8 rounded-lg flex flex-col gap-6">
          <h2 className="text-lg font-semibold text-slate-200 border-b border-slate-800 pb-3">Create your account</h2>

          {error && (
            <div className="flex items-center gap-2 p-3 bg-red-950/30 border border-red-950 text-red-400 rounded text-sm">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {success && (
            <div className="flex items-center gap-2 p-3 bg-emerald-950/30 border border-emerald-900 text-emerald-400 rounded text-sm">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>{success}</span>
            </div>
          )}

          {step === 'email' ? (
          <form onSubmit={handleStartRegistration} className="flex flex-col gap-4">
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
                  placeholder="researcher@example.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full bg-[#0d1321] border border-slate-800 focus:border-cyan-500 text-slate-200 text-sm pl-10 pr-3 py-2 rounded focus:outline-none transition-colors"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-cyan-600 hover:bg-cyan-500 disabled:bg-cyan-800 text-white font-medium py-2 rounded transition-colors text-sm mt-2 shadow-lg shadow-cyan-900/20"
            >
              {loading ? 'Sending code...' : 'Send verification code'}
            </button>
          </form>
          ) : step === 'otp' ? (
            <form onSubmit={handleVerifyOtp} className="flex flex-col gap-4">
              <div className="flex flex-col gap-1.5">
                <label htmlFor="otp" className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Verification Code</label>
                <input
                  id="otp"
                  type="text"
                  required
                  inputMode="numeric"
                  placeholder="Enter 6-digit code"
                  value={otp}
                  onChange={(e) => setOtp(e.target.value)}
                  className="w-full bg-[#0d1321] border border-slate-800 focus:border-cyan-500 text-slate-200 text-sm px-3 py-2 rounded focus:outline-none transition-colors"
                />
              </div>

              <button
                type="submit"
                disabled={loading}
                className="w-full bg-cyan-600 hover:bg-cyan-500 disabled:bg-cyan-800 text-white font-medium py-2 rounded transition-colors text-sm"
              >
                {loading ? 'Verifying...' : 'Verify email'}
              </button>
            </form>
          ) : (
            <form onSubmit={handleCompleteRegistration} className="flex flex-col gap-4">
              <div className="flex flex-col gap-1.5">
                <label htmlFor="fullName" className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Full Name</label>
                <div className="relative">
                  <span className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500">
                    <User className="w-4 h-4" />
                  </span>
                  <input
                    id="fullName"
                    type="text"
                    required
                    placeholder="Dr. Jane Smith"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    className="w-full bg-[#0d1321] border border-slate-800 focus:border-cyan-500 text-slate-200 text-sm pl-10 pr-3 py-2 rounded focus:outline-none transition-colors"
                  />
                </div>
              </div>

              <div className="flex flex-col gap-1.5">
                <label htmlFor="password" className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Password</label>
                <div className="relative">
                  <span className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500">
                    <Lock className="w-4 h-4" />
                  </span>
                  <input
                    id="password"
                    type="password"
                    required
                    minLength={8}
                    placeholder="••••••••"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full bg-[#0d1321] border border-slate-800 focus:border-cyan-500 text-slate-200 text-sm pl-10 pr-3 py-2 rounded focus:outline-none transition-colors"
                  />
                </div>
              </div>

              <div className="flex flex-col gap-1.5">
                <label htmlFor="confirmPassword" className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Confirm Password</label>
                <div className="relative">
                  <span className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500">
                    <Lock className="w-4 h-4" />
                  </span>
                  <input
                    id="confirmPassword"
                    type="password"
                    required
                    minLength={8}
                    placeholder="••••••••"
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    className="w-full bg-[#0d1321] border border-slate-800 focus:border-cyan-500 text-slate-200 text-sm pl-10 pr-3 py-2 rounded focus:outline-none transition-colors"
                  />
                </div>
              </div>

              <div className="rounded border border-slate-800 bg-[#0d1321] p-3 text-sm">
                <div className="mb-2 flex items-center gap-2 text-slate-300">
                  <ShieldCheck className="w-4 h-4 text-cyan-400" />
                  <span>Password requirements</span>
                </div>
                <div className="space-y-1.5">
                  {passwordRules.map((rule) => (
                    <div key={rule.label} className={`flex items-center gap-2 ${rule.passed ? 'text-emerald-400' : 'text-slate-400'}`}>
                      {rule.passed ? <CheckCircle2 className="w-4 h-4" /> : <AlertCircle className="w-4 h-4" />}
                      <span>{rule.label}</span>
                    </div>
                  ))}
                </div>
              </div>

              <button
                type="submit"
                disabled={loading || !canComplete}
                className="w-full bg-cyan-600 hover:bg-cyan-500 disabled:bg-cyan-800 text-white font-medium py-2 rounded transition-colors text-sm mt-2 shadow-lg shadow-cyan-900/20"
              >
                {loading ? 'Creating account...' : 'Create account'}
              </button>
            </form>
          )}

          <p className="text-xs text-slate-400 text-center">
            Already have an account?{' '}
            <Link href="/login" className="text-cyan-400 hover:text-cyan-300 font-medium">
              Sign in
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}

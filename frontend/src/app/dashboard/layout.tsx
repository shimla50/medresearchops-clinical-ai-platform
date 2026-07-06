"use client";

import React, { useEffect, useState } from 'react';
import { useRouter, usePathname } from 'next/navigation';
import Link from 'next/link';
import { BrainCircuit, LayoutDashboard, FolderKanban, PlusCircle, LogOut, Menu, X } from 'lucide-react';
import { clearAuthSession, getAuthToken, getCurrentUser, type AuthUser } from '@/lib/api';

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const [user, setUser] = useState<AuthUser | null>(null);
  const [loading, setLoading] = useState(true);
  const [sidebarOpen, setSidebarOpen] = useState(false);

  useEffect(() => {
    async function verifySession() {
      const token = getAuthToken();
      if (!token) {
        router.push('/login');
        return;
      }

      const profile = await getCurrentUser();
      if (!profile) {
        clearAuthSession();
        router.push('/login');
        return;
      }

      setUser(profile);
      setLoading(false);
    }

    verifySession();
  }, [router]);

  const handleLogout = () => {
    clearAuthSession();
    router.push('/login');
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-[#090d16]">
        <div className="flex flex-col items-center gap-3">
          <BrainCircuit className="w-10 h-10 text-cyan-500 animate-pulse" />
          <p className="text-slate-400 text-sm">Verifying researcher session...</p>
        </div>
      </div>
    );
  }

  const sidebarLinks = [
    { href: '/dashboard', label: 'Overview', icon: LayoutDashboard },
    { href: '/dashboard/projects', label: 'Projects', icon: FolderKanban },
    { href: '/dashboard/projects/create', label: 'New Project', icon: PlusCircle },
  ];

  return (
    <div className="flex h-screen bg-[#090d16] text-[#f8fafc] overflow-hidden">
      {/* Sidebar - Desktop */}
      <aside className="hidden md:flex flex-col w-64 bg-[#0d1321] border-r border-slate-900 shrink-0">
        <div className="p-6 flex items-center gap-2 border-b border-slate-900">
          <BrainCircuit className="w-6 h-6 text-cyan-400" />
          <span className="font-bold tracking-wider text-slate-100 text-sm uppercase">MedResearchOps</span>
        </div>
        <nav className="flex-grow p-4 flex flex-col gap-2">
          {sidebarLinks.map((link) => {
            const Icon = link.icon;
            const isActive = pathname === link.href;
            return (
              <Link
                key={link.href}
                href={link.href}
                className={`flex items-center gap-3 px-4 py-2.5 rounded text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-cyan-950/40 border border-cyan-800/80 text-cyan-400'
                    : 'text-slate-400 hover:text-white hover:bg-slate-900/50'
                }`}
              >
                <Icon className="w-4 h-4" />
                <span>{link.label}</span>
              </Link>
            );
          })}
        </nav>
        <div className="p-4 border-t border-slate-900 flex flex-col gap-3">
          <div className="flex items-center gap-3 px-3 py-2 bg-[#12192c] rounded border border-slate-800/50">
            <div className="w-8 h-8 rounded-full bg-cyan-950/60 border border-cyan-800/50 flex items-center justify-center text-cyan-400 font-bold text-xs shrink-0">
              {user?.name.split(' ').map(n => n[0]).join('')}
            </div>
            <div className="overflow-hidden">
              <p className="text-xs font-semibold text-slate-200 truncate">{user?.name}</p>
              <p className="text-[10px] text-slate-400 capitalize">{user?.role}</p>
            </div>
          </div>
          <button
            onClick={handleLogout}
            className="flex items-center justify-center gap-2 w-full px-4 py-2 border border-slate-800 hover:border-red-900/50 hover:bg-red-950/10 text-xs font-medium text-slate-400 hover:text-red-400 rounded transition-all"
          >
            <LogOut className="w-3.5 h-3.5" />
            <span>Sign Out</span>
          </button>
        </div>
      </aside>

      {/* Sidebar - Mobile Toggle overlay */}
      {sidebarOpen && (
        <div className="md:hidden fixed inset-0 z-50 flex">
          <div className="fixed inset-0 bg-black/60" onClick={() => setSidebarOpen(false)}></div>
          <aside className="relative flex flex-col w-64 bg-[#0d1321] h-full z-10 border-r border-slate-900">
            <div className="p-6 flex items-center justify-between border-b border-slate-900">
              <div className="flex items-center gap-2">
                <BrainCircuit className="w-6 h-6 text-cyan-400" />
                <span className="font-bold tracking-wider text-slate-100 text-sm uppercase">MedResearchOps</span>
              </div>
              <button onClick={() => setSidebarOpen(false)} className="text-slate-400 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>
            <nav className="flex-grow p-4 flex flex-col gap-2">
              {sidebarLinks.map((link) => {
                const Icon = link.icon;
                const isActive = pathname === link.href;
                return (
                  <Link
                    key={link.href}
                    href={link.href}
                    onClick={() => setSidebarOpen(false)}
                    className={`flex items-center gap-3 px-4 py-2.5 rounded text-sm font-medium transition-all ${
                      isActive
                        ? 'bg-cyan-950/40 border border-cyan-800/80 text-cyan-400'
                        : 'text-slate-400 hover:text-white hover:bg-slate-900/50'
                    }`}
                  >
                    <Icon className="w-4 h-4" />
                    <span>{link.label}</span>
                  </Link>
                );
              })}
            </nav>
            <div className="p-4 border-t border-slate-900 flex flex-col gap-3">
              <div className="flex items-center gap-3 px-3 py-2 bg-[#12192c] rounded border border-slate-800/50">
                <div className="w-8 h-8 rounded-full bg-cyan-950/60 border border-cyan-800/50 flex items-center justify-center text-cyan-400 font-bold text-xs shrink-0">
                  {user?.name.split(' ').map(n => n[0]).join('')}
                </div>
                <div className="overflow-hidden">
                  <p className="text-xs font-semibold text-slate-200 truncate">{user?.name}</p>
                  <p className="text-[10px] text-slate-400 capitalize">{user?.role}</p>
                </div>
              </div>
              <button
                onClick={handleLogout}
                className="flex items-center justify-center gap-2 w-full px-4 py-2 border border-slate-800 hover:border-red-900/50 hover:bg-red-950/10 text-xs font-medium text-slate-400 hover:text-red-400 rounded transition-all"
              >
                <LogOut className="w-3.5 h-3.5" />
                <span>Sign Out</span>
              </button>
            </div>
          </aside>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex flex-col flex-grow overflow-hidden">
        {/* Top Header */}
        <header className="h-16 border-b border-slate-900 flex items-center justify-between px-6 bg-[#090d16] shrink-0">
          <div className="flex items-center gap-4">
            <button
              onClick={() => setSidebarOpen(true)}
              className="md:hidden p-1.5 text-slate-400 hover:text-white border border-slate-800 rounded bg-[#0d1321]"
            >
              <Menu className="w-5 h-5" />
            </button>
            <h2 className="text-sm font-semibold tracking-wider text-slate-300 uppercase">
              {pathname === '/dashboard' && 'Dashboard Overview'}
              {pathname === '/dashboard/projects' && 'Research Projects'}
              {pathname === '/dashboard/projects/create' && 'Create Project'}
            </h2>
          </div>
          <div className="flex items-center gap-4">
            <div className="hidden sm:flex flex-col items-end">
              <span className="text-xs text-slate-300 font-medium">Remote API Connected</span>
              <span className="text-[9px] text-emerald-400 flex items-center gap-1">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"></span>
                Active — Research Prototype
              </span>
            </div>
          </div>
        </header>

        {/* Dynamic page contents */}
        <main className="flex-grow p-6 overflow-y-auto bg-[#090d16]">
          {children}
        </main>
      </div>
    </div>
  );
}

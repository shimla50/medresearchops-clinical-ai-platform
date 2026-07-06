"use client";

import React, { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { PlusCircle, Search, Calendar, FolderKanban, Stethoscope, AlertCircle, RefreshCw } from 'lucide-react';
import { apiFetch } from '@/lib/api';

interface Project {
  id: string;
  name: string;
  description: string;
  modality: string;
  body_part: string;
  created_at: string;
  owner_id: string;
}

export default function ProjectsPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [searchTerm, setSearchTerm] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchProjects = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await apiFetch<Project[]>('/api/v1/projects');
      setProjects(data);
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Failed to load projects';
      setError(message);
      setProjects([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchProjects();
  }, [fetchProjects]);

  const filteredProjects = projects.filter(p =>
    p.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
    p.description.toLowerCase().includes(searchTerm.toLowerCase()) ||
    p.modality.toLowerCase().includes(searchTerm.toLowerCase()) ||
    p.body_part.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const getModalityLabel = (modality: string) => {
    switch (modality.toLowerCase()) {
      case 'xray': return 'Chest X-Ray';
      case 'mri': return 'Magnetic Resonance (MRI)';
      case 'ct': return 'Computed Tomography (CT)';
      case 'ultrasound': return 'Ultrasound';
      default: return modality.toUpperCase();
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="animate-spin rounded-full h-8 w-8 border-t-2 border-b-2 border-cyan-500"></div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex flex-col gap-6 max-w-7xl mx-auto">
        <div className="glass-card p-12 text-center rounded-lg flex flex-col items-center gap-4">
          <AlertCircle className="w-10 h-10 text-red-400" />
          <h3 className="text-sm font-semibold text-slate-300">Could not load projects</h3>
          <p className="text-xs text-slate-500 max-w-md">{error}</p>
          <button
            onClick={fetchProjects}
            className="inline-flex items-center gap-2 px-4 py-2 bg-cyan-600 hover:bg-cyan-500 rounded text-sm font-medium text-white transition-all"
          >
            <RefreshCw className="w-4 h-4" />
            Retry
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-6 max-w-7xl mx-auto">
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-100">Research Projects</h1>
          <p className="text-sm text-slate-400 mt-1">Manage image dataset cohorts, model predictions, and review clinical explainability overlays.</p>
        </div>
        <Link href="/dashboard/projects/create" className="inline-flex items-center gap-2 px-4 py-2 bg-cyan-600 hover:bg-cyan-500 rounded text-sm font-medium text-white transition-all shadow-md shadow-cyan-950/20">
          <PlusCircle className="w-4 h-4" />
          <span>Create Project</span>
        </Link>
      </div>

      <div className="relative">
        <span className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500">
          <Search className="w-4 h-4" />
        </span>
        <input
          type="text"
          placeholder="Filter projects by name, modality, anatomy..."
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          className="w-full bg-[#111827]/60 border border-slate-800 focus:border-cyan-500 text-slate-200 text-sm pl-10 pr-4 py-2.5 rounded focus:outline-none transition-colors"
        />
      </div>

      {projects.length === 0 ? (
        <div className="glass-card p-12 text-center rounded-lg flex flex-col items-center gap-4">
          <FolderKanban className="w-10 h-10 text-slate-600" />
          <h3 className="text-sm font-semibold text-slate-300">No projects yet. Create your first research project.</h3>
          <Link href="/dashboard/projects/create" className="inline-flex items-center gap-2 px-4 py-2 bg-cyan-600 hover:bg-cyan-500 rounded text-sm font-medium text-white transition-all">
            <PlusCircle className="w-4 h-4" />
            Create Project
          </Link>
        </div>
      ) : filteredProjects.length === 0 ? (
        <div className="glass-card p-12 text-center rounded-lg flex flex-col items-center gap-3">
          <FolderKanban className="w-10 h-10 text-slate-600" />
          <h3 className="text-sm font-semibold text-slate-300">No projects match your search</h3>
          <p className="text-xs text-slate-500">Try adjusting your filter or create a new experiment project.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {filteredProjects.map((project) => (
            <Link
              key={project.id}
              href={`/dashboard/projects/${project.id}`}
              className="glass-card p-6 rounded-lg flex flex-col justify-between gap-6 hover:border-slate-700/80 transition-all group"
            >
              <div className="flex flex-col gap-3">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] uppercase font-bold tracking-wider px-2 py-0.5 rounded bg-cyan-950/40 border border-cyan-800/40 text-cyan-400">
                    {getModalityLabel(project.modality)}
                  </span>
                  <div className="flex items-center gap-1.5 text-xs text-slate-400">
                    <Calendar className="w-3.5 h-3.5" />
                    <span>{new Date(project.created_at).toLocaleDateString()}</span>
                  </div>
                </div>
                <h3 className="text-lg font-semibold text-slate-200 group-hover:text-cyan-400 transition-colors">
                  {project.name}
                </h3>
                <p className="text-sm text-slate-400 leading-relaxed line-clamp-2">
                  {project.description}
                </p>
              </div>

              <div className="flex items-center justify-between border-t border-slate-900 pt-4 text-xs text-slate-400">
                <span className="flex items-center gap-1.5">
                  <Stethoscope className="w-3.5 h-3.5 text-slate-500" />
                  <span>Anatomy: <strong className="text-slate-300">{project.body_part}</strong></span>
                </span>
                <span className="text-cyan-500 group-hover:text-cyan-400 font-medium flex items-center gap-1">
                  Open Workspace →
                </span>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}

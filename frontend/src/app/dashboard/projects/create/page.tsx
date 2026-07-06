"use client";

import React, { useState } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { ChevronLeft, FolderPlus, AlertCircle } from 'lucide-react';
import { apiFetch } from '@/lib/api';

interface ProjectOut {
  id: string;
  name: string;
}

export default function CreateProjectPage() {
  const router = useRouter();
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [modality, setModality] = useState('xray');
  const [bodyPart, setBodyPart] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    if (!bodyPart.trim()) {
      setError('Please specify the targeted anatomical body part.');
      setLoading(false);
      return;
    }

    try {
      const created = await apiFetch<ProjectOut>('/api/v1/projects', {
        method: 'POST',
        body: JSON.stringify({
          name,
          description,
          modality,
          body_part: bodyPart,
        }),
      });

      if (created?.id) {
        router.push(`/dashboard/projects/${created.id}`);
      } else {
        router.push('/dashboard/projects');
      }
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Could not create project';
      setError(message);
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col gap-6 max-w-2xl mx-auto">
      <div>
        <Link href="/dashboard/projects" className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-400 hover:text-slate-200 transition-colors uppercase tracking-wider">
          <ChevronLeft className="w-3.5 h-3.5" />
          <span>Back to Projects</span>
        </Link>
      </div>

      <div>
        <h1 className="text-xl font-bold text-slate-100 flex items-center gap-2">
          <FolderPlus className="w-5 h-5 text-cyan-400" />
          <span>Create Research Project</span>
        </h1>
        <p className="text-sm text-slate-400 mt-1">Configure an isolated sandbox project container to evaluate medical datasets and register weights.</p>
      </div>

      <div className="glass-card p-8 rounded-lg">
        {error && (
          <div className="flex items-center gap-2 p-3 bg-red-950/30 border border-red-950 text-red-400 rounded text-sm mb-6">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="flex flex-col gap-5">
          <div className="flex flex-col gap-1.5">
            <label htmlFor="name" className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Project Name</label>
            <input
              id="name"
              type="text"
              required
              placeholder="e.g. Pneumonia ResNet Evaluation"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full bg-[#0d1321] border border-slate-800 focus:border-cyan-500 text-slate-200 text-sm px-3.5 py-2 rounded focus:outline-none transition-colors"
            />
          </div>

          <div className="flex flex-col gap-1.5">
            <label htmlFor="description" className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Project Description</label>
            <textarea
              id="description"
              rows={3}
              placeholder="Explain the objectives, cohort criteria, and models targeted for comparison..."
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="w-full bg-[#0d1321] border border-slate-800 focus:border-cyan-500 text-slate-200 text-sm px-3.5 py-2 rounded focus:outline-none transition-colors resize-none"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="flex flex-col gap-1.5">
              <label htmlFor="modality" className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Imaging Modality</label>
              <select
                id="modality"
                value={modality}
                onChange={(e) => setModality(e.target.value)}
                className="w-full bg-[#0d1321] border border-slate-800 focus:border-cyan-500 text-slate-200 text-sm px-3 py-2 rounded focus:outline-none transition-colors"
              >
                <option value="xray">Chest X-Ray</option>
                <option value="mri">MRI Scan</option>
                <option value="ct">CT Scan</option>
                <option value="ultrasound">Ultrasound</option>
                <option value="other">Other Modality</option>
              </select>
            </div>

            <div className="flex flex-col gap-1.5">
              <label htmlFor="bodyPart" className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Anatomical Region</label>
              <input
                id="bodyPart"
                type="text"
                required
                placeholder="e.g. Chest, Brain, Abdomen"
                value={bodyPart}
                onChange={(e) => setBodyPart(e.target.value)}
                className="w-full bg-[#0d1321] border border-slate-800 focus:border-cyan-500 text-slate-200 text-sm px-3.5 py-2 rounded focus:outline-none transition-colors"
              />
            </div>
          </div>

          <div className="flex justify-end gap-3 mt-4 border-t border-slate-900 pt-5">
            <Link href="/dashboard/projects" className="px-4 py-2 border border-slate-850 hover:border-slate-700 text-slate-400 hover:text-slate-200 text-sm font-medium rounded transition-all">
              Cancel
            </Link>
            <button
              type="submit"
              disabled={loading}
              className="px-5 py-2 bg-cyan-600 hover:bg-cyan-500 disabled:bg-cyan-800 text-white font-medium rounded text-sm transition-colors shadow-md shadow-cyan-950/20"
            >
              {loading ? 'Creating Project...' : 'Create Project'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

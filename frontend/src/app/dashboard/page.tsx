"use client";

import React, { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { FolderKanban, Database, FileImage, Activity, Cpu, Sparkles, AlertCircle, Info, BarChart2, RefreshCw, PlusCircle } from 'lucide-react';
import { apiFetch } from '@/lib/api';

interface InferenceRun {
  id: string;
  project_id: string;
  model_name: string;
  image_filename: string;
  status: string;
  predictions: { class: string; probability: number }[];
  latency_ms?: number;
  created_at: string;
}

interface DashboardStats {
  total_projects: number;
  total_datasets: number;
  total_uploaded_images: number;
  total_experiments: number;
  total_inference_results: number;
  recent_inference_results: InferenceRun[];
}

const EMPTY_STATS: DashboardStats = {
  total_projects: 0,
  total_datasets: 0,
  total_uploaded_images: 0,
  total_experiments: 0,
  total_inference_results: 0,
  recent_inference_results: [],
};

export default function ResearcherDashboard() {
  const [stats, setStats] = useState<DashboardStats>(EMPTY_STATS);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const fetchDashboardData = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await apiFetch<DashboardStats>('/api/v1/dashboard/stats');
      setStats(data);
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Failed to connect to backend API';
      setError(message);
      setStats(EMPTY_STATS);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchDashboardData();
  }, [fetchDashboardData]);

  const getTopPrediction = (run: InferenceRun) => {
    if (!run.predictions || run.predictions.length === 0) {
      return { label: 'N/A', confidence: 0 };
    }
    const top = run.predictions.reduce((prev, current) =>
      prev.probability > current.probability ? prev : current
    );
    return { label: top.class, confidence: top.probability };
  };

  const chartInferences = stats.recent_inference_results;

  const getChartData = () => {
    let normalCount = 0;
    let pneumoniaCount = 0;
    const confRanges = { '60-70%': 0, '70-80%': 0, '80-90%': 0, '90-100%': 0 };
    const modelStats: { [key: string]: { sum: number; count: number } } = {};

    chartInferences.forEach((inf) => {
      if (!inf.predictions || inf.predictions.length === 0) return;

      const topPred = inf.predictions.reduce((prev, current) =>
        prev.probability > current.probability ? prev : current
      );

      if (topPred.class === 'Pneumonia') {
        pneumoniaCount++;
      } else {
        normalCount++;
      }

      const confPercent = topPred.probability * 100;
      if (confPercent >= 90) confRanges['90-100%']++;
      else if (confPercent >= 80) confRanges['80-90%']++;
      else if (confPercent >= 70) confRanges['70-80%']++;
      else confRanges['60-70%']++;

      const name = inf.model_name;
      if (!modelStats[name]) {
        modelStats[name] = { sum: 0, count: 0 };
      }
      modelStats[name].sum += topPred.probability;
      modelStats[name].count++;
    });

    const modelComparison = Object.keys(modelStats).map((name) => ({
      name,
      avg: Math.round((modelStats[name].sum / modelStats[name].count) * 100),
    }));

    return {
      labels: { Normal: normalCount, Pneumonia: pneumoniaCount },
      confRanges,
      modelComparison,
    };
  };

  const chartData = getChartData();
  const totalChartInferences = chartInferences.length;
  const isEmptyActivity =
    !error &&
    stats.total_projects === 0 &&
    stats.total_datasets === 0 &&
    stats.total_uploaded_images === 0 &&
    stats.total_experiments === 0 &&
    stats.total_inference_results === 0;

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="animate-spin rounded-full h-8 w-8 border-t-2 border-b-2 border-cyan-500"></div>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-8 max-w-7xl mx-auto pb-12">
      <div className="glass-card p-6 rounded-lg flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-100">Welcome to MedResearchOps Workspace</h1>
          <p className="text-sm text-slate-400 mt-1">Configure and manage clinical image runs, de-identification filters, and model attribution mappings.</p>
        </div>
        <div className="flex items-center gap-1.5 px-3 py-1 bg-cyan-950/40 border border-cyan-900/60 rounded text-xs font-semibold text-cyan-400 shrink-0">
          <Sparkles className="w-3.5 h-3.5" />
          <span>Research Mode Active</span>
        </div>
      </div>

      <div className="p-4 bg-amber-950/30 border border-amber-900/50 rounded-lg flex items-start gap-3 text-amber-300 text-xs">
        <Info className="w-4 h-4 mt-0.5 shrink-0 text-amber-400" />
        <div>
          <p className="font-semibold">Research Prototype Mode</p>
          <p className="text-amber-400/80 mt-0.5">Current predictions are generated by a mock inference engine for workflow validation.</p>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-red-950/30 border border-red-900/50 rounded-lg flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 text-red-300 text-xs">
          <div className="flex items-start gap-2">
            <AlertCircle className="w-4 h-4 mt-0.5 shrink-0 text-red-400" />
            <div>
              <p className="font-semibold text-red-200">Dashboard data unavailable</p>
              <p className="text-red-400/80 mt-0.5">{error}</p>
            </div>
          </div>
          <button
            onClick={fetchDashboardData}
            className="inline-flex items-center gap-2 px-3 py-1.5 bg-red-950/40 border border-red-900/60 rounded text-red-200 hover:bg-red-950/60 transition-colors shrink-0"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Retry
          </button>
        </div>
      )}

      {isEmptyActivity && (
        <div className="glass-card p-10 text-center rounded-lg flex flex-col items-center gap-4">
          <FolderKanban className="w-10 h-10 text-slate-600" />
          <p className="text-sm text-slate-300">No research activity yet. Create a project to begin.</p>
          <Link
            href="/dashboard/projects/create"
            className="inline-flex items-center gap-2 px-4 py-2 bg-cyan-600 hover:bg-cyan-500 rounded text-sm font-medium text-white transition-all"
          >
            <PlusCircle className="w-4 h-4" />
            Create Project
          </Link>
        </div>
      )}

      <section className="grid grid-cols-2 lg:grid-cols-5 gap-4">
        <div className="glass-card p-5 rounded-lg flex items-center justify-between">
          <div className="flex flex-col gap-1">
            <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Total Projects</span>
            <span className="text-2xl font-bold text-slate-100">{stats.total_projects}</span>
          </div>
          <div className="p-3 bg-cyan-950/40 border border-cyan-900/50 rounded-lg text-cyan-400 shrink-0">
            <FolderKanban className="w-5 h-5" />
          </div>
        </div>

        <div className="glass-card p-5 rounded-lg flex items-center justify-between">
          <div className="flex flex-col gap-1">
            <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Datasets</span>
            <span className="text-2xl font-bold text-slate-100">{stats.total_datasets}</span>
          </div>
          <div className="p-3 bg-teal-950/40 border border-teal-900/50 rounded-lg text-teal-400 shrink-0">
            <Database className="w-5 h-5" />
          </div>
        </div>

        <div className="glass-card p-5 rounded-lg flex items-center justify-between">
          <div className="flex flex-col gap-1">
            <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Uploaded Images</span>
            <span className="text-2xl font-bold text-slate-100">{stats.total_uploaded_images}</span>
          </div>
          <div className="p-3 bg-violet-950/40 border border-violet-900/50 rounded-lg text-violet-400 shrink-0">
            <FileImage className="w-5 h-5" />
          </div>
        </div>

        <div className="glass-card p-5 rounded-lg flex items-center justify-between">
          <div className="flex flex-col gap-1">
            <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Experiments</span>
            <span className="text-2xl font-bold text-slate-100">{stats.total_experiments}</span>
          </div>
          <div className="p-3 bg-indigo-950/40 border border-indigo-900/50 rounded-lg text-indigo-400 shrink-0">
            <Activity className="w-5 h-5" />
          </div>
        </div>

        <div className="glass-card p-5 rounded-lg flex items-center justify-between col-span-2 lg:col-span-1">
          <div className="flex flex-col gap-1">
            <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Inference Runs</span>
            <span className="text-2xl font-bold text-slate-100">{stats.total_inference_results}</span>
          </div>
          <div className="p-3 bg-emerald-950/40 border border-emerald-900/50 rounded-lg text-emerald-400 shrink-0">
            <Cpu className="w-5 h-5" />
          </div>
        </div>
      </section>

      <div className="glass-card p-6 rounded-lg flex flex-col gap-6">
        <h2 className="font-semibold text-slate-200 flex items-center gap-2 border-b border-slate-900 pb-3">
          <BarChart2 className="w-4.5 h-4.5 text-cyan-400" />
          <span>Inference Result Analytics</span>
        </h2>

        {totalChartInferences === 0 ? (
          <div className="py-12 flex flex-col items-center justify-center gap-2 text-slate-500">
            <Cpu className="w-8 h-8 text-slate-700 animate-pulse" />
            <p className="text-xs">No inference statistics available. Run model experiments to generate distribution charts.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mt-2">
            <div className="bg-[#0b101d] border border-slate-900 rounded-lg p-5 flex flex-col gap-4">
              <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Prediction Category Split</h3>
              <div className="flex items-center justify-center h-44">
                <svg viewBox="0 0 200 200" className="w-36 h-36">
                  {(() => {
                    const total = chartData.labels.Normal + chartData.labels.Pneumonia;
                    const normalPct = total > 0 ? chartData.labels.Normal / total : 0.5;
                    const normalDeg = normalPct * 360;
                    const r = 70;
                    const cx = 100;
                    const cy = 100;

                    const getCoords = (deg: number) => {
                      const rad = (deg - 90) * Math.PI / 180;
                      return {
                        x: cx + r * Math.cos(rad),
                        y: cy + r * Math.sin(rad),
                      };
                    };

                    const start = getCoords(0);
                    const end = getCoords(normalDeg);
                    const largeArcFlag = normalPct > 0.5 ? 1 : 0;
                    const normalPath = `M ${cx} ${cy} L ${start.x} ${start.y} A ${r} ${r} 0 ${largeArcFlag} 1 ${end.x} ${end.y} Z`;
                    const pneuPath = `M ${cx} ${cy} L ${end.x} ${end.y} A ${r} ${r} 0 ${1 - largeArcFlag} 1 ${start.x} ${start.y} Z`;

                    return (
                      <>
                        <path d={normalPath} fill="#0e7490" stroke="#0b101d" strokeWidth="2" />
                        <path d={pneuPath} fill="#6366f1" stroke="#0b101d" strokeWidth="2" />
                        <circle cx={cx} cy={cy} r="35" fill="#0b101d" />
                        <text x={cx} y={cy + 4} textAnchor="middle" fill="#f1f5f9" className="text-[10px] font-bold font-mono">
                          {total} Runs
                        </text>
                      </>
                    );
                  })()}
                </svg>
              </div>
              <div className="flex justify-center gap-6 text-[10px] text-slate-400 font-semibold uppercase tracking-wider">
                <span className="flex items-center gap-1.5">
                  <span className="w-2.5 h-2.5 rounded bg-cyan-700"></span>
                  Normal: {chartData.labels.Normal}
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="w-2.5 h-2.5 rounded bg-indigo-500"></span>
                  Pneumonia: {chartData.labels.Pneumonia}
                </span>
              </div>
            </div>

            <div className="bg-[#0b101d] border border-slate-900 rounded-lg p-5 flex flex-col gap-4">
              <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Confidence Score Distribution</h3>
              <div className="h-44 flex items-end justify-between px-2 pt-4">
                {Object.keys(chartData.confRanges).map((range) => {
                  const val = chartData.confRanges[range as keyof typeof chartData.confRanges];
                  const maxVal = Math.max(...Object.values(chartData.confRanges), 1);
                  const pctHeight = (val / maxVal) * 100;
                  return (
                    <div key={range} className="flex flex-col items-center gap-2 flex-grow">
                      <span className="text-[9px] text-cyan-400 font-mono font-bold">{val}</span>
                      <div className="w-8 bg-slate-950/80 rounded-t-sm border border-slate-800 flex items-end h-28">
                        <div
                          className="w-full bg-gradient-to-t from-cyan-600 to-cyan-400 transition-all rounded-t-sm"
                          style={{ height: `${pctHeight}%` }}
                        ></div>
                      </div>
                      <span className="text-[9px] text-slate-500 font-mono whitespace-nowrap">{range}</span>
                    </div>
                  );
                })}
              </div>
            </div>

            <div className="bg-[#0b101d] border border-slate-900 rounded-lg p-5 flex flex-col gap-4">
              <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Average Confidence Comparison</h3>
              <div className="flex flex-col gap-3.5 py-2">
                {chartData.modelComparison.length === 0 ? (
                  <p className="text-xs text-slate-500 text-center py-8">No model comparisons available.</p>
                ) : (
                  chartData.modelComparison.map((model) => (
                    <div key={model.name} className="flex flex-col gap-1.5">
                      <div className="flex justify-between items-center text-[10px] text-slate-300 font-mono">
                        <span className="font-semibold text-slate-400 truncate max-w-[140px]">{model.name}</span>
                        <span className="font-bold text-cyan-400">{model.avg}% Avg</span>
                      </div>
                      <div className="w-full bg-slate-950 rounded-full h-2 border border-slate-900">
                        <div
                          className="bg-indigo-500 h-1.5 rounded-full"
                          style={{ width: `${model.avg}%` }}
                        ></div>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        )}
      </div>

      <div className="glass-card rounded-lg flex flex-col">
        <div className="px-6 py-4 border-b border-slate-900 flex items-center justify-between">
          <h3 className="font-semibold text-slate-200 flex items-center gap-2">
            <Cpu className="w-4 h-4 text-indigo-400" />
            <span>Recent Inference Runs</span>
          </h3>
          <span className="text-[10px] text-slate-500 font-mono">Attribution ready</span>
        </div>
        <div className="p-6 flex flex-col gap-4 overflow-y-auto max-h-[350px]">
          {stats.recent_inference_results.length === 0 ? (
            <p className="text-xs text-slate-500 text-center py-6">No inference runs evaluated yet.</p>
          ) : (
            stats.recent_inference_results.map((run) => {
              const top = getTopPrediction(run);
              const confPercent = Math.round(top.confidence * 100);
              return (
                <div key={run.id} className="flex items-center justify-between p-3.5 bg-[#0d1321]/50 border border-slate-800/80 rounded">
                  <div className="flex flex-col gap-1">
                    <p className="text-sm font-medium text-slate-300">
                      {run.model_name} <span className="text-xs text-slate-500 font-mono">({run.image_filename})</span>
                    </p>
                    <div className="flex items-center gap-4 text-xs text-slate-400 mt-1">
                      <span>Latency: <strong className="text-slate-200">{run.latency_ms ?? 0}ms</strong></span>
                      <span>•</span>
                      <span>
                        Prediction: <strong className="text-cyan-400">{top.label} ({confPercent}%)</strong>
                      </span>
                    </div>
                  </div>
                  <span className="text-[10px] uppercase font-bold tracking-wider px-2 py-0.5 rounded bg-emerald-950/40 border border-emerald-900/50 text-emerald-400">
                    {run.status}
                  </span>
                </div>
              );
            })
          )}
        </div>
      </div>
    </div>
  );
}

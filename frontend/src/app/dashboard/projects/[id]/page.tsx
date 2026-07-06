"use client";

import React, { useEffect, useState, useRef } from 'react';
import Link from 'next/link';
import { useParams } from 'next/navigation';
import { ChevronLeft, Upload, FileImage, ShieldCheck, Cpu, Database, AlertCircle, FileSpreadsheet, EyeOff, Sparkles, CheckCircle, BrainCircuit, BarChart, Info, RefreshCw } from 'lucide-react';
import { apiFetch, API_BASE_URL, getAuthToken, clearAuthSession } from '@/lib/api';

interface Project {
  id: string;
  name: string;
  description: string;
  modality: string;
  body_part: string;
  created_at: string;
}

interface UploadedImage {
  id: string;
  original_filename: string;
  stored_filename: string;
  file_extension: string;
  mime_type: string;
  file_size_bytes: number;
  public_url: string;
  is_dicom: boolean;
  thumbnail_path: string | null;
  preview_available: boolean;
  anonymization_status: string;
  processing_status: string;
  uploaded_at: string;
}

interface AIModel {
  id: string;
  display_name: string;
  version: string;
  modality: string;
  labels: string[];
  status: string;
}

export default function ProjectDetailPage() {
  const { id } = useParams() as { id: string };
  
  // Database states
  const [project, setProject] = useState<Project | null>(null);
  const [images, setImages] = useState<UploadedImage[]>([]);
  const [models, setModels] = useState<AIModel[]>([]);
  const [projectInferences, setProjectInferences] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [fetchError, setFetchError] = useState('');

  // Selector states
  const [selectedModelId, setSelectedModelId] = useState('');
  const [selectedImageIds, setSelectedImageIds] = useState<string[]>([]);
  
  // Upload states
  const [dragActive, setDragActive] = useState(false);
  const [uploadSuccess, setUploadSuccess] = useState('');
  const [uploadingFiles, setUploadingFiles] = useState<{ name: string; size: number; progress: number; status: 'uploading' | 'success' | 'error'; error?: string }[]>([]);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Inference states
  const [inferenceRunning, setInferenceRunning] = useState(false);
  const [inferenceSuccess, setInferenceSuccess] = useState('');
  const [inferenceError, setInferenceError] = useState('');
  const [batchSummary, setBatchSummary] = useState<any | null>(null);
  const [claheEnabled, setClaheEnabled] = useState(false);
  const [lastExperimentId, setLastExperimentId] = useState<string>('');
  const [exportError, setExportError] = useState('');

  const normalizeUploadedImage = (image: any): UploadedImage => ({
    ...image,
    id: image.id ?? image.image_id ?? image.uploaded_image_id ?? '',
  });

  const normalizeModality = (value?: string) => {
    const normalizedValue = (value || '').trim().toLowerCase();
    if (!normalizedValue) return '';
    if (['mri'].includes(normalizedValue)) return 'mri';
    if (['xray', 'x-ray', 'chest x-ray', 'chest-x-ray', 'cxr'].includes(normalizedValue)) return 'xray';
    if (['generic'].includes(normalizedValue)) return 'generic';
    return normalizedValue.replace(/\s+/g, '-');
  };

  const isModelCompatible = (model: AIModel, projectModality?: string) => {
    const normalizedModelModality = normalizeModality(model?.modality);
    const normalizedProjectModality = normalizeModality(projectModality);
    return normalizedModelModality === normalizedProjectModality || normalizedModelModality === 'generic';
  };

  const normalizeInferenceResult = (result: any) => ({
    ...result,
    image_id: result.image_id ?? result.image?.id ?? result.uploaded_image_id ?? '',
    image_filename: result.image_filename ?? result.filename ?? result.image?.original_filename ?? 'image',
    prediction_label: result.prediction_label ?? result.predicted_label ?? '—',
    confidence_score: typeof result.confidence_score === 'number' ? result.confidence_score : 0,
    model_id: result.model_id ?? result.model?.id ?? null,
    model_name: result.model_name ?? result.model?.display_name ?? 'Model',
    engine_type: result.engine_type ?? 'unknown',
    latency_ms: result.latency_ms ?? result.latency ?? null,
    created_at: result.created_at ?? '',
  });

  const downloadReport = async (type: 'csv' | 'pdf') => {
    if (!lastExperimentId) {
      setExportError('Export is available after running a batch analysis in this session.');
      return;
    }
    setExportError('');
    try {
      const token = getAuthToken();
      const res = await fetch(`${API_BASE_URL}/api/v1/experiments/${lastExperimentId}/export/${type}`, {
        headers: { Authorization: `Bearer ${token}` },
      });

      if (res.status === 401) {
        clearAuthSession();
        window.location.href = '/login';
        return;
      }

      if (!res.ok) {
        let detail = `Export failed (${res.status})`;
        try {
          const errData = await res.json();
          detail = errData.detail || detail;
        } catch {
          /* non-JSON error body — keep generic message */
        }
        throw new Error(detail);
      }

      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `experiment_${lastExperimentId}_report.${type}`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
    } catch (err: any) {
      setExportError(err.message || 'Report export failed.');
    }
  };


  // Explainability states
  const [explainModalOpen, setExplainModalOpen] = useState(false);
  const [explainLoading, setExplainLoading] = useState(false);
  const [explainData, setExplainData] = useState<any | null>(null);
  const [explainError, setExplainError] = useState('');

  const handleViewExplainability = async (inferenceId: string) => {
    setExplainModalOpen(true);
    setExplainLoading(true);
    setExplainError('');
    setExplainData(null);

    try {
      const data = await apiFetch<any>(`/api/v1/inference/${inferenceId}/explain`);
      setExplainData(data);
    } catch (err: any) {
      setExplainError(err.message || 'Failed to load explainability data');
    } finally {
      setExplainLoading(false);
    }
  };



  const fetchProjectDetails = async () => {
    setLoading(true);
    setFetchError('');
    try {
      const projData = await apiFetch<Project>(`/api/v1/projects/${id}`);
      setProject(projData);

      const [imgData, modelsData, infData] = await Promise.all([
        apiFetch<UploadedImage[]>(`/api/v1/projects/${id}/images`).catch(() => [] as UploadedImage[]),
        apiFetch<AIModel[]>('/api/v1/models').catch(() => [] as AIModel[]),
        apiFetch<any[]>(`/api/v1/inference/runs?project_id=${id}`).catch(() => [] as any[]),
      ]);

      const normalizedImages = imgData.map(normalizeUploadedImage);
      setImages(normalizedImages);
      setModels(modelsData);
      const normalizedInferences = (infData || []).map(normalizeInferenceResult);
      setProjectInferences(normalizedInferences);
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Failed to load project details';
      setFetchError(message);
      setProject(null);
      setImages([]);
      setModels([]);
      setProjectInferences([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchProjectDetails();
  }, [id]);

  useEffect(() => {
    if (!project?.modality) {
      setSelectedModelId('');
      return;
    }

    const compatibleModels = models.filter((model) => isModelCompatible(model, project.modality));
    if (compatibleModels.length === 0) {
      setSelectedModelId('');
      return;
    }

    const isCurrentSelectionCompatible = compatibleModels.some((model) => model.id === selectedModelId);
    if (!isCurrentSelectionCompatible) {
      setSelectedModelId(compatibleModels[0].id);
    }
  }, [project?.modality, models, selectedModelId]);

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const validateFile = (file: File): string | null => {
    const allowedExtensions = ['.png', '.jpg', '.jpeg', '.dcm'];
    const maxSizeBytes = 10 * 1024 * 1024; // 10MB
    const fileExt = file.name.substring(file.name.lastIndexOf('.')).toLowerCase();

    if (!allowedExtensions.includes(fileExt)) {
      return `Unsupported format. Only PNG, JPG, JPEG, and DCM are supported.`;
    }
    if (file.size > maxSizeBytes) {
      return `File exceeds 10MB limit.`;
    }
    return null;
  };

  const uploadFileToServer = async (file: File) => {
    const errorMsg = validateFile(file);
    if (errorMsg) {
      setUploadingFiles(prev => [...prev, { name: file.name, size: file.size, progress: 0, status: 'error', error: errorMsg }]);
      return;
    }

    setUploadingFiles(prev => [...prev, { name: file.name, size: file.size, progress: 20, status: 'uploading' }]);

    try {
      const token = getAuthToken();
      const formData = new FormData();
      formData.append('file', file);

      const res = await fetch(`${API_BASE_URL}/api/v1/projects/${id}/upload`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
        body: formData,
      });

      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || 'Upload failed');
      }

      const newImage = await res.json();
      setImages(prev => [normalizeUploadedImage(newImage), ...prev]);
      
      setUploadingFiles(prev => 
        prev.map(f => f.name === file.name ? { ...f, progress: 100, status: 'success' } : f)
      );
      setUploadSuccess('All files processed successfully.');
      setTimeout(() => setUploadSuccess(''), 4000);
    } catch (err: any) {
      setUploadingFiles(prev => 
        prev.map(f => f.name === file.name ? { ...f, status: 'error', error: err.message } : f)
      );
    }
  };

  const handleDrop = async (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const files = Array.from(e.dataTransfer.files);
      for (const file of files) {
        await uploadFileToServer(file);
      }
    }
  };

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const files = Array.from(e.target.files);
      for (const file of files) {
        await uploadFileToServer(file);
      }
    }
  };

  const triggerFileInput = () => {
    fileInputRef.current?.click();
  };

  const handleImageSelect = (imageId: string) => {
    setSelectedImageIds(prev => 
      prev.includes(imageId) ? prev.filter(x => x !== imageId) : [...prev, imageId]
    );
  };

  const handleSelectAll = () => {
    if (selectedImageIds.length === images.length) {
      setSelectedImageIds([]);
    } else {
      setSelectedImageIds(images.map(x => x.id));
    }
  };

  const compatibleModels = models.filter((model) => isModelCompatible(model, project?.modality));
  const selectedModel = compatibleModels.find((model) => model.id === selectedModelId);
  const hasCompatibleSelectedModel = Boolean(selectedModel);
  const isInferenceReady =
    !inferenceRunning &&
    selectedImageIds.length > 0 &&
    compatibleModels.length > 0 &&
    hasCompatibleSelectedModel;
  const inferenceButtonHint = inferenceRunning
    ? 'Running inference...'
    : selectedImageIds.length === 0
      ? 'Select at least one uploaded image to run inference.'
      : compatibleModels.length === 0
        ? 'No compatible prototype model is registered for this modality.'
        : !selectedModel
          ? 'Select a compatible model first.'
          : 'Ready to run inference on selected image(s).';
  const modalityAlignmentText = !selectedModel
    ? 'No compatible model'
    : normalizeModality(selectedModel.modality) === 'generic'
      ? 'Generic workflow validator'
      : isModelCompatible(selectedModel, project?.modality)
        ? `Compatible with ${project?.modality ?? 'selected'} modality`
        : 'No compatible model';

  const executeInference = async () => {
    if (selectedImageIds.length === 0) {
      setInferenceError('Please select at least one image to run analysis.');
      return;
    }
    
    setInferenceRunning(true);
    setInferenceError('');
    setInferenceSuccess('');
    setExportError('');
    setBatchSummary(null);

    try {
      if (selectedImageIds.length === 0 || compatibleModels.length === 0 || !selectedModel) {
        throw new Error(!selectedModel ? 'Please select a compatible model first.' : compatibleModels.length === 0 ? 'No compatible prototype model is registered for this modality.' : 'Please select at least one image to run analysis.');
      }

      const experiment = await apiFetch<{ id: string }>('/api/v1/experiments', {
        method: 'POST',
        body: JSON.stringify({
          project_id: id,
          name: `${selectedModel.display_name} Run`,
          description: `Batch validation evaluation using ${selectedModel.display_name}`,
          model_name: selectedModel.display_name,
          model_version: selectedModel.version,
        }),
      });
      setLastExperimentId(experiment.id);

      const runData = await apiFetch<{ summary: any; results?: any[] }>(`/api/v1/experiments/${experiment.id}/run`, {
        method: 'POST',
        body: JSON.stringify({
          image_ids: selectedImageIds,
          model_id: selectedModel.id,
          clahe: claheEnabled,
          test_mode: false,
          preprocessing_config: { clahe: claheEnabled },
        }),
      });

      const normalizedResults = (runData.results || []).map(normalizeInferenceResult);
      setBatchSummary(runData.summary);
      setProjectInferences(normalizedResults);
      setInferenceSuccess(`Inference complete! ${runData.summary?.completed ?? normalizedResults.length} images analyzed.`);
      setSelectedImageIds([]);

      await fetchProjectDetails();
    } catch (err: any) {
      setInferenceError(err.message || 'Failed to complete model run.');
    } finally {
      setInferenceRunning(false);
    }
  };

  const formatBytes = (bytes: number) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  // SVG Chart calculation helper for Project Details
  const getProjectChartData = () => {
    const labels: { [key: string]: number } = {};
    projectInferences.forEach(inf => {
      const top = inf.predictions?.length
        ? inf.predictions.reduce((prev: any, current: any) =>
            prev.probability > current.probability ? prev : current
          )
        : null;
      const label = top?.class || inf.prediction_label || 'Unknown';
      labels[label] = (labels[label] || 0) + 1;
    });
    return labels;
  };

  const projectLabels = getProjectChartData();

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="animate-spin rounded-full h-8 w-8 border-t-2 border-b-2 border-cyan-500"></div>
      </div>
    );
  }

  if (fetchError || !project) {
    return (
      <div className="flex flex-col gap-6 max-w-7xl mx-auto pb-12">
        <div>
          <Link href="/dashboard/projects" className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-400 hover:text-slate-200 transition-colors uppercase tracking-wider">
            <ChevronLeft className="w-3.5 h-3.5" />
            <span>Back to Projects</span>
          </Link>
        </div>
        <div className="glass-card p-12 text-center rounded-lg flex flex-col items-center gap-4">
          <AlertCircle className="w-10 h-10 text-red-400" />
          <h3 className="text-sm font-semibold text-slate-300">Could not load project</h3>
          <p className="text-xs text-slate-500 max-w-md">{fetchError || 'Project not found or access denied.'}</p>
          <div className="flex items-center gap-3">
            <button
              onClick={fetchProjectDetails}
              className="inline-flex items-center gap-2 px-4 py-2 bg-cyan-600 hover:bg-cyan-500 rounded text-sm font-medium text-white transition-all"
            >
              <RefreshCw className="w-4 h-4" />
              Retry
            </button>
            <Link href="/dashboard/projects" className="px-4 py-2 border border-slate-800 hover:border-slate-600 rounded text-sm text-slate-300">
              Back to Projects
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-6 max-w-7xl mx-auto pb-12">
      {/* Back link */}
      <div>
        <Link href="/dashboard/projects" className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-400 hover:text-slate-200 transition-colors uppercase tracking-wider">
          <ChevronLeft className="w-3.5 h-3.5" />
          <span>Back to Projects</span>
        </Link>
      </div>

      {/* Warning Disclaimer Bar */}
      <div className="p-4 bg-amber-950/20 border border-amber-900/40 rounded-lg flex items-start gap-3 text-amber-300 text-xs">
        <Info className="w-4 h-4 mt-0.5 shrink-0 text-amber-400" />
        <div>
          <p className="font-semibold">Research Prototype Mode</p>
          <p className="text-amber-400/80 mt-0.5 font-sans">Current predictions are generated by a mock inference engine for workflow validation.</p>
        </div>
      </div>

      {/* Project Metadata Header */}
      <div className="glass-card p-6 rounded-lg flex flex-col gap-4 border-l-4 border-l-cyan-500">
        <div className="flex items-center justify-between">
          <span className="text-[10px] uppercase font-bold tracking-wider px-2 py-0.5 rounded bg-cyan-950/40 border border-cyan-800/40 text-cyan-400">
            {project?.modality.toUpperCase()} Modality
          </span>
          <span className="text-xs text-slate-500">
            Created: {project && new Date(project.created_at).toLocaleDateString()}
          </span>
        </div>
        <h1 className="text-2xl font-bold text-slate-100">{project?.name}</h1>
        <p className="text-sm text-slate-400 leading-relaxed max-w-4xl">{project?.description}</p>
        <div className="flex items-center gap-6 text-xs text-slate-400 border-t border-slate-900 pt-3 mt-1">
          <span>Target Anatomy: <strong className="text-slate-300">{project?.body_part}</strong></span>
          <span>•</span>
          <span>Images Uploaded: <strong className="text-slate-300">{images.length}</strong></span>
        </div>
      </div>

      {/* Model Inference Sandbox */}
      <div className="glass-card p-6 rounded-lg flex flex-col gap-6 border-t-2 border-t-indigo-500">
        <h2 className="font-semibold text-slate-200 flex items-center gap-2 border-b border-slate-900 pb-3">
          <BrainCircuit className="w-4.5 h-4.5 text-indigo-400" />
          <span>Model Inference Sandbox</span>
        </h2>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Controls */}
          <div className="lg:col-span-1 flex flex-col gap-4">
            <div className="flex flex-col gap-1.5">
              <label className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Select AI Model</label>
              {compatibleModels.length === 0 ? (
                <div className="flex items-center gap-2 p-2.5 bg-slate-950 border border-slate-800 rounded text-xs text-slate-500">
                  <AlertCircle className="w-3.5 h-3.5 shrink-0 text-slate-600" />
                  <span>No compatible prototype model is registered for this modality.</span>
                </div>
              ) : (
                <select 
                  value={selectedModelId}
                  onChange={(e) => setSelectedModelId(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded p-2.5 text-xs text-slate-300 focus:outline-none focus:border-cyan-500 font-mono"
                >
                  {compatibleModels.map(model => (
                    <option key={model.id} value={model.id}>
                      {model.display_name} ({model.version})
                    </option>
                  ))}
                </select>
              )}
              <div className="flex items-center gap-2 mt-2 select-none">
                <input 
                  type="checkbox" 
                  id="clahe-check"
                  checked={claheEnabled}
                  onChange={(e) => setClaheEnabled(e.target.checked)}
                  className="rounded bg-slate-950 border-slate-800 text-cyan-500 focus:ring-0 focus:ring-offset-0 w-3.5 h-3.5"
                />
                <label htmlFor="clahe-check" className="text-xs text-slate-400 cursor-pointer">
                  Apply CLAHE Contrast
                </label>
              </div>
            </div>

            <div className="flex flex-col gap-2 p-3 bg-[#0d1321]/50 border border-slate-900 rounded text-xs">
              <div className="flex justify-between items-center text-slate-400">
                <span>Selected Images:</span>
                <span className="font-mono text-cyan-400 font-bold">{selectedImageIds.length}</span>
              </div>
              <div className="flex justify-between items-center text-slate-400">
                <span>Modality Alignment:</span>
                <span className={selectedModel ? (normalizeModality(selectedModel.modality) === 'generic' ? 'text-cyan-400 font-medium' : 'text-emerald-400 font-medium') : 'text-amber-400 font-medium'}>{modalityAlignmentText}</span>
              </div>
            </div>

            <button
              onClick={executeInference}
              disabled={!isInferenceReady}
              className={`w-full p-2.5 rounded text-xs font-bold uppercase tracking-wider flex items-center justify-center gap-2 transition-all ${
                !isInferenceReady
                  ? 'bg-slate-900 border border-slate-800 text-slate-600 cursor-not-allowed'
                  : 'bg-indigo-600 hover:bg-indigo-500 text-slate-100 hover:scale-[1.01] shadow-lg shadow-indigo-950/40'
              }`}
            >
              {inferenceRunning ? (
                <>
                  <div className="animate-spin rounded-full h-3.5 w-3.5 border-t-2 border-slate-100 shrink-0"></div>
                  <span>Running AI Logits...</span>
                </>
              ) : (
                <>
                  <Cpu className="w-4 h-4" />
                  <span>Execute Inference Run</span>
                </>
              )}
            </button>

            <p className="text-[11px] text-slate-500">{inferenceButtonHint}</p>

            {inferenceError && (
              <div className="flex items-center gap-2 p-2.5 bg-red-950/20 border border-red-900/50 text-red-400 rounded text-xs">
                <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                <span>{inferenceError}</span>
              </div>
            )}

            {inferenceSuccess && (
              <div className="flex items-center gap-2 p-2.5 bg-emerald-950/20 border border-emerald-900/50 text-emerald-400 rounded text-xs">
                <CheckCircle className="w-3.5 h-3.5 shrink-0" />
                <span>{inferenceSuccess}</span>
              </div>
            )}
          </div>

          {/* Results Summary & SVG Chart */}
          <div className="lg:col-span-2 bg-[#0b101d] border border-slate-900 rounded-lg p-5 flex flex-col justify-between">
            {batchSummary ? (
              <div className="flex flex-col gap-4">
                <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider flex items-center justify-between">
                  <span>Batch Output Performance</span>
                  <div className="flex items-center gap-3">
                    <button 
                      onClick={() => downloadReport('csv')}
                      className="text-[10px] text-cyan-400 hover:text-cyan-300 font-bold hover:underline cursor-pointer"
                    >
                      Export CSV
                    </button>
                    <button 
                      onClick={() => downloadReport('pdf')}
                      className="text-[10px] text-indigo-400 hover:text-indigo-300 font-bold hover:underline cursor-pointer"
                    >
                      Export PDF
                    </button>
                    <span className="text-[10px] text-slate-500">Evaluation complete</span>
                  </div>
                </h3>

                {exportError && (
                  <div className="flex items-center gap-2 p-2.5 bg-red-950/20 border border-red-900/50 text-red-400 rounded text-xs">
                    <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                    <span>{exportError}</span>
                  </div>
                )}
                
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 bg-slate-950/50 p-4 border border-slate-900 rounded text-center">
                  <div className="flex flex-col">
                    <span className="text-slate-500 text-[10px] uppercase font-bold tracking-wider">Total</span>
                    <span className="text-lg font-bold text-slate-200 mt-0.5">{batchSummary.total_images}</span>
                  </div>
                  <div className="flex flex-col">
                    <span className="text-emerald-500 text-[10px] uppercase font-bold tracking-wider">Pass</span>
                    <span className="text-lg font-bold text-emerald-400 mt-0.5">{batchSummary.completed}</span>
                  </div>
                  <div className="flex flex-col">
                    <span className="text-red-500 text-[10px] uppercase font-bold tracking-wider">Fail</span>
                    <span className="text-lg font-bold text-red-400 mt-0.5">{batchSummary.failed}</span>
                  </div>
                  <div className="flex flex-col">
                    <span className="text-cyan-500 text-[10px] uppercase font-bold tracking-wider">Avg Conf</span>
                    <span className="text-lg font-bold text-cyan-400 mt-0.5">
                      {Math.round(batchSummary.average_confidence * 100)}%
                    </span>
                  </div>
                </div>

                <div className="flex flex-col gap-2 mt-2">
                  <h4 className="text-[10px] font-bold text-slate-500 uppercase tracking-wider">Prediction Category Frequency</h4>
                  <div className="flex flex-col gap-2.5">
                    {Object.keys(batchSummary.label_distribution).map(lbl => {
                      const count = batchSummary.label_distribution[lbl];
                      const total = batchSummary.completed || 1;
                      const pct = Math.round((count / total) * 100);
                      return (
                        <div key={lbl} className="flex flex-col gap-1.5">
                          <div className="flex justify-between text-xs font-mono text-slate-400">
                            <span>{lbl}</span>
                            <span>{count} / {total} ({pct}%)</span>
                          </div>
                          <div className="w-full bg-slate-950 rounded-full h-1.5 border border-slate-900">
                            <div className="bg-indigo-500 h-1 rounded-full" style={{ width: `${pct}%` }}></div>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              </div>
            ) : (
              <div className="flex-grow flex flex-col items-center justify-center gap-2 py-8 text-slate-500">
                <BarChart className="w-8 h-8 text-slate-700 animate-pulse" />
                <p className="text-xs">Select image checkboxes in the repository below and execute to see results.</p>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Grid: Left - Upload; Right - Gallery */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Upload Column */}
        <div className="lg:col-span-1 flex flex-col gap-6">
          <div className="glass-card p-6 rounded-lg flex flex-col gap-4">
            <h2 className="font-semibold text-slate-200 border-b border-slate-900 pb-3 flex items-center gap-2">
              <Upload className="w-4 h-4 text-cyan-400" />
              <span>Ingest Sample Images</span>
            </h2>

            {/* Drag Zone */}
            <div 
              onDragEnter={handleDrag}
              onDragOver={handleDrag}
              onDragLeave={handleDrag}
              onDrop={handleDrop}
              onClick={triggerFileInput}
              className={`border-2 border-dashed rounded-lg p-6 flex flex-col items-center justify-center gap-3 cursor-pointer transition-all ${
                dragActive 
                  ? 'border-cyan-500 bg-cyan-950/10' 
                  : 'border-slate-800 hover:border-slate-700 bg-slate-950/10'
              }`}
            >
              <input 
                ref={fileInputRef}
                type="file" 
                multiple
                className="hidden" 
                onChange={handleFileChange}
                accept=".png,.jpg,.jpeg,.dcm"
              />
              <FileImage className="w-10 h-10 text-slate-600 animate-pulse" />
              <p className="text-xs text-slate-300 text-center font-medium">
                Drag and drop medical files, or <span className="text-cyan-400 hover:underline">browse</span>
              </p>
              <span className="text-[10px] text-slate-500 text-center">
                Supports DICOM (.dcm) & images (.png, .jpg) up to 10MB
              </span>
            </div>

            {/* Upload notifications */}
            {uploadSuccess && (
              <div className="flex items-center gap-2 p-2.5 bg-emerald-950/30 border border-emerald-900/50 text-emerald-400 rounded text-xs">
                <CheckCircle className="w-3.5 h-3.5 shrink-0" />
                <span>{uploadSuccess}</span>
              </div>
            )}

            {/* Upload queue list */}
            {uploadingFiles.length > 0 && (
              <div className="flex flex-col gap-2 mt-2">
                <h3 className="text-[10px] font-bold text-slate-500 uppercase tracking-wider">Upload Activity</h3>
                <div className="flex flex-col gap-2 max-h-[200px] overflow-y-auto pr-1">
                  {uploadingFiles.map((file, idx) => (
                    <div key={idx} className="p-2.5 bg-[#0d1321]/50 border border-slate-900 rounded flex flex-col gap-1.5 text-xs">
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-slate-300 truncate font-mono max-w-[150px]">{file.name}</span>
                        <span className="text-[10px] text-slate-500 font-mono shrink-0">{formatBytes(file.size)}</span>
                      </div>
                      
                      {file.status === 'uploading' && (
                        <div className="w-full bg-slate-800 rounded-full h-1">
                          <div className="bg-cyan-500 h-1 rounded-full transition-all" style={{ width: `${file.progress}%` }}></div>
                        </div>
                      )}

                      {file.status === 'success' && (
                        <span className="text-[10px] text-emerald-400 font-medium">Uploaded Successfully</span>
                      )}

                      {file.status === 'error' && (
                        <span className="text-[10px] text-red-400 font-medium truncate">{file.error}</span>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Gallery Column */}
        <div className="lg:col-span-2 flex flex-col gap-6">
          <div className="glass-card p-6 rounded-lg flex flex-col min-h-[400px]">
            <h2 className="font-semibold text-slate-200 border-b border-slate-900 pb-3 flex items-center justify-between">
              <span className="flex items-center gap-2">
                <Database className="w-4 h-4 text-cyan-400" />
                <span>Uploaded Repository</span>
              </span>
              {images.length > 0 && (
                <div className="flex items-center gap-4">
                  <button 
                    onClick={handleSelectAll} 
                    className="text-[10px] font-bold text-cyan-400 hover:text-cyan-300 hover:underline uppercase tracking-wider"
                  >
                    {selectedImageIds.length === images.length ? 'Deselect All' : 'Select All'}
                  </button>
                  <span className="text-[10px] text-slate-500 font-mono">Cohort size: {images.length}</span>
                </div>
              )}
            </h2>

            {images.length === 0 ? (
              <div className="flex-grow flex flex-col items-center justify-center gap-2 py-16 text-slate-500">
                <FileSpreadsheet className="w-8 h-8 text-slate-700" />
                <p className="text-xs">No research images uploaded to this project yet.</p>
              </div>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mt-6">
                {images.map((image) => {
                  const isChecked = selectedImageIds.includes(image.id);
                  // Check if there is an inference result for this image
                  const infResult = projectInferences.find(x => x.image_id === image.id);
                  const confPercent = infResult ? Math.round(infResult.confidence_score * 100) : null;
                  
                  return (
                    <div 
                      key={image.id} 
                      onClick={() => handleImageSelect(image.id)}
                      className={`bg-[#0c1220]/70 border rounded-lg overflow-hidden flex flex-col justify-between hover:border-slate-700 transition-all group cursor-pointer ${
                        isChecked ? 'border-cyan-500 ring-1 ring-cyan-500/20' : 'border-slate-850'
                      }`}
                    >
                      {/* Thumbnail area */}
                      <div className="relative h-36 bg-slate-950 flex items-center justify-center border-b border-slate-900 shrink-0 select-none">
                        {/* Selector checkbox */}
                        <div className="absolute top-2.5 left-2.5 z-10">
                          <input 
                            type="checkbox"
                            checked={selectedImageIds.includes(image.id)}
                            onChange={(e) => {
                              e.stopPropagation();
                              handleImageSelect(image.id);
                            }}
                            onClick={(e) => e.stopPropagation()}
                            className="rounded bg-slate-950 border-slate-800 text-cyan-500 focus:ring-0 focus:ring-offset-0 w-3.5 h-3.5"
                          />
                        </div>

                        {image.is_dicom ? (
                          /* DICOM Professional Placeholder Card */
                          <div className="p-4 w-full h-full flex flex-col justify-between bg-gradient-to-br from-[#0c1220] to-[#121c33]">
                            <div className="flex justify-between items-start pl-6">
                              <span className="text-[9px] font-bold uppercase tracking-wider px-1.5 py-0.5 rounded bg-indigo-950 border border-indigo-850 text-indigo-400">
                                DICOM Layer
                              </span>
                              <span className="text-[9px] font-mono text-slate-500">.{image.file_extension}</span>
                            </div>
                            
                            <div className="flex flex-col gap-1 my-1">
                              <span className="text-[10px] font-medium text-slate-400 truncate font-mono">{image.original_filename}</span>
                              <div className="grid grid-cols-2 gap-2 text-[8px] text-slate-500 mt-1 font-semibold uppercase tracking-wider">
                                <span className="flex items-center gap-1">
                                  <span className="w-1.5 h-1.5 rounded-full bg-slate-600"></span>
                                  ANONYM: {image.anonymization_status}
                                </span>
                                <span className="flex items-center gap-1">
                                  <span className="w-1.5 h-1.5 rounded-full bg-slate-600"></span>
                                  PROCESS: {image.processing_status}
                                </span>
                              </div>
                            </div>

                            <div className="flex items-center gap-1 text-[8px] text-slate-500 border-t border-slate-900/60 pt-1.5 mt-0.5">
                              <EyeOff className="w-3 h-3 text-slate-600" />
                              <span>Preview Unavailable (dcm file)</span>
                            </div>
                          </div>
                        ) : (
                          /* Web Image Preview */
                          image.thumbnail_path ? (
                            <img 
                              src={image.thumbnail_path} 
                              alt={image.original_filename}
                              className="w-full h-full object-cover group-hover:scale-[1.02] transition-transform duration-300"
                              loading="lazy"
                            />
                          ) : (
                            <div className="flex flex-col items-center gap-1 text-slate-600 text-[10px]">
                              <FileImage className="w-6 h-6" />
                              <span>No preview</span>
                            </div>
                          )
                        )}

                        {/* Inference status badge overlay */}
                        {infResult && (
                          <div className="absolute top-2.5 right-2.5 z-10 px-2 py-0.5 rounded bg-emerald-950/80 border border-emerald-900/80 text-emerald-400 text-[8px] font-bold uppercase tracking-wider">
                            Analyzed: {infResult.prediction_label} ({confPercent}%)
                          </div>
                        )}
                      </div>

                      {/* Meta info area */}
                      <div className="p-3.5 flex flex-col gap-2 text-xs">
                        <div className="flex justify-between items-start gap-1">
                          <span className="font-semibold text-slate-300 truncate font-mono" title={image.original_filename}>
                            {image.original_filename}
                          </span>
                          <span className="text-[9px] text-slate-500 shrink-0 font-mono">
                            {formatBytes(image.file_size_bytes)}
                          </span>
                        </div>

                        <div className="flex justify-between items-center text-[10px] text-slate-400 mt-1">
                          <span className="flex items-center gap-1 text-slate-500">
                            Uploaded: <strong className="text-slate-400 font-mono">{new Date(image.uploaded_at).toLocaleDateString()}</strong>
                          </span>
                          <div className="flex items-center gap-2.5">
                            {infResult && !image.is_dicom && (
                              <button
                                onClick={(e) => {
                                  e.stopPropagation();
                                  handleViewExplainability(infResult.id);
                                }}
                                className="text-indigo-400 hover:text-indigo-300 hover:underline cursor-pointer font-semibold"
                              >
                                Explain
                              </button>
                            )}
                            {!image.is_dicom && (
                              <a 
                                href={image.public_url} 
                                target="_blank" 
                                rel="noopener noreferrer" 
                                onClick={(e) => e.stopPropagation()} // Stop checkbox trigger
                                className="text-cyan-400 hover:text-cyan-300 hover:underline cursor-pointer font-medium"
                              >
                                View Full
                              </a>
                            )}
                          </div>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Inference Results Table */}
      <div className="glass-card p-6 rounded-lg flex flex-col gap-4">
        <h2 className="font-semibold text-slate-200 border-b border-slate-900 pb-3 flex items-center gap-2">
          <BarChart className="w-4 h-4 text-cyan-400" />
          <span>Inference Results</span>
        </h2>

        {projectInferences.length > 0 && !lastExperimentId && (
          <div className="flex items-center gap-2 p-2.5 bg-slate-950/60 border border-slate-800 rounded text-xs text-slate-400">
            <Info className="w-3.5 h-3.5 shrink-0 text-slate-500" />
            <span>Export is available after running a batch analysis in this session.</span>
          </div>
        )}

        {projectInferences.length === 0 ? (
          <div className="flex flex-col items-center justify-center gap-2 py-12 text-slate-500">
            <BarChart className="w-8 h-8 text-slate-700" />
            <p className="text-xs">No inference results yet. Upload images and run analysis to begin.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead>
                <tr className="text-[10px] uppercase tracking-wider text-slate-500 border-b border-slate-900">
                  <th className="py-2 pr-4 font-semibold">Image</th>
                  <th className="py-2 pr-4 font-semibold">Prediction</th>
                  <th className="py-2 pr-4 font-semibold">Confidence</th>
                  <th className="py-2 pr-4 font-semibold">Model</th>
                  <th className="py-2 pr-4 font-semibold">Engine</th>
                  <th className="py-2 pr-4 font-semibold">Latency</th>
                  <th className="py-2 pr-4 font-semibold">Created</th>
                  <th className="py-2 pr-4 font-semibold">Explain</th>
                </tr>
              </thead>
              <tbody className="font-mono text-slate-400">
                {projectInferences.map((inf) => {
                  const conf = typeof inf.confidence_score === 'number'
                    ? `${Math.round(inf.confidence_score * 100)}%`
                    : '—';
                  const isFailed = inf.status === 'failed';
                  return (
                    <tr key={inf.id} className="border-b border-slate-900/60 hover:bg-slate-950/40">
                      <td className="py-2.5 pr-4 text-slate-300 truncate max-w-[180px]" title={inf.image_filename}>
                        {inf.image_filename}
                      </td>
                      <td className={`py-2.5 pr-4 font-semibold ${isFailed ? 'text-red-400' : 'text-emerald-400'}`}>
                        {inf.prediction_label || '—'}
                      </td>
                      <td className="py-2.5 pr-4 text-cyan-400">{conf}</td>
                      <td className="py-2.5 pr-4">{inf.model_name || '—'}</td>
                      <td className="py-2.5 pr-4 text-slate-500">{inf.engine_type || '—'}</td>
                      <td className="py-2.5 pr-4">{inf.latency_ms != null ? `${inf.latency_ms} ms` : '—'}</td>
                      <td className="py-2.5 pr-4 text-slate-500">
                        {inf.created_at ? new Date(inf.created_at).toLocaleString() : '—'}
                      </td>
                      <td className="py-2.5 pr-4">
                        {!isFailed ? (
                          <button
                            onClick={() => handleViewExplainability(inf.id)}
                            className="text-indigo-400 hover:text-indigo-300 hover:underline font-semibold font-sans"
                          >
                            View Heatmap
                          </button>
                        ) : (
                          <span className="text-slate-600 font-sans">Unavailable</span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Explainability Side-by-Side Modal */}
      {explainModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm">
          <div className="glass-card max-w-4xl w-full rounded-lg overflow-hidden border border-slate-800 flex flex-col max-h-[90vh]">
            {/* Header */}
            <div className="p-4 border-b border-slate-900 flex justify-between items-center bg-[#0d1321]/80">
              <div className="flex items-center gap-2">
                <BrainCircuit className="w-5 h-5 text-indigo-400" />
                <h3 className="font-bold text-slate-200">Prototype Explainability Overlay</h3>
              </div>
              <button 
                onClick={() => setExplainModalOpen(false)}
                className="text-slate-400 hover:text-slate-200 font-semibold text-sm uppercase tracking-wider animate-pulse"
              >
                Close
              </button>
            </div>

            {/* Content */}
            <div className="p-6 overflow-y-auto flex flex-col gap-6">
              {explainLoading && (
                <div className="flex flex-col items-center justify-center py-12 gap-2 text-slate-400 text-xs">
                  <div className="animate-spin rounded-full h-6 w-6 border-t-2 border-cyan-500"></div>
                  <span>Generating highlight regions...</span>
                </div>
              )}

              {explainError && (
                <div className="p-4 bg-red-950/20 border border-red-900/50 text-red-400 rounded text-xs text-center">
                  {explainError}
                </div>
              )}

              {explainData && (
                <div className="flex flex-col gap-6">
                  {/* Side-by-Side Comparison */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div className="flex flex-col gap-2">
                      <span className="text-[10px] uppercase font-bold tracking-wider text-slate-400 text-center bg-slate-950/40 p-1 border border-slate-900 rounded">Original Scan</span>
                      <div className="relative h-64 bg-slate-950 rounded border border-slate-900 flex items-center justify-center overflow-hidden">
                        <img 
                          src={explainData.original_image_url} 
                          alt="Original Scan"
                          className="max-h-full object-contain"
                        />
                      </div>
                    </div>
                    
                    <div className="flex flex-col gap-2">
                      <span className="text-[10px] uppercase font-bold tracking-wider text-indigo-400 text-center bg-indigo-950/10 p-1 border border-indigo-950/40 rounded">Research Overlay Map</span>
                      <div className="relative h-64 bg-slate-950 rounded border border-slate-900 flex items-center justify-center overflow-hidden">
                        <img 
                          src={explainData.heatmap_url} 
                          alt="Explainability Heatmap"
                          className="max-h-full object-contain"
                        />
                      </div>
                    </div>
                  </div>

                  {/* Metadata and Explanations */}
                  <div className="bg-[#0b101d]/60 border border-slate-900 rounded p-4 flex flex-col gap-3">
                    <div className="grid grid-cols-2 gap-4 text-[10px] text-slate-500 font-mono border-b border-slate-900 pb-2.5">
                      <span>Method: <strong className="text-slate-400">{explainData.explainability_method}</strong></span>
                      <span>Version: <strong className="text-slate-400">{explainData.explainability_version}</strong></span>
                      <span className="col-span-2">Generated: <strong className="text-slate-400">{new Date(explainData.heatmap_generated_at).toLocaleString()}</strong></span>
                    </div>

                    <div className="text-xs text-slate-300 leading-relaxed font-sans mt-1">
                      <p className="font-semibold text-slate-200">Interpretation:</p>
                      <p className="mt-1 text-slate-400">{explainData.explanation}</p>
                    </div>

                    {/* Disclaimers block */}
                    <div className="mt-2 p-3.5 bg-amber-950/10 border border-amber-900/30 rounded flex flex-col gap-1.5 text-[10px] font-sans text-amber-300">
                      <p className="font-semibold flex items-center gap-1">
                        <AlertCircle className="w-3.5 h-3.5 text-amber-400 shrink-0" />
                        Clinical Visual Interpretation Notice
                      </p>
                      <ul className="list-disc pl-4 flex flex-col gap-1 text-amber-400/80 mt-1">
                        <li>This prototype visualization highlights regions selected by a deterministic research overlay method.</li>
                        <li>This is for research interpretation only, not clinical decision-making.</li>
                        <li>The current visualization is not a clinically validated Grad-CAM output.</li>
                      </ul>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

import { useEffect, useRef } from 'react';
import type { TaskStatusResponse } from '../api/client';
import useTaskStatus from '../hooks/useTaskStatus';

const STAGE_LABELS: Record<string, string> = {
  PENDING: 'Waiting to start...',
  DOWNLOADING: 'Downloading video...',
  EXTRACTING_AUDIO: 'Extracting audio...',
  TRANSCRIBING: 'Transcribing speech...',
  SUMMARIZING: 'Generating summary...',
  GENERATING_PPTX: 'Creating presentation...',
  COMPLETE: 'Complete!',
  FAILED: 'Failed',
};

function getStageLabel(stage: string): string {
  return STAGE_LABELS[stage] ?? stage;
}

function getBarColor(statusValue: string): string {
  if (statusValue === 'COMPLETE') return 'bg-green-500';
  if (statusValue === 'FAILED') return 'bg-red-500';
  return 'bg-indigo-600';
}

interface ProgressTrackerProps {
  taskId: string;
  onComplete: (status: TaskStatusResponse) => void;
}

export function ProgressTracker({ taskId, onComplete }: ProgressTrackerProps) {
  const { status, error } = useTaskStatus(taskId);
  const completedRef = useRef(false);

  useEffect(() => {
    if (status && status.status === 'COMPLETE' && !completedRef.current) {
      completedRef.current = true;
      onComplete(status);
    }
  }, [status, onComplete]);

  const progress = status?.progress ?? 0;
  const stage = status?.stage ?? 'PENDING';
  const statusValue = status?.status ?? 'PENDING';
  const isFailed = statusValue === 'FAILED';

  return (
    <div className="bg-white rounded-2xl shadow-sm border border-gray-200 p-8 max-w-lg mx-auto">
      <div className="mb-4 flex items-center justify-between">
        <span className="text-sm font-medium text-gray-700">
          {getStageLabel(stage)}
        </span>
        <span className="text-sm font-medium text-gray-500">
          {Math.round(progress)}%
        </span>
      </div>

      {/* Progress Bar */}
      <div className="w-full bg-gray-100 rounded-full h-3 overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-500 ease-out ${getBarColor(statusValue)}`}
          style={{ width: `${Math.min(progress, 100)}%` }}
        />
      </div>

      {/* Error display */}
      {isFailed && (
        <div className="mt-4 rounded-lg bg-red-50 border border-red-200 p-4">
          <p className="text-sm text-red-700">
            {status?.error ?? error ?? 'An unknown error occurred.'}
          </p>
        </div>
      )}

      {/* Polling error (network issues) */}
      {error && !isFailed && (
        <p className="mt-3 text-xs text-amber-600">
          Connection issue — retrying automatically...
        </p>
      )}

      {/* Subtle animation indicator */}
      {!isFailed && statusValue !== 'COMPLETE' && (
        <div className="mt-4 flex items-center gap-2 text-xs text-gray-400">
          <svg className="animate-spin h-3.5 w-3.5" viewBox="0 0 24 24" fill="none">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
          </svg>
          Processing your video...
        </div>
      )}
    </div>
  );
}

import { useEffect, useRef } from 'react';
import type { TaskStatusResponse } from '../api/client';
import useTaskStatus from '../hooks/useTaskStatus';

const STAGES = ['PENDING', 'DOWNLOADING', 'EXTRACTING_AUDIO', 'TRANSCRIBING', 'SUMMARIZING', 'GENERATING_PPTX', 'COMPLETE'] as const;

const STAGE_LABELS: Record<string, string> = {
  PENDING: 'Waiting to start',
  DOWNLOADING: 'Downloading video',
  EXTRACTING_AUDIO: 'Extracting audio',
  TRANSCRIBING: 'Transcribing speech',
  SUMMARIZING: 'Generating summary',
  GENERATING_PPTX: 'Creating presentation',
  COMPLETE: 'Complete',
  FAILED: 'Failed',
};

function getStageLabel(stage: string): string {
  return STAGE_LABELS[stage] ?? stage;
}

type StageState = 'completed' | 'active' | 'future' | 'failed';

function getStageState(
  stageIndex: number,
  currentStageIndex: number,
  isFailed: boolean,
): StageState {
  if (stageIndex < currentStageIndex) return 'completed';
  if (stageIndex === currentStageIndex) return isFailed ? 'failed' : 'active';
  return 'future';
}

interface ProgressTrackerProps {
  taskId: string;
  onComplete: (status: TaskStatusResponse) => void;
}

export function ProgressTracker({ taskId, onComplete }: ProgressTrackerProps) {
  const { status, error, isPolling } = useTaskStatus(taskId);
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
  const isComplete = statusValue === 'COMPLETE';
  const currentStageIndex = STAGES.indexOf(stage as typeof STAGES[number]);

  // Progress bar color
  const barColorClass = isComplete
    ? 'bg-green-500'
    : isFailed
      ? 'bg-red-500'
      : 'bg-gradient-to-r from-purple-500 to-indigo-500';

  return (
    <div className="glass-card p-8 max-w-lg mx-auto">
      {/* Vertical Stage Timeline */}
      <div className="flex flex-col">
        {STAGES.map((s, idx) => {
          const state = getStageState(idx, currentStageIndex, isFailed);
          const isLast = idx === STAGES.length - 1;

          return (
            <div key={s} className="flex items-stretch">
              {/* Icon column */}
              <div className="flex flex-col items-center">
                {/* Stage icon */}
                <div
                  className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 ${
                    state === 'completed'
                      ? 'bg-green-500 text-white'
                      : state === 'active'
                        ? 'bg-purple-500 text-white animate-pulse shadow-lg shadow-purple-500/50'
                        : state === 'failed'
                          ? 'bg-red-500 text-white'
                          : 'border-2 border-white/20'
                  }`}
                >
                  {state === 'completed' && (
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={3}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                    </svg>
                  )}
                  {state === 'failed' && (
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={3}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
                    </svg>
                  )}
                  {state === 'active' && (
                    <div className="w-2.5 h-2.5 rounded-full bg-white" />
                  )}
                </div>

                {/* Connector line */}
                {!isLast && (
                  <div
                    className={`w-0.5 grow min-h-6 ${
                      state === 'completed' ? 'bg-green-500' : 'bg-white/20'
                    }`}
                  />
                )}
              </div>

              {/* Label column */}
              <div className={`ml-4 ${isLast ? 'pb-0' : 'pb-4'}`}>
                <span
                  className={`text-sm font-medium ${
                    state === 'completed'
                      ? 'text-green-400'
                      : state === 'active'
                        ? 'text-white'
                        : state === 'failed'
                          ? 'text-red-400'
                          : 'text-white/30'
                  }`}
                >
                  {getStageLabel(s)}
                </span>

                {/* Sub-stage detail for active stage */}
                {state === 'active' && status?.detail && (
                  <p className="text-white/40 text-xs mt-0.5">{status.detail}</p>
                )}
                {state === 'active' && !status?.detail && status?.sub_stage && (
                  <p className="text-white/40 text-xs mt-0.5">{status.sub_stage}</p>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {/* Overall progress bar */}
      <div className="mt-6 flex items-center gap-3">
        <div className="flex-1 bg-white/10 rounded-full h-1.5 overflow-hidden">
          <div
            className={`h-full rounded-full transition-all duration-500 ease-out ${barColorClass}`}
            style={{ width: `${Math.min(progress, 100)}%` }}
          />
        </div>
        <span className="text-white/40 text-xs tabular-nums">
          {Math.round(progress)}%
        </span>
      </div>

      {/* Error display */}
      {isFailed && (
        <div className="mt-4 rounded-lg bg-red-500/10 border border-red-500/30 backdrop-blur-sm p-4">
          <p className="text-sm text-red-300">
            {status?.error ?? error ?? 'An unknown error occurred.'}
          </p>
        </div>
      )}

      {/* Polling error (network issues) */}
      {error && !isFailed && (
        <p className="mt-3 text-xs text-amber-400/70">
          Connection issue — retrying automatically...
        </p>
      )}

      {/* Subtle polling indicator */}
      {!isFailed && !isComplete && isPolling && (
        <div className="mt-4 flex items-center gap-2 text-xs text-white/30">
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

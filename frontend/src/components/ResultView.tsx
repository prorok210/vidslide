import { useState } from 'react';
import type { TaskStatusResponse } from '../api/client';
import { getDownloadUrl } from '../api/client';

interface ResultViewProps {
  status: TaskStatusResponse;
  onReset: () => void;
}

export function ResultView({ status, onReset }: ResultViewProps) {
  const [showTranscript, setShowTranscript] = useState(false);

  const summary = status.result?.summary ?? '';
  const transcript = status.result?.transcript ?? '';
  const downloadUrl = getDownloadUrl(status.task_id);

  return (
    <div className="glass-card p-8 max-w-2xl mx-auto">
      {/* Success Badge */}
      <div className="flex items-center gap-2 mb-6 animate-[fadeInUp_0.5s_ease-out]">
        <div className="flex h-8 w-8 items-center justify-center rounded-full bg-green-500/20">
          <svg className="h-5 w-5 text-green-400" fill="none" viewBox="0 0 24 24" strokeWidth={2} stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" d="M4.5 12.75l6 6 9-13.5" />
          </svg>
        </div>
        <h2 className="text-lg font-semibold text-white">Processing Complete</h2>
      </div>

      {/* Executive Summary */}
      {summary && (
        <div className="mb-6">
          <h3 className="text-sm font-medium text-white/50 uppercase tracking-wider mb-2">
            Executive Summary
          </h3>
          <p className="text-white/80 leading-relaxed whitespace-pre-wrap">
            {summary}
          </p>
        </div>
      )}

      {/* Download Button */}
      <a
        href={downloadUrl}
        download
        className="flex w-full items-center justify-center gap-2 rounded-lg bg-gradient-to-r from-purple-500 to-indigo-500 px-4 py-3 text-sm font-medium text-white hover:from-purple-600 hover:to-indigo-600 transition-colors"
      >
        <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" strokeWidth={2} stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5M16.5 12L12 16.5m0 0L7.5 12m4.5 4.5V3" />
        </svg>
        Download Presentation (PPTX)
      </a>

      {/* Transcript Toggle */}
      {transcript && (
        <div className="mt-6">
          <button
            type="button"
            onClick={() => setShowTranscript((prev) => !prev)}
            className="flex items-center gap-1.5 text-sm font-medium text-white/60 hover:text-white transition-colors"
          >
            <svg
              className={`h-4 w-4 transition-transform ${showTranscript ? 'rotate-90' : ''}`}
              fill="none"
              viewBox="0 0 24 24"
              strokeWidth={2}
              stroke="currentColor"
            >
              <path strokeLinecap="round" strokeLinejoin="round" d="M8.25 4.5l7.5 7.5-7.5 7.5" />
            </svg>
            {showTranscript ? 'Hide Transcript' : 'Show Transcript'}
          </button>
          {showTranscript && (
            <pre className="mt-3 max-h-80 overflow-y-auto rounded-lg bg-white/5 border border-white/10 p-4 text-sm text-white/70 whitespace-pre-wrap font-mono leading-relaxed">
              {transcript}
            </pre>
          )}
        </div>
      )}

      {/* Process Another */}
      <button
        type="button"
        onClick={onReset}
        className="mt-6 w-full rounded-lg border border-white/20 px-4 py-2.5 text-sm font-medium text-white/70 hover:bg-white/10 transition-colors"
      >
        Process Another Video
      </button>
    </div>
  );
}

import { useState, useRef } from 'react';
import { uploadFile, submitYoutubeUrl } from '../api/client';

const MAX_FILE_SIZE = 500 * 1024 * 1024; // 500MB
const ACCEPTED_EXTENSIONS = '.mp4,.webm,.mkv,.avi,.mov';

type InputMode = 'file' | 'url';

interface UploadFormProps {
  onTaskCreated: (taskId: string) => void;
}

export function UploadForm({ onTaskCreated }: UploadFormProps) {
  const [mode, setMode] = useState<InputMode>('file');
  const [youtubeUrl, setYoutubeUrl] = useState('');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    setError(null);
    const file = e.target.files?.[0] ?? null;
    if (!file) {
      setSelectedFile(null);
      return;
    }
    if (file.size > MAX_FILE_SIZE) {
      setError(`File too large (${(file.size / 1024 / 1024).toFixed(1)}MB). Maximum size is 500MB.`);
      setSelectedFile(null);
      if (fileInputRef.current) fileInputRef.current.value = '';
      return;
    }
    setSelectedFile(file);
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);

    if (mode === 'file') {
      if (!selectedFile) {
        setError('Please select a video file.');
        return;
      }
      setIsSubmitting(true);
      try {
        const response = await uploadFile(selectedFile);
        onTaskCreated(response.task_id);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Upload failed.');
      } finally {
        setIsSubmitting(false);
      }
    } else {
      const trimmed = youtubeUrl.trim();
      if (!trimmed) {
        setError('Please enter a YouTube URL.');
        return;
      }
      setIsSubmitting(true);
      try {
        const response = await submitYoutubeUrl(trimmed);
        onTaskCreated(response.task_id);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Submission failed.');
      } finally {
        setIsSubmitting(false);
      }
    }
  }

  function switchMode(newMode: InputMode) {
    setMode(newMode);
    setError(null);
    setSelectedFile(null);
    setYoutubeUrl('');
    if (fileInputRef.current) fileInputRef.current.value = '';
  }

  return (
    <div className="bg-white rounded-2xl shadow-sm border border-gray-200 p-8 max-w-lg mx-auto">
      {/* Mode Tabs */}
      <div className="flex rounded-lg bg-gray-100 p-1 mb-6">
        <button
          type="button"
          onClick={() => switchMode('file')}
          className={`flex-1 py-2 text-sm font-medium rounded-md transition-colors ${
            mode === 'file'
              ? 'bg-white text-gray-900 shadow-sm'
              : 'text-gray-500 hover:text-gray-700'
          }`}
        >
          Upload File
        </button>
        <button
          type="button"
          onClick={() => switchMode('url')}
          className={`flex-1 py-2 text-sm font-medium rounded-md transition-colors ${
            mode === 'url'
              ? 'bg-white text-gray-900 shadow-sm'
              : 'text-gray-500 hover:text-gray-700'
          }`}
        >
          YouTube URL
        </button>
      </div>

      <form onSubmit={handleSubmit}>
        {mode === 'file' ? (
          <div className="mb-6">
            <label
              htmlFor="video-upload"
              className="block text-sm font-medium text-gray-700 mb-2"
            >
              Video File
            </label>
            <input
              ref={fileInputRef}
              id="video-upload"
              type="file"
              accept={ACCEPTED_EXTENSIONS}
              onChange={handleFileChange}
              className="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-medium file:bg-indigo-50 file:text-indigo-700 hover:file:bg-indigo-100 cursor-pointer"
            />
            <p className="mt-1.5 text-xs text-gray-400">
              MP4, WebM, MKV, AVI, MOV — up to 500MB
            </p>
            {selectedFile && (
              <p className="mt-2 text-sm text-gray-600">
                Selected: {selectedFile.name} ({(selectedFile.size / 1024 / 1024).toFixed(1)}MB)
              </p>
            )}
          </div>
        ) : (
          <div className="mb-6">
            <label
              htmlFor="youtube-url"
              className="block text-sm font-medium text-gray-700 mb-2"
            >
              YouTube URL
            </label>
            <input
              id="youtube-url"
              type="text"
              value={youtubeUrl}
              onChange={(e) => {
                setYoutubeUrl(e.target.value);
                setError(null);
              }}
              placeholder="https://youtube.com/watch?v=..."
              className="block w-full rounded-lg border border-gray-300 px-4 py-2.5 text-sm text-gray-900 placeholder-gray-400 focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20 focus:outline-none transition-colors"
            />
          </div>
        )}

        {error && (
          <p className="mb-4 text-sm text-red-600">{error}</p>
        )}

        <button
          type="submit"
          disabled={isSubmitting}
          className="w-full rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          {isSubmitting ? (
            <span className="flex items-center justify-center gap-2">
              <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24" fill="none">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
              </svg>
              Processing...
            </span>
          ) : (
            mode === 'file' ? 'Upload & Process' : 'Submit & Process'
          )}
        </button>
      </form>
    </div>
  );
}

import { useState, useRef, useEffect } from 'react';
import { uploadFile, submitRutubeUrl, submitYoutubeUrl, uploadCookies, getCookiesStatus } from '../api/client';
import { ThemeSelector } from './ThemeSelector';

const MAX_FILE_SIZE = 500 * 1024 * 1024; // 500MB
const ACCEPTED_EXTENSIONS = '.mp4,.webm,.mkv,.avi,.mov';

type InputMode = 'file' | 'url';

interface UploadFormProps {
  onTaskCreated: (taskId: string) => void;
}

export function UploadForm({ onTaskCreated }: UploadFormProps) {
  const [mode, setMode] = useState<InputMode>('file');
  const [videoUrl, setVideoUrl] = useState('');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [selectedTheme, setSelectedTheme] = useState('corporate');
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Cookies state
  const [cookiesExpanded, setCookiesExpanded] = useState(false);
  const [cookiesActive, setCookiesActive] = useState(false);
  const [cookiesFile, setCookiesFile] = useState<File | null>(null);
  const [cookiesUploading, setCookiesUploading] = useState(false);
  const [cookiesMessage, setCookiesMessage] = useState<string | null>(null);
  const cookiesInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    getCookiesStatus().then(s => setCookiesActive(s.active)).catch(() => {});
  }, []);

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

  async function handleCookiesUpload() {
    if (!cookiesFile) return;
    setCookiesUploading(true);
    setCookiesMessage(null);
    try {
      await uploadCookies(cookiesFile);
      setCookiesActive(true);
      setCookiesMessage('Cookies loaded successfully.');
      setCookiesFile(null);
      if (cookiesInputRef.current) cookiesInputRef.current.value = '';
    } catch (err) {
      setCookiesMessage(err instanceof Error ? err.message : 'Failed to upload cookies.');
    } finally {
      setCookiesUploading(false);
    }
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
        const response = await uploadFile(selectedFile, selectedTheme);
        onTaskCreated(response.task_id);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Upload failed.');
      } finally {
        setIsSubmitting(false);
      }
    } else {
      const trimmed = videoUrl.trim();
      if (!trimmed) {
        setError('Please enter a YouTube or Rutube URL.');
        return;
      }
      
      const isYoutube = trimmed.includes('youtube.com') || trimmed.includes('youtu.be');
      const isRutube = trimmed.includes('rutube.ru');
      
      if (!isYoutube && !isRutube) {
        setError('Please enter a valid YouTube or Rutube URL.');
        return;
      }
      
      setIsSubmitting(true);
      try {
        let response;
        if (isYoutube) {
          response = await submitYoutubeUrl(trimmed, selectedTheme);
        } else {
          response = await submitRutubeUrl(trimmed, selectedTheme);
        }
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
    setVideoUrl('');
    if (fileInputRef.current) fileInputRef.current.value = '';
  }

  return (
    <div className="glass-card p-8 max-w-lg mx-auto">
      {/* Mode Tabs */}
      <div className="flex rounded-lg bg-white/5 p-1 mb-6">
        <button
          type="button"
          onClick={() => switchMode('file')}
          className={`flex-1 py-2 text-sm font-medium rounded-md transition-colors ${
            mode === 'file'
              ? 'bg-white/20 text-white shadow-sm'
              : 'text-white/50 hover:text-white/70'
          }`}
        >
          Upload File
        </button>
        <button
          type="button"
          onClick={() => switchMode('url')}
          className={`flex-1 py-2 text-sm font-medium rounded-md transition-colors ${
            mode === 'url'
              ? 'bg-white/20 text-white shadow-sm'
              : 'text-white/50 hover:text-white/70'
          }`}
        >
          Video URL
        </button>
      </div>

      {/* Theme Selector */}
      <ThemeSelector selectedTheme={selectedTheme} onThemeChange={setSelectedTheme} />

      <form onSubmit={handleSubmit}>
        {mode === 'file' ? (
          <div className="mb-6">
            <label
              htmlFor="video-upload"
              className="block text-sm font-medium text-white/80 mb-2"
            >
              Video File
            </label>
            <input
              ref={fileInputRef}
              id="video-upload"
              type="file"
              accept={ACCEPTED_EXTENSIONS}
              onChange={handleFileChange}
              className="block w-full text-sm text-white/60 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-medium file:bg-white/20 file:text-white hover:file:bg-white/30 cursor-pointer"
            />
            <p className="mt-1.5 text-xs text-white/40">
              MP4, WebM, MKV, AVI, MOV — up to 500MB
            </p>
            {selectedFile && (
              <p className="mt-2 text-sm text-white/60">
                Selected: {selectedFile.name} ({(selectedFile.size / 1024 / 1024).toFixed(1)}MB)
              </p>
            )}
          </div>
        ) : (
          <div className="mb-4">
            <label
              htmlFor="video-url"
              className="block text-sm font-medium text-white/80 mb-2"
            >
              YouTube / Rutube URL
            </label>
            <input
              id="video-url"
              type="text"
              value={videoUrl}
              onChange={(e) => {
                setVideoUrl(e.target.value);
                setError(null);
              }}
              placeholder="https://youtube.com/watch?v=... or https://rutube.ru/video/..."
              className="block w-full rounded-lg border bg-white/5 border-white/20 px-4 py-2.5 text-sm text-white placeholder-white/40 focus:border-purple-400 focus:ring-2 focus:ring-purple-400/20 focus:outline-none transition-colors"
            />

            {/* Cookies collapsible section */}
            <div className="mt-3">
              <button
                type="button"
                onClick={() => setCookiesExpanded(v => !v)}
                className="flex items-center gap-1.5 text-xs text-white/50 hover:text-white/70 transition-colors"
              >
                <svg
                  className={`w-3 h-3 transition-transform ${cookiesExpanded ? 'rotate-90' : ''}`}
                  fill="none" viewBox="0 0 24 24" strokeWidth={2.5} stroke="currentColor"
                >
                  <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
                </svg>
                YouTube/Rutube cookies
                {cookiesActive && (
                  <span className="ml-1 inline-flex items-center gap-1 text-emerald-400">
                    <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 inline-block" />
                    active
                  </span>
                )}
              </button>

              {cookiesExpanded && (
                <div className="mt-2 p-3 rounded-lg bg-white/5 border border-white/10">
                  <p className="text-xs text-white/50 mb-2 leading-relaxed">
                    Some videos require a login. Export your cookies with the{' '}
                    <span className="text-white/70 font-medium">Get cookies.txt LOCALLY</span>{' '}
                    browser extension and upload the file here.
                  </p>
                  <div className="flex items-center gap-2">
                    <input
                      ref={cookiesInputRef}
                      type="file"
                      accept=".txt"
                      onChange={e => setCookiesFile(e.target.files?.[0] ?? null)}
                      className="flex-1 text-xs text-white/50 file:mr-2 file:py-1 file:px-2.5 file:rounded file:border-0 file:text-xs file:bg-white/15 file:text-white hover:file:bg-white/25 cursor-pointer"
                    />
                    <button
                      type="button"
                      disabled={!cookiesFile || cookiesUploading}
                      onClick={handleCookiesUpload}
                      className="shrink-0 px-3 py-1.5 text-xs font-medium rounded bg-white/15 text-white hover:bg-white/25 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
                    >
                      {cookiesUploading ? 'Uploading…' : 'Upload'}
                    </button>
                  </div>
                  {cookiesMessage && (
                    <p className={`mt-1.5 text-xs ${cookiesMessage.includes('success') ? 'text-emerald-400' : 'text-red-400'}`}>
                      {cookiesMessage}
                    </p>
                  )}
                </div>
              )}
            </div>
          </div>
        )}

        {error && (
          <p className="mb-4 text-sm text-red-400">{error}</p>
        )}

        <button
          type="submit"
          disabled={isSubmitting}
          className="w-full rounded-lg bg-gradient-to-r from-purple-500 to-indigo-500 px-4 py-2.5 text-sm font-medium text-white hover:from-purple-600 hover:to-indigo-600 focus:outline-none focus:ring-2 focus:ring-purple-500/20 disabled:opacity-50 disabled:cursor-not-allowed transition-colors mt-2"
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

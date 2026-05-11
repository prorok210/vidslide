import { useState, useCallback, useEffect } from 'react';
import type { TaskStatusResponse } from './api/client';
import { UploadForm } from './components/UploadForm';
import { ProgressTracker } from './components/ProgressTracker';
import { ResultView } from './components/ResultView';
import useSession from './hooks/useSession';

type AppState = 'idle' | 'processing' | 'complete';

function App() {
  const [appState, setAppState] = useState<AppState>('idle');
  const [taskId, setTaskId] = useState<string | null>(null);
  const [completedStatus, setCompletedStatus] = useState<TaskStatusResponse | null>(null);
  const { activeTask, isLoading: sessionLoading } = useSession();

  const handleTaskCreated = useCallback((newTaskId: string) => {
    setTaskId(newTaskId);
    setAppState('processing');
  }, []);

  useEffect(() => {
    if (activeTask && appState === 'idle') {
      setTaskId(activeTask.task_id);
      setAppState('processing');
    }
  }, [activeTask]); // eslint-disable-line react-hooks/exhaustive-deps

  const handleComplete = useCallback((status: TaskStatusResponse) => {
    setCompletedStatus(status);
    setAppState('complete');
  }, []);

  const handleReset = useCallback(() => {
    setAppState('idle');
    setTaskId(null);
    setCompletedStatus(null);
  }, []);

  return (
    <div className="min-h-screen bg-gradient-to-br from-purple-900 via-blue-900 to-indigo-900 relative overflow-hidden">
      {/* Decorative animated blobs */}
      <div className="absolute top-[-10%] left-[-5%] w-72 h-72 bg-purple-500/20 rounded-full blur-3xl animate-float" />
      <div className="absolute bottom-[-10%] right-[-5%] w-96 h-96 bg-blue-500/20 rounded-full blur-3xl animate-float" style={{ animationDelay: '2s' }} />
      <div className="absolute top-[40%] right-[-10%] w-80 h-80 bg-indigo-500/15 rounded-full blur-3xl animate-float" style={{ animationDelay: '4s' }} />

      <div className="max-w-4xl mx-auto px-4 py-12 relative z-10">
        <h1 className="text-4xl font-bold text-white text-center mb-2">
          VidSlide
        </h1>
        <p className="text-lg text-white/60 text-center mb-12">
          Upload a video or paste a YouTube / Rutube link — get a presentation in minutes.
        </p>

        {appState === 'idle' && (
          sessionLoading ? (
            <p className="text-center text-white/40 text-sm">Loading...</p>
          ) : (
            <UploadForm onTaskCreated={handleTaskCreated} />
          )
        )}

        {appState === 'processing' && taskId && (
          <ProgressTracker taskId={taskId} onComplete={handleComplete} />
        )}

        {appState === 'complete' && completedStatus && (
          <ResultView status={completedStatus} onReset={handleReset} />
        )}
      </div>
    </div>
  );
}

export default App

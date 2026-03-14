import { useState, useCallback } from 'react';
import type { TaskStatusResponse } from './api/client';
import { UploadForm } from './components/UploadForm';
import { ProgressTracker } from './components/ProgressTracker';
import { ResultView } from './components/ResultView';

type AppState = 'idle' | 'processing' | 'complete';

function App() {
  const [appState, setAppState] = useState<AppState>('idle');
  const [taskId, setTaskId] = useState<string | null>(null);
  const [completedStatus, setCompletedStatus] = useState<TaskStatusResponse | null>(null);

  const handleTaskCreated = useCallback((newTaskId: string) => {
    setTaskId(newTaskId);
    setAppState('processing');
  }, []);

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
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-4xl mx-auto px-4 py-12">
        <h1 className="text-4xl font-bold text-gray-900 text-center mb-2">
          VidSlide
        </h1>
        <p className="text-lg text-gray-500 text-center mb-12">
          Upload a video or paste a YouTube link — get a presentation in minutes.
        </p>

        {appState === 'idle' && (
          <UploadForm onTaskCreated={handleTaskCreated} />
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

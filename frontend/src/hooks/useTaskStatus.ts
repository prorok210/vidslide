import { useEffect, useState } from 'react';
import { getTaskStatus, type TaskStatusResponse } from '../api/client';

interface UseTaskStatusReturn {
  status: TaskStatusResponse | null;
  error: string | null;
  isPolling: boolean;
}

/**
 * React hook for polling task status
 * Automatically polls every 2 seconds until task completes or fails
 * @param taskId - The task ID to poll, or null to disable polling
 * @returns Object containing status, error, and polling state
 */
export default function useTaskStatus(taskId: string | null): UseTaskStatusReturn {
  const [status, setStatus] = useState<TaskStatusResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isPolling, setIsPolling] = useState(false);

  useEffect(() => {
    // Don't poll if no taskId provided
    if (!taskId) {
      setStatus(null);
      setError(null);
      setIsPolling(false);
      return;
    }

    setIsPolling(true);

    // Initial fetch
    const fetchStatus = async () => {
      try {
        const response = await getTaskStatus(taskId);
        setStatus(response);
        setError(null);

        // Stop polling if task is complete or failed
        if (response.status === 'COMPLETE' || response.status === 'FAILED') {
          setIsPolling(false);
          return false; // Signal to stop polling
        }

        return true; // Continue polling
      } catch (err) {
        const errorMessage = err instanceof Error ? err.message : 'Unknown error';
        setError(errorMessage);
        return true; // Continue polling on error
      }
    };

    // Perform initial fetch
    void fetchStatus();

    // Set up interval for polling
    const interval = setInterval(async () => {
      const shouldContinue = await fetchStatus();
      if (!shouldContinue) {
        clearInterval(interval);
      }
    }, 2000);

    // Cleanup on unmount or taskId change
    return () => {
      clearInterval(interval);
      setIsPolling(false);
    };
  }, [taskId]);

  return { status, error, isPolling };
}

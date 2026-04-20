import { useEffect, useState } from 'react';
import { getSessionTasks, type TaskStatusResponse } from '../api/client';

interface UseSessionReturn {
  sessionTasks: TaskStatusResponse[];
  isLoading: boolean;
  activeTask: TaskStatusResponse | null;
  refreshSession: () => void;
}

export default function useSession(): UseSessionReturn {
  const [sessionTasks, setSessionTasks] = useState<TaskStatusResponse[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  const fetchSession = async () => {
    try {
      const tasks = await getSessionTasks();
      setSessionTasks(tasks);
    } catch {
      setSessionTasks([]);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    void fetchSession();
  }, []);

  // Find an active (non-terminal) task for auto-resume
  const activeTask = sessionTasks.find(
    (t) => t.status !== 'COMPLETE' && t.status !== 'FAILED' && t.status !== 'UNKNOWN'
  ) ?? null;

  const refreshSession = () => {
    setIsLoading(true);
    void fetchSession();
  };

  return { sessionTasks, isLoading, activeTask, refreshSession };
}

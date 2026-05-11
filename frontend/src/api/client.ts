// API client for VidSlide backend
// Uses native fetch API with strict TypeScript types

// ============================================================================
// Types and Interfaces
// ============================================================================

export interface UploadResponse {
  task_id: string;
  theme: string;
}

export interface TaskResult {
  summary: string;
  pptx_download_url: string;
  transcript: string;
}

export interface TaskStatusResponse {
  task_id: string;
  status: string;
  progress: number;
  stage: string;
  error: string | null;
  result: TaskResult | null;
  sub_stage: string | null;
  detail: string | null;
}

// ============================================================================
// API Client Functions
// ============================================================================

/**
 * Upload a video file to the backend
 * @param file - Video file to upload
 * @param theme - Presentation theme (default: 'corporate')
 * @returns Promise containing task_id and theme
 * @throws Error if upload fails
 */
export async function uploadFile(file: File, theme: string = 'corporate'): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append('file', file);

  const response = await fetch(`/api/tasks/upload?theme=${encodeURIComponent(theme)}`, {
    method: 'POST',
    body: formData,
    credentials: 'include',
    // Note: Do NOT set Content-Type header - browser will set multipart boundary
  });

  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(`Upload failed: ${response.status} ${errorText}`);
  }

  const data = (await response.json()) as UploadResponse;
  return data;
}

/**
 * Submit a Rutube URL for processing
 * @param url - Rutube URL to process
 * @param theme - Presentation theme (default: 'corporate')
 * @returns Promise containing task_id and theme
 * @throws Error if submission fails
 */
export async function submitRutubeUrl(url: string, theme: string = 'corporate'): Promise<UploadResponse> {
  const response = await fetch('/api/tasks/rutube', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ url, theme }),
    credentials: 'include',
  });

  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(`Rutube submission failed: ${response.status} ${errorText}`);
  }

  const data = (await response.json()) as UploadResponse;
  return data;
}

/**
 * Submit a YouTube URL for processing
 * @param url - YouTube URL to process
 * @param theme - Presentation theme (default: 'corporate')
 * @returns Promise containing task_id and theme
 * @throws Error if submission fails
 */
export async function submitYoutubeUrl(url: string, theme: string = 'corporate'): Promise<UploadResponse> {
  const response = await fetch('/api/tasks/youtube', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ url, theme }),
    credentials: 'include',
  });

  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(`YouTube submission failed: ${response.status} ${errorText}`);
  }

  const data = (await response.json()) as UploadResponse;
  return data;
}

/**
 * Get the current status of a task
 * @param taskId - The task ID to poll
 * @returns Promise containing task status and progress
 * @throws Error if request fails
 */
export async function getTaskStatus(taskId: string): Promise<TaskStatusResponse> {
  const response = await fetch(`/api/tasks/${taskId}/status`, {
    method: 'GET',
    credentials: 'include',
  });

  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(`Status check failed: ${response.status} ${errorText}`);
  }

  const data = (await response.json()) as TaskStatusResponse;
  return data;
}

/**
 * Get the download URL for a completed task's PPTX file
 * @param taskId - The task ID to download
 * @returns The download URL (relative path)
 */
export function getDownloadUrl(taskId: string): string {
  return `/api/tasks/${taskId}/download`;
}

/**
 * Upload a YouTube cookies.txt file (Netscape format)
 * @param file - cookies.txt exported from browser
 * @returns Promise with status confirmation
 * @throws Error if upload fails
 */
export async function uploadCookies(file: File): Promise<{ status: string }> {
  const formData = new FormData();
  formData.append('file', file);

  const response = await fetch('/api/cookies', {
    method: 'POST',
    body: formData,
    credentials: 'include',
  });

  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(`Cookies upload failed: ${response.status} ${errorText}`);
  }

  return (await response.json()) as { status: string };
}

/**
 * Check if a cookies file is currently active on the server
 */
export async function getCookiesStatus(): Promise<{ active: boolean; size_bytes?: number }> {
  const response = await fetch('/api/cookies/status', { credentials: 'include' });
  if (!response.ok) return { active: false };
  return (await response.json()) as { active: boolean; size_bytes?: number };
}

/**
 * Get all tasks from the current session
 * @returns Promise containing array of session task statuses
 * @throws Error if request fails
 */
export async function getSessionTasks(): Promise<TaskStatusResponse[]> {
  const response = await fetch('/api/tasks/session', {
    method: 'GET',
    credentials: 'include',
  });

  if (!response.ok) {
    return [];
  }

  const data = (await response.json()) as TaskStatusResponse[];
  return data;
}

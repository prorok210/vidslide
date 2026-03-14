// API client for VidSlide backend
// Uses native fetch API with strict TypeScript types

// ============================================================================
// Types and Interfaces
// ============================================================================

export interface UploadResponse {
  task_id: string;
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
}

// ============================================================================
// API Client Functions
// ============================================================================

/**
 * Upload a video file to the backend
 * @param file - Video file to upload
 * @returns Promise containing task_id
 * @throws Error if upload fails
 */
export async function uploadFile(file: File): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append('file', file);

  const response = await fetch('/api/tasks/upload', {
    method: 'POST',
    body: formData,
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
 * Submit a YouTube URL for processing
 * @param url - YouTube URL to process
 * @returns Promise containing task_id
 * @throws Error if submission fails
 */
export async function submitYoutubeUrl(url: string): Promise<UploadResponse> {
  const response = await fetch('/api/tasks/youtube', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ url }),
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

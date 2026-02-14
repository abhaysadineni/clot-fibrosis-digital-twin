const API_BASE = import.meta.env.VITE_API_URL || '';

export async function submitJob(formData: FormData): Promise<any> {
  const res = await fetch(`${API_BASE}/api/jobs`, {
    method: 'POST',
    body: formData,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'Submission failed');
  }
  return res.json();
}

export async function getJobStatus(jobId: string): Promise<any> {
  const res = await fetch(`${API_BASE}/api/jobs/${jobId}`);
  if (!res.ok) throw new Error('Failed to fetch job status');
  return res.json();
}

export async function getJobResult(jobId: string): Promise<any> {
  const res = await fetch(`${API_BASE}/api/jobs/${jobId}/result`);
  if (!res.ok) throw new Error('Failed to fetch results');
  return res.json();
}

export function getPdbUrl(jobId: string, filename: string): string {
  return `${API_BASE}/api/jobs/${jobId}/pdb/${filename}`;
}

export function getReportUrl(jobId: string): string {
  return `${API_BASE}/api/jobs/${jobId}/report`;
}

export function getLogsUrl(jobId: string): string {
  return `${API_BASE}/api/jobs/${jobId}/logs`;
}

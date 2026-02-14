import { useState, useEffect, useCallback, useRef } from 'react';
import { getJobStatus, getJobResult, getLogsUrl } from '../utils/api';

interface JobState {
  status: string;
  progress: number;
  result: any | null;
  logs: string[];
  error: string | null;
}

export function useJob(jobId: string | null) {
  const [state, setState] = useState<JobState>({
    status: 'queued',
    progress: 0,
    result: null,
    logs: [],
    error: null,
  });
  const eventSourceRef = useRef<EventSource | null>(null);
  const pollingRef = useRef<number | null>(null);

  const fetchResult = useCallback(async (id: string) => {
    try {
      const result = await getJobResult(id);
      setState(prev => ({ ...prev, status: 'completed', progress: 1, result }));
    } catch (e: any) {
      setState(prev => ({ ...prev, error: e.message }));
    }
  }, []);

  useEffect(() => {
    if (!jobId) return;

    // Set up SSE for logs
    const es = new EventSource(getLogsUrl(jobId));
    eventSourceRef.current = es;

    es.onmessage = (event) => {
      setState(prev => ({
        ...prev,
        logs: [...prev.logs, event.data],
      }));
    };

    es.addEventListener('progress', (event: any) => {
      const progress = parseFloat(event.data);
      if (!isNaN(progress)) {
        setState(prev => ({ ...prev, progress, status: 'running' }));
      }
    });

    es.addEventListener('status', (event: any) => {
      const [status, prog] = event.data.split('|');
      setState(prev => ({
        ...prev,
        status,
        progress: parseFloat(prog) || prev.progress,
      }));
      if (status === 'completed') {
        fetchResult(jobId);
      } else if (status === 'failed') {
        setState(prev => ({ ...prev, error: 'Simulation failed' }));
      }
    });

    es.addEventListener('done', () => {
      es.close();
    });

    es.onerror = () => {
      es.close();
      // Fall back to polling
      pollingRef.current = window.setInterval(async () => {
        try {
          const meta = await getJobStatus(jobId);
          setState(prev => ({
            ...prev,
            status: meta.status,
            progress: meta.progress,
          }));
          if (meta.status === 'completed') {
            window.clearInterval(pollingRef.current!);
            fetchResult(jobId);
          } else if (meta.status === 'failed') {
            window.clearInterval(pollingRef.current!);
            setState(prev => ({ ...prev, error: meta.error || 'Job failed' }));
          }
        } catch {}
      }, 1500);
    };

    return () => {
      es.close();
      if (pollingRef.current) window.clearInterval(pollingRef.current);
    };
  }, [jobId, fetchResult]);

  return state;
}

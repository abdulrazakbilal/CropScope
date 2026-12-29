import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, catchError, throwError } from 'rxjs';
import { Analysis, Datasets, Pt } from './models';

/** Dev server (port 4300) talks to the backend on port 8001. When the backend serves the page itself, use the same address. */
export const API = typeof location !== 'undefined' && location.port === '4300' ? `http://${location.hostname}:8001` : '';

export function errorText(e: unknown): string {
  if (!(e instanceof HttpErrorResponse)) return 'Something went wrong. Try again.';
  if (e.status === 0) return 'unreachable';
  const d = e.error?.detail;
  if (typeof d === 'string') return d;
  if (Array.isArray(d)) return 'The request was incomplete. Add at least one photo.';
  return `The server returned an error (${e.status}).`;
}

export interface ServerStatus { status: string; gap_model_loaded: boolean; leaf_model_loaded: boolean; leaf_model_error: string; }

@Injectable({ providedIn: 'root' })
export class ApiService {
  private http = inject(HttpClient);

  status(): Observable<ServerStatus> {
    return this.http.get<ServerStatus>(`${API}/api/status`);
  }

  analyze(files: File[], boundaries: (Pt[] | null)[], fieldName: string, leaves: File[] = []): Observable<Analysis> {
    const fd = new FormData();
    files.forEach((f) => fd.append('images', f, f.name));
    leaves.forEach((f) => fd.append('leaf_images', f, f.name));
    fd.append('boundaries', JSON.stringify(boundaries));
    fd.append('field_name', fieldName);
    return this.http.post<Analysis>(`${API}/api/analyze`, fd).pipe(
      catchError((e) => throwError(() => new Error(errorText(e)))));
  }

  datasets(): Observable<Datasets> { return this.http.get<Datasets>(`${API}/api/datasets`); }
  datasetThumb(kind: 'gap' | 'leaf', name: string): string { return `${API}/api/datasets/${kind}/thumb?name=${encodeURIComponent(name)}`; }
  datasetFile(kind: 'gap' | 'leaf', name: string): Observable<Blob> {
    return this.http.get(`${API}/api/datasets/${kind}/file`, { params: { name }, responseType: 'blob' });
  }

  abs(url: string): string { return API + url; }
}

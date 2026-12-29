import { HttpClient } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';
import { API } from './api.service';

export type Lang = 'en' | 'te' | 'hi';
export const LANGS: { code: Lang; label: string }[] = [
  { code: 'en', label: 'English' }, { code: 'te', label: 'తెలుగు' }, { code: 'hi', label: 'हिन्दी' },
];
type Table = Record<string, Record<string, string | string[]>>;

/** Only the words needed when the server cannot be reached (the full table comes from the server). */
const OFFLINE: Record<string, string> = {
  'app.status.ok': 'Analysis server ready', 'app.status.down': 'Server not reachable', 'app.status.check': 'Checking server',
};

function stored(): Lang {
  try {
    const v = localStorage.getItem('cropscope.lang');
    if (v === 'te' || v === 'hi' || v === 'en') return v;
  } catch { /* storage blocked: use English */ }
  return 'en';
}

/** Words of the page in English, Telugu and Hindi. The same table (backend/app/strings.json) also writes the PDF report. */
@Injectable({ providedIn: 'root' })
export class I18n {
  private http = inject(HttpClient);
  lang = signal<Lang>(stored());
  private table = signal<Table>({});

  constructor() {
    document.documentElement.lang = this.lang();
    this.http.get<Table>(`${API}/api/strings`).subscribe({ next: (t) => this.table.set(t), error: () => {} });
  }

  setLang(l: Lang) {
    this.lang.set(l);
    document.documentElement.lang = l;
    try { localStorage.setItem('cropscope.lang', l); } catch { /* ignore */ }
  }

  /** Text for a key in the chosen language ('' while the table is loading). {name} placeholders are filled from p. */
  t(key: string, p?: Record<string, string | number>): string {
    const e = this.table()[key];
    const v = e?.[this.lang()] ?? e?.['en'] ?? OFFLINE[key] ?? '';
    if (typeof v !== 'string') return '';
    return p ? v.replace(/\{(\w+)\}/g, (_, k: string) => String(p[k] ?? '')) : v;
  }

  /** Same, but gives `fallback` when the key does not exist (for words that come from the server, such as place names). */
  tf(key: string, fallback: string): string { return this.t(key) || fallback; }
}

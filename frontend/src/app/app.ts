import { Component, computed, inject, signal } from '@angular/core';
import { forkJoin } from 'rxjs';
import { ApiService } from './api.service';
import { I18n, LANGS } from './i18n.service';
import { Analysis, Datasets, Item, Pt } from './models';
import { ServerStatus } from './api.service';
import { BoundaryEditor } from './components/boundary-editor/boundary-editor';
import { DatasetPicker } from './components/dataset-picker/dataset-picker';
import { ResultView } from './components/result-view/result-view';
import { UploadPanel } from './components/upload-panel/upload-panel';

export const MAX_IMAGES = 6;

@Component({
  selector: 'app-root',
  imports: [UploadPanel, BoundaryEditor, ResultView, DatasetPicker],
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App {
  private api = inject(ApiService);
  i18n = inject(I18n);
  langs = LANGS;
  t = (key: string, p?: Record<string, string | number>) => this.i18n.t(key, p);
  private nextId = 1;

  items = signal<Item[]>([]);
  leaves = signal<Item[]>([]);
  datasets = signal<Datasets | null>(null);
  picker = signal<'gap' | 'leaf' | null>(null);
  leafModel = signal<{ ok: boolean; error: string }>({ ok: true, error: '' });
  fieldName = signal('');
  loading = signal(false);
  /** Message from the server (English), or a message key that is translated when shown. */
  private errRaw = signal('');
  private errKey = signal<{ key: string; p?: Record<string, string | number> } | null>(null);
  error = computed(() => { const k = this.errKey(); return k ? this.i18n.t(k.key, k.p) : this.errRaw(); });
  result = signal<Analysis | null>(null);
  editingId = signal<number | null>(null);
  serverState = signal<'checking' | 'ok' | 'down'>('checking');
  max = MAX_IMAGES;

  editing = computed(() => this.items().find((i) => i.id === this.editingId()) ?? null);
  canRun = computed(() => (this.items().length > 0 || this.leaves().length > 0) && !this.loading());

  constructor() {
    // a photo dropped outside the drop box would make the browser open it and leave the page
    const stop = (e: Event) => e.preventDefault();
    window.addEventListener('dragover', stop);
    window.addEventListener('drop', stop);
    this.api.datasets().subscribe({ next: (d) => this.datasets.set(d), error: () => {} });
    this.api.status().subscribe({
      next: (s: ServerStatus) => {
        this.serverState.set(s.gap_model_loaded ? 'ok' : 'down');
        this.leafModel.set({ ok: s.leaf_model_loaded, error: s.leaf_model_error });
      },
      error: () => this.serverState.set('down'),
    });
  }

  /** Photos ticked in the dataset picker: fetch each one and add it like an upload. */
  addFromDataset(kind: 'gap' | 'leaf', names: string[]) {
    this.picker.set(null);
    this.clearError();
    const have = new Set((kind === 'gap' ? this.items() : this.leaves()).map((i) => i.file.name));
    names = names.filter((n) => !have.has(n.split('/').pop() ?? n));      // already added: skip, so there are no doubles
    if (!names.length) { this.failKey('err.dup'); return; }
    forkJoin(names.map((n) => this.api.datasetFile(kind, n))).subscribe({
      next: (blobs) => {
        const files = blobs.map((blob, i) => new File([blob], names[i].split('/').pop() ?? names[i], { type: blob.type || 'image/png' }));
        if (kind === 'gap') this.add(files); else this.addLeaves(files);
      },
      error: () => this.failKey('err.dataset'),
    });
  }

  private clearError() { this.errKey.set(null); this.errRaw.set(''); }
  private fail(text: string) { this.errKey.set(null); this.errRaw.set(text); }
  private failKey(key: string, p?: Record<string, string | number>) { this.errRaw.set(''); this.errKey.set({ key, p }); }

  add(files: File[]) {
    const room = MAX_IMAGES - this.items().length;
    if (files.length > room) this.failKey('err.max.drone', { max: MAX_IMAGES, room });
    else this.clearError();
    const added = files.slice(0, Math.max(room, 0)).map((file) => ({ id: this.nextId++, file, url: URL.createObjectURL(file), boundary: null }));
    this.items.update((l) => [...l, ...added]);
  }

  addLeaves(files: File[]) {
    const room = MAX_IMAGES - this.leaves().length;
    if (files.length > room) this.failKey('err.max.leaf', { max: MAX_IMAGES, room });
    else this.clearError();
    const added = files.slice(0, Math.max(room, 0)).map((file) => ({ id: this.nextId++, file, url: URL.createObjectURL(file), boundary: null }));
    this.leaves.update((l) => [...l, ...added]);
  }

  removeLeaf(id: number) {
    const it = this.leaves().find((i) => i.id === id);
    if (it) URL.revokeObjectURL(it.url);
    this.leaves.update((l) => l.filter((i) => i.id !== id));
  }

  remove(id: number) {
    const it = this.items().find((i) => i.id === id);
    if (it) URL.revokeObjectURL(it.url);
    this.items.update((l) => l.filter((i) => i.id !== id));
  }

  saveBoundary(pts: Pt[] | null) {
    const id = this.editingId();
    this.items.update((l) => l.map((i) => (i.id === id ? { ...i, boundary: pts } : i)));
    this.editingId.set(null);
  }

  run() {
    if (this.loading()) return;
    const list = this.items();
    this.loading.set(true);
    this.clearError();
    this.api.analyze(list.map((i) => i.file), list.map((i) => i.boundary), this.fieldName(), this.leaves().map((i) => i.file)).subscribe({
      next: (r) => { this.result.set(r); this.loading.set(false); setTimeout(() => document.getElementById('results')?.scrollIntoView({ behavior: 'smooth' })); },
      error: (e: Error) => { if (e.message === 'unreachable') this.failKey('err.server'); else this.fail(e.message); this.loading.set(false); setTimeout(() => document.querySelector('.error')?.scrollIntoView({ behavior: 'smooth', block: 'center' })); },
    });
  }

  reset() {
    [...this.items(), ...this.leaves()].forEach((i) => URL.revokeObjectURL(i.url));
    this.items.set([]);
    this.leaves.set([]);
    this.result.set(null);
    this.clearError();
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }
}

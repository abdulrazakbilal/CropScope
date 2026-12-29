import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
// @ts-ignore  the same table the server uses (backend/app/strings.json)
import STRINGS from '../../../backend/app/strings.json';
import { App } from './app';
import { API, ApiService, errorText } from './api.service';
import { Analysis } from './models';
import { ResultView } from './components/result-view/result-view';
import { HttpErrorResponse } from '@angular/common/http';

const ANALYSIS: Analysis = {
  id: 'abc', field_name: 'Plot A', generated_at: '2026-12-24T10:00:00', report_url: '/api/results/abc/report.pdf',
  leaves: [{ name: 'l.png', status: 'diseased', diagnosis: 'Maize Common rust', crop: 'Maize', confidence: 91.5, top3: [{ name: 'Maize Common rust', pct: 91.5 }, { name: 'Maize healthy', pct: 4 }],
    damage_pct: 12, severity: 'Moderate', thumb_url: '/api/results/abc/leaf/0.png',
    advice: { name: 'Common rust', kind: 'Fungal', description: 'Rusty pustules.', symptoms: [], treatment: ['Spray fungicide'], prevention: ['Resistant hybrids'] } }],
  images: [{
    name: 'f.png',
    gaps: { gap_pct_of_field: 12.5, n_patches: 1, patches: [{ no: 1, location: 'bottom-left', area_pct: 12.5, priority: 'High' }] },
    health: { score: 71, grade: 'Good', mean_vari: 0.22, pct: { healthy: 60, stressed: 30, dying: 10 },
      zones: [{ no: 1, class: 'dying', location: 'top-right', area_pct: 10 }], thresholds: { healthy_min: 0.15, stressed_min: 0.05 } },
    urls: { original: '/api/results/abc/0/original.png', gaps: '/api/results/abc/0/gaps.png', health: '/api/results/abc/0/health.png' },
  }],
};

const DATASETS = {
  gap: { source: 'dataset', count: 2, groups: ['test', 'train'], folder: 'data/gap_dataset/images',
         items: [{ file: '1_train.png', label: '#1 | rice paddy', group: 'train' }, { file: '5_test.png', label: '#5 | maize', group: 'test' }] },
  leaf: { source: 'dataset', count: 1, groups: ['Corn leaf blight'], folder: 'data/leaf_dataset',
          items: [{ file: 'Corn_leaf_blight/a.jpg', label: 'Corn leaf blight (a)', group: 'Corn leaf blight' }] },
};

function setup() {
  TestBed.configureTestingModule({ imports: [App], providers: [provideHttpClient(), provideHttpClientTesting()] });
  const http = TestBed.inject(HttpTestingController);
  const fixture = TestBed.createComponent(App);
  http.expectOne(`${API}/api/strings`).flush(STRINGS);
  http.expectOne(`${API}/api/datasets`).flush(DATASETS);
  http.expectOne(`${API}/api/status`).flush({ status: 'ok', gap_model_loaded: true, leaf_model_loaded: true, leaf_model_error: '' });
  return { fixture, http, el: fixture.nativeElement as HTMLElement };
}

describe('App', () => {
  it('shows the heading and disables Analyse until a photo is added', async () => {
    const { fixture, el } = setup();
    await fixture.whenStable();
    expect(el.querySelector('h1')?.textContent).toContain('Find the bare patches');
    expect((el.querySelector('button.go') as HTMLButtonElement).disabled).toBe(true);
    expect(el.textContent).toContain('Analysis server ready');
  });

  it('adds images, caps them at six and lets you remove one', async () => {
    const { fixture } = setup();
    const app = fixture.componentInstance;
    const files = Array.from({ length: 8 }, (_, i) => new File(['x'], `${i}.png`, { type: 'image/png' }));
    URL.createObjectURL = () => 'blob:x'; URL.revokeObjectURL = () => {};
    app.add(files);
    expect(app.items().length).toBe(6);
    expect(app.error()).toContain('Only 6 images');
    app.remove(app.items()[0].id);
    expect(app.items().length).toBe(5);
  });

  it('saves a field boundary on the right photo', () => {
    const { fixture } = setup();
    const app = fixture.componentInstance;
    URL.createObjectURL = () => 'blob:x';
    app.add([new File(['x'], 'a.png', { type: 'image/png' })]);
    app.editingId.set(app.items()[0].id);
    app.saveBoundary([[0, 0], [1, 0], [1, 1]]);
    expect(app.items()[0].boundary?.length).toBe(3);
    expect(app.editingId()).toBeNull();
  });

  it('sends images, boundaries and field name to the API, then stores the result', () => {
    const { fixture, http } = setup();
    const app = fixture.componentInstance;
    URL.createObjectURL = () => 'blob:x';
    app.add([new File(['x'], 'a.png', { type: 'image/png' })]);
    app.addLeaves([new File(['x'], 'leaf.png', { type: 'image/png' })]);
    app.fieldName.set('Plot A');
    app.run();
    const req = http.expectOne(`${API}/api/analyze`);
    const fd = req.request.body as FormData;
    expect(fd.getAll('images').length).toBe(1);
    expect(fd.getAll('leaf_images').length).toBe(1);
    expect(fd.get('boundaries')).toBe('[null]');
    expect(fd.get('field_name')).toBe('Plot A');
    req.flush(ANALYSIS);
    expect(app.result()?.id).toBe('abc');
    expect(app.loading()).toBe(false);
  });

  it('shows a friendly message when the server is down', () => {
    const { fixture, http } = setup();
    const app = fixture.componentInstance;
    URL.createObjectURL = () => 'blob:x';
    app.add([new File(['x'], 'a.png', { type: 'image/png' })]);
    app.run();
    http.expectOne(`${API}/api/analyze`).error(new ProgressEvent('error'));
    expect(app.error()).toContain('Cannot reach the analysis server');
  });
});

describe('Dataset picker', () => {
  it('shows a picker button with the dataset size and loads ticked photos', async () => {
    const { fixture, http, el } = setup();
    URL.createObjectURL = () => 'blob:x';
    await fixture.whenStable();
    expect(el.textContent).toContain('Choose from the gap dataset');
    expect(el.textContent).toContain('2 photos');
    fixture.componentInstance.picker.set('gap');
    fixture.detectChanges();
    expect(el.querySelectorAll('cs-dataset-picker .tile').length).toBe(2);
    fixture.componentInstance.addFromDataset('gap', ['5_test.png']);
    const req = http.expectOne((r) => r.url === `${API}/api/datasets/gap/file` && r.params.get('name') === '5_test.png');
    req.flush(new Blob(['x'], { type: 'image/png' }));
    expect(fixture.componentInstance.items().map((i) => i.file.name)).toEqual(['5_test.png']);
    expect(fixture.componentInstance.picker()).toBeNull();
  });

  it('sends leaf dataset photos to the leaf list, using the file name only', () => {
    const { fixture, http } = setup();
    URL.createObjectURL = () => 'blob:x';
    fixture.componentInstance.addFromDataset('leaf', ['Corn_leaf_blight/a.jpg']);
    http.expectOne((r) => r.params.get('name') === 'Corn_leaf_blight/a.jpg').flush(new Blob(['x'], { type: 'image/jpeg' }));
    expect(fixture.componentInstance.leaves()[0].file.name).toBe('a.jpg');
  });

  it('filters the picker by split', async () => {
    const { fixture, el } = setup();
    await fixture.whenStable();
    fixture.componentInstance.picker.set('gap');
    fixture.detectChanges();
    const sel = el.querySelector('cs-dataset-picker select') as HTMLSelectElement;
    sel.value = 'test'; sel.dispatchEvent(new Event('change'));
    fixture.detectChanges();
    expect(el.querySelectorAll('cs-dataset-picker .tile').length).toBe(1);
  });
});

function mountResult(a: Analysis) {
  TestBed.configureTestingModule({ imports: [ResultView], providers: [provideHttpClient(), provideHttpClientTesting()] });
  const f = TestBed.createComponent(ResultView);
  TestBed.inject(HttpTestingController).expectOne(`${API}/api/strings`).flush(STRINGS);
  f.componentRef.setInput('analysis', a);
  return f;
}

describe('Leaf only', () => {
  it('lets you analyse with only a leaf photo', () => {
    const { fixture } = setup();
    const app = fixture.componentInstance;
    URL.createObjectURL = () => 'blob:x';
    expect(app.canRun()).toBe(false);
    app.addLeaves([new File(['x'], 'leaf.png', { type: 'image/png' })]);
    expect(app.canRun()).toBe(true);
  });

  it('renders results that have no drone images', async () => {
    const f = mountResult({ ...ANALYSIS, images: [] });
    await f.whenStable();
    expect((f.nativeElement as HTMLElement).textContent).toContain('Leaf diagnosis');
  });
});

describe('errorText', () => {
  it('uses the server message for 400 errors', () => {
    expect(errorText(new HttpErrorResponse({ status: 400, error: { detail: 'bad image' } }))).toBe('bad image');
  });
});

describe('ResultView', () => {
  it('renders the numbers and the report link', async () => {
    const f = mountResult(ANALYSIS);
    await f.whenStable();
    const el = f.nativeElement as HTMLElement;
    expect(el.textContent).toContain('12.5%');
    expect(el.textContent).toContain('Crop health: Good');
    expect(el.textContent).toContain('Maize Common rust');
    expect(el.textContent).toContain('What to do about Common rust');
    expect(el.querySelector('a.pdf')?.getAttribute('href')).toBe(`${API}/api/results/abc/report.pdf?lang=en`);
    expect(TestBed.inject(ApiService).abs('/x')).toBe(`${API}/x`);
  });
});


describe('Languages', () => {
  const TEXT = { te: { diagnosis: 'మొక్కజొన్న సాధారణ తుప్పు తెగులు', top3: ['x', 'y'], severity: 'మధ్యస్థం',
    advice: { name: 'సాధారణ తుప్పు తెగులు', kind: 'k', description: 'd', treatment: ['t1'], prevention: ['p1'] } } };

  it('switches the page to Telugu and Hindi and remembers the choice', async () => {
    const { fixture, el } = setup();
    await fixture.whenStable();
    expect(el.textContent).toContain('Add drone photos');
    const app = fixture.componentInstance;
    app.i18n.setLang('te');
    fixture.detectChanges();
    expect(el.textContent).toContain('డ్రోన్ ఫోటోలు పెట్టండి');
    expect(document.documentElement.lang).toBe('te');
    app.i18n.setLang('hi');
    fixture.detectChanges();
    expect(el.textContent).toContain('ड्रोन फोटो जोड़ें');
    expect(localStorage.getItem('cropscope.lang')).toBe('hi');
    app.i18n.setLang('en');
  });

  it('shows server words, the plain summary and the PDF language in the chosen language', async () => {
    const a: Analysis = { ...ANALYSIS, images: [{ ...ANALYSIS.images[0], summary: { en: 'English summary', te: 'తెలుగు సారాంశం' } }],
      leaves: [{ ...ANALYSIS.leaves[0], text: TEXT }] };
    const f = mountResult(a);
    await f.whenStable();
    const el = f.nativeElement as HTMLElement;
    expect(el.textContent).toContain('English summary');
    f.componentInstance.i18n.setLang('te');
    f.detectChanges();
    expect(el.textContent).toContain('తెలుగు సారాంశం');
    expect(el.textContent).toContain('కింద ఎడమ');                       // bottom-left
    expect(el.textContent).toContain('మొక్కజొన్న సాధారణ తుప్పు తెగులు');
    expect(el.querySelector('a.pdf')?.getAttribute('href')).toContain('?lang=te');
    f.componentInstance.i18n.setLang('en');
  });

  it('translates the error message when the language changes', async () => {
    const { fixture, http } = setup();
    URL.createObjectURL = () => 'blob:x';
    const app = fixture.componentInstance;
    app.add(Array.from({ length: 8 }, (_, i) => new File(['x'], `f${i}.png`, { type: 'image/png' })));
    expect(app.error()).toContain('Only 6 images');
    app.i18n.setLang('hi');
    expect(app.error()).toContain('6');
    expect(app.error()).not.toContain('Only');
    app.i18n.setLang('en');
    void http;
  });
});

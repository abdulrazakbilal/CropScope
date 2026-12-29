import { Component, computed, effect, inject, input, signal, untracked } from '@angular/core';
import { ApiService } from '../../api.service';
import { Analysis, LeafResult, LeafText } from '../../models';
import { I18n } from '../../i18n.service';

const CIRC = 2 * Math.PI * 52;

@Component({
  selector: 'cs-result-view',
  templateUrl: './result-view.html',
  styleUrl: './result-view.css',
})
export class ResultView {
  api = inject(ApiService);
  i18n = inject(I18n);
  t = (key: string, p?: Record<string, string | number>) => this.i18n.t(key, p);
  /** Server words (place names, priorities) in the chosen language; the server's own word if there is no translation. */
  w(prefix: string, v: string) { return this.i18n.tf(`${prefix}.${v}`, v); }
  leafText(l: LeafResult): LeafText {
    return l.text?.[this.i18n.lang()] ?? { diagnosis: l.diagnosis, top3: l.top3.map((x) => x.name), severity: l.severity, advice: l.advice };
  }
  summary = computed(() => (this.hasImages() ? this.current().summary?.[this.i18n.lang()] ?? '' : ''));
  analysis = input.required<Analysis>();
  index = signal(0);
  mode = signal<'gaps' | 'health'>('gaps');
  pos = signal(100);                       // compare slider: % of the picture showing the map (100 = all map)

  hasImages = computed(() => this.analysis().images.length > 0);
  current = computed(() => this.analysis().images[Math.min(this.index(), this.analysis().images.length - 1)]);
  thumb(u: string) { return this.api.abs(u); }
  overlayUrl = computed(() => (this.hasImages() ? this.api.abs(this.current().urls[this.mode()]) : ''));
  originalUrl = computed(() => (this.hasImages() ? this.api.abs(this.current().urls.original) : ''));
  reportUrl = computed(() => this.api.abs(this.analysis().report_url) + `?lang=${this.i18n.lang()}`);
  dash = computed(() => (this.hasImages() ? `${((this.current().health.score ?? 0) / 100) * CIRC} ${CIRC}` : ''));
  gradeClass = computed(() => (this.hasImages() ? (this.current().health.grade ?? 'none').toLowerCase() : 'none'));
  circ = CIRC;
  constructor() {   // a new analysis always starts on its first image
    effect(() => { this.analysis(); untracked(() => { this.index.set(0); this.pos.set(100); this.mode.set('gaps'); }); });
  }

  select(i: number) { this.index.set(i); this.pos.set(100); }
  setMode(m: 'gaps' | 'health') { this.mode.set(m); }
  slide(ev: Event) { this.pos.set(+(ev.target as HTMLInputElement).value); }
}

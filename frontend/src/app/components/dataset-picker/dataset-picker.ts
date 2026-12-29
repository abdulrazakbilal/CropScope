import { Component, ElementRef, computed, inject, input, output, signal } from '@angular/core';
import { useModal } from '../../modal';
import { I18n } from '../../i18n.service';
import { ApiService } from '../../api.service';
import { DatasetKind } from '../../models';

@Component({
  selector: 'cs-dataset-picker',
  templateUrl: './dataset-picker.html',
  styleUrl: './dataset-picker.css',
})
export class DatasetPicker {
  api = inject(ApiService);
  private i18n = inject(I18n);
  t = (key: string, p?: Record<string, string | number>) => this.i18n.t(key, p);
  private el = inject(ElementRef<HTMLElement>);
  constructor() { useModal(() => this.closed.emit(), () => this.el.nativeElement); }
  kind = input.required<'gap' | 'leaf'>();
  data = input.required<DatasetKind>();
  room = input(6);                       // how many more photos can be added
  picked = output<string[]>();
  closed = output<void>();

  group = signal('all');
  selected = signal<string[]>([]);
  shown = computed(() => this.data().items.filter((i) => this.group() === 'all' || i.group === this.group()));
  title = computed(() => this.i18n.t(this.kind() === 'gap' ? 'pk.gap' : 'pk.leaf'));

  thumb(name: string) { return this.api.datasetThumb(this.kind(), name); }

  toggle(name: string) {
    this.selected.update((s) => (s.includes(name) ? s.filter((n) => n !== name) : s.length < this.room() ? [...s, name] : s));
  }
  setGroup(ev: Event) { this.group.set((ev.target as HTMLSelectElement).value); }
  add() { this.picked.emit(this.selected()); }
}

import { Component, ElementRef, OnInit, inject, input, output, signal, computed } from '@angular/core';
import { Pt } from '../../models';
import { useModal } from '../../modal';
import { I18n } from '../../i18n.service';

@Component({
  selector: 'cs-boundary-editor',
  templateUrl: './boundary-editor.html',
  styleUrl: './boundary-editor.css',
})
export class BoundaryEditor implements OnInit {
  private el = inject(ElementRef<HTMLElement>);
  private i18n = inject(I18n);
  t = (key: string, p?: Record<string, string | number>) => this.i18n.t(key, p);
  constructor() { useModal(() => this.closed.emit(), () => this.el.nativeElement); }
  src = input.required<string>();
  initial = input<Pt[] | null>(null);
  saved = output<Pt[] | null>();
  closed = output<void>();
  pts = signal<Pt[]>([]);
  polygon = computed(() => this.pts().map((p) => p.join(',')).join(' '));

  ngOnInit() { this.pts.set([...(this.initial() ?? [])]); }

  add(ev: MouseEvent) {
    const r = (ev.currentTarget as HTMLElement).getBoundingClientRect();
    const x = Math.min(1, Math.max(0, (ev.clientX - r.left) / r.width));
    const y = Math.min(1, Math.max(0, (ev.clientY - r.top) / r.height));
    this.pts.update((p) => [...p, [+x.toFixed(4), +y.toFixed(4)] as Pt]);
  }
  undo() { this.pts.update((p) => p.slice(0, -1)); }
  clear() { this.pts.set([]); }
  save() { this.saved.emit(this.pts().length >= 3 ? this.pts() : null); }
}

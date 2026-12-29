import { Component, inject, input, output, signal } from '@angular/core';
import { I18n } from '../../i18n.service';
import { Item } from '../../models';

@Component({
  selector: 'cs-upload-panel',
  templateUrl: './upload-panel.html',
  styleUrl: './upload-panel.css',
})
export class UploadPanel {
  private i18n = inject(I18n);
  t = (key: string, p?: Record<string, string | number>) => this.i18n.t(key, p);
  items = input.required<Item[]>();
  max = input(6);
  kind = input<'drone' | 'leaf'>('drone');
  filesAdded = output<File[]>();
  removed = output<number>();
  editBoundary = output<number>();
  datasetCount = input(0);
  datasetSource = input<'dataset' | 'demo' | 'empty'>('empty');
  openDataset = output<void>();
  over = signal(false);

  pick(ev: Event) {
    const el = ev.target as HTMLInputElement;
    this.emit(Array.from(el.files ?? []));
    el.value = '';
  }

  drop(ev: DragEvent) {
    ev.preventDefault();
    this.over.set(false);
    this.emit(Array.from(ev.dataTransfer?.files ?? []));
  }

  private emit(files: File[]) {
    const imgs = files.filter((f) => f.type.startsWith('image/'));
    if (imgs.length) this.filesAdded.emit(imgs);
  }
}

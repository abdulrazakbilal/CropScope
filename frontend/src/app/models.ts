export type Pt = [number, number];

export interface Patch { no: number; location: string; area_pct: number; priority: 'High' | 'Medium' | 'Low'; }
export interface Zone { no: number; class: 'dying' | 'stressed'; location: string; area_pct: number; }
export interface Gaps { gap_pct_of_field: number; n_patches: number; patches: Patch[]; }
export interface Health {
  score: number | null; grade: 'Good' | 'Fair' | 'Poor' | null; mean_vari: number | null;
  pct: { healthy: number; stressed: number; dying: number }; zones: Zone[];
  thresholds: { healthy_min: number; stressed_min: number };
}
export interface ImageResult {
  name: string; gaps: Gaps; health: Health; summary?: Record<string, string>;
  urls: { original: string; gaps: string; health: string };
}
export interface Advice { name: string; kind: string; description: string; symptoms: string[]; treatment: string[]; prevention: string[]; }
export interface LeafResult {
  name: string; status: 'healthy' | 'diseased' | 'uncertain' | 'invalid'; diagnosis: string; crop: string; confidence: number;
  top3: { name: string; pct: number }[]; damage_pct: number | null; severity: 'Low' | 'Moderate' | 'High' | null;
  advice: Advice | null; thumb_url: string; text?: Record<string, LeafText>;
}
export interface LeafText {
  diagnosis: string; top3: string[]; severity: string | null;
  advice: { name: string; kind: string; description: string; treatment: string[]; prevention: string[] } | null;
}
export interface Analysis { id: string; field_name: string; generated_at: string; report_url: string; images: ImageResult[]; leaves: LeafResult[]; }

/** One photo the user added, waiting to be analysed. */
export interface Item { id: number; file: File; url: string; boundary: Pt[] | null; }

export interface DatasetItem { file: string; label: string; group: string; }
export interface DatasetKind { source: 'dataset' | 'demo' | 'empty'; count: number; groups: string[]; folder: string; items: DatasetItem[]; }
export interface Datasets { gap: DatasetKind; leaf: DatasetKind; }

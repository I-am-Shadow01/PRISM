export type Tier = 'A' | 'B' | 'C';
export type Mode = 'brief' | 'A' | 'B' | 'C' | 'delta' | 'all';

export interface Citation { url: string; publisher?: string; title: string }
export interface Alert {
  state?: 'active' | 'expired' | 'unknown' | 'scheduled' | 'inactive';
  messageType?: string; identifier?: string; expires?: string; checked?: string; areas?: string[];
}
export interface Revision { observed: string; title: string }
export interface Source {
  id: string; publisher: string; title: string; url: string; published?: string; datePrecision?: string;
  license?: string; licenseUrl?: string; summary?: string; citations?: Citation[]; alert?: Alert; revisions?: Revision[];
}
export interface PrismEvent {
  id: string; tier: Tier; title: string; published?: string; datePrecision?: string; fresh?: boolean;
  categories?: string[]; sources: Source[]; reason: string; uncertainty: string;
  related?: { id: string; title: string }[]; costSeconds?: number;
}
export interface SourceStatus {
  publisher: string; ok: boolean; empty?: boolean; count?: number; freshness?: string; freshWindowHours?: number;
  releaseCleared?: boolean; license?: string; checkAgeMinutes?: number | null; successRate?: number; lastPublished?: string;
}
export interface Feed { updated: string; sourceStatus: SourceStatus[]; events: PrismEvent[]; brief: PrismEvent[]; total: number }

declare global {
  interface Window { PRISM_STATIC?: boolean; PRISM_SNAPSHOT?: string | null }
}

export type Evidence = 'documented' | 'estimated' | 'illustrative';

export interface Source {
  id: string;
  title: string;
  institution: string;
  url: string;
  /** What this reference is used for. */
  supports: string;
}

export interface EventRecord {
  id: string;
  /** Elapsed seconds since 11:35 PM. */
  t: number;
  /** End of the interval, where the evidence only gives a range. */
  tEnd?: number;
  title: string;
  /** How the time is shown, e.g. "About 11:40 PM". */
  when: string;
  body: string;
  evidence: Evidence;
  /** What is uncertain, in plain words. */
  caveat?: string;
  sources: { id: string; supports: string }[];
  /** Named on the timeline rather than only ticked. */
  major?: boolean;
}

export const EVIDENCE_LABEL: Record<Evidence, string> = {
  documented: 'Documented',
  estimated: 'Estimated',
  illustrative: 'Illustrative',
};

export const EVIDENCE_MEANING: Record<Evidence, string> = {
  documented: 'Supported by a named source.',
  estimated: 'Timing or order pieced together from incomplete or conflicting evidence.',
  illustrative: 'A design choice that makes something visible, such as water levels inside the hull.',
};

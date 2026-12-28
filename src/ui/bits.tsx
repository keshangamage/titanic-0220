import { sourceById } from '../data/sources';
import { EVIDENCE_LABEL, EVIDENCE_MEANING, type Evidence, type EventRecord } from '../data/types';

export const Tag = ({ e }: { e: Evidence }) => (
  <span className={`ev ev--${e}`} title={EVIDENCE_MEANING[e]}>{EVIDENCE_LABEL[e]}</span>
);

export function SourceList({ items }: { items: EventRecord['sources'] }) {
  if (!items.length) return null;
  return (
    <ul className="srcs">
      {items.map(({ id, supports }) => {
        const s = sourceById(id);
        return (
          <li key={id + supports}>
            <a href={s.url} target="_blank" rel="noreferrer">{s.title}</a>
            <span>{s.institution}</span>
            <p>{supports}</p>
          </li>
        );
      })}
    </ul>
  );
}

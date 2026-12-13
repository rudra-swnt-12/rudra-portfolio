export function EvidenceBadge({ id, label }: { id: string; label: string }) {
  return <span className="cls" data-cls={id}>{label}</span>;
}

export function StatusBadge({ label, tone }: { label: string; tone: 'verified' | 'pending' | 'rejected' }) {
  return <span className={`status-badge ${tone}`}><i />{label}</span>;
}

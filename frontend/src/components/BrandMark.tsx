export function BrandMark({ compact = false }: { compact?: boolean }) {
  return <div className={`brand ${compact ? 'brand-compact' : ''}`}><div className="brand-mark">H</div><div><strong>Hackathon Portal</strong><span>KAHE · PARTICIPATION</span></div></div>;
}

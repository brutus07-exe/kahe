import { Plus, RefreshCw } from 'lucide-react';

type PageHeaderProps = {
  title: string;
  subtitle: string;
  actionLabel?: string;
  onAction?: () => void;
};

export function PageHeader({ title, subtitle, actionLabel, onAction }: PageHeaderProps) {
  const Icon = actionLabel === 'Refresh events' ? RefreshCw : Plus;
  return <div className="page-header"><div><div className="eyebrow">KAHE PARTICIPATION SYSTEM</div><h1>{title}</h1><p>{subtitle}</p></div>{actionLabel && <button className="button-primary" onClick={onAction}><Icon size={16}/>{actionLabel}</button>}</div>;
}

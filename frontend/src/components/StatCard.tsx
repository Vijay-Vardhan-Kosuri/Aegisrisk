import React from 'react'

interface StatCardProps {
  label: string
  value: string | number
  subtext?: string
  tone?: 'default' | 'positive' | 'warning' | 'danger'
}

export const StatCard: React.FC<StatCardProps> = ({
  label,
  value,
  subtext,
  tone = 'default',
}) => {
  const valueTone =
    tone === 'positive'
      ? 'text-emerald-700'
      : tone === 'warning'
      ? 'text-amber-700'
      : tone === 'danger'
      ? 'text-rose-700'
      : 'text-slate-900'

  return (
    <div className="bank-card p-4">
      <div className="text-xs font-medium uppercase tracking-wide text-slate-500">
        {label}
      </div>
      <div className={`mt-1.5 text-2xl font-semibold tabular-nums ${valueTone}`}>
        {value}
      </div>
      {subtext && <div className="mt-1 text-xs text-slate-500">{subtext}</div>}
    </div>
  )
}

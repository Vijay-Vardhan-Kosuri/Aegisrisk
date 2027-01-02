export function formatCurrency(value: number | string | null | undefined): string {
  const num = Number(value ?? 0)
  if (Number.isNaN(num)) return '₹0'
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(num)
}

export function formatPercent(value: number | string | null | undefined): string {
  const num = Number(value ?? 0)
  if (Number.isNaN(num)) return '0.00%'
  return `${num.toFixed(2)}%`
}

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return '—'
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  return d.toLocaleDateString('en-IN', {
    year: 'numeric',
    month: 'short',
    day: '2-digit',
  })
}

export function getStatusBadgeClass(status: string): string {
  const s = status.toLowerCase()
  if (
    s.includes('approved') ||
    s.includes('disbursed') ||
    s.includes('low risk') ||
    s.includes('resolved') ||
    s === 'paid' ||
    s === 'active' ||
    s === 'healthy'
  ) {
    return 'bg-emerald-50 text-emerald-800 border-emerald-200'
  }
  if (
    s.includes('rejected') ||
    s.includes('very high') ||
    s.includes('critical') ||
    s.includes('confirmed') ||
    s === 'missed' ||
    s.includes('severe')
  ) {
    return 'bg-rose-50 text-rose-800 border-rose-200'
  }
  if (
    s.includes('high') ||
    s.includes('escalated') ||
    s.includes('overdue') ||
    s.includes('documents required')
  ) {
    return 'bg-amber-50 text-amber-800 border-amber-200'
  }
  if (
    s.includes('under review') ||
    s.includes('risk assessment') ||
    s.includes('under investigation') ||
    s.includes('submitted') ||
    s.includes('moderate')
  ) {
    return 'bg-blue-50 text-blue-800 border-blue-200'
  }
  return 'bg-slate-100 text-slate-700 border-slate-200'
}

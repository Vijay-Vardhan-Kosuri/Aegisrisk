import React from 'react'
import { getStatusBadgeClass } from '../utils/formatters'

interface StatusBadgeProps {
  status: string
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status }) => {
  return (
    <span
      className={`inline-flex items-center rounded border px-2 py-0.5 text-xs font-medium whitespace-nowrap ${getStatusBadgeClass(
        status
      )}`}
    >
      {status}
    </span>
  )
}

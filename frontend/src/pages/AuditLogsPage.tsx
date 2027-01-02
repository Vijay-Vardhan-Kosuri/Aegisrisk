import React, { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api } from '../services/api'
import { StatusBadge } from '../components/StatusBadge'
import { Pagination } from '../components/Pagination'
import type { AuditLogItem, PaginatedResponse } from '../types'

export const AuditLogsPage: React.FC = () => {
  const [page, setPage] = useState(1)
  const [actionFilter, setActionFilter] = useState('')
  const [resourceFilter, setResourceFilter] = useState('')

  const { data, isLoading } = useQuery({
    queryKey: ['audit-logs', page, actionFilter, resourceFilter],
    queryFn: async () => {
      const params: Record<string, string | number> = { page, page_size: 20 }
      if (actionFilter) params.action = actionFilter
      if (resourceFilter) params.resource_type = resourceFilter
      return (await api.get<PaginatedResponse<AuditLogItem>>('/audit-logs', { params })).data
    },
  })

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Compliance Audit Trail</h1>
        <p className="text-xs text-slate-500">
          Append-only immutable log of authentication, authorization, lending decisions, risk assessments, and configuration changes.
        </p>
      </div>

      <div className="bank-card p-3.5 flex flex-wrap gap-3">
        <input
          type="text"
          placeholder="Filter by action (e.g. LOGIN, LOAN)..."
          value={actionFilter}
          onChange={(e) => {
            setActionFilter(e.target.value)
            setPage(1)
          }}
          className="bank-input sm:max-w-xs"
        />
        <input
          type="text"
          placeholder="Resource type (e.g. loan_application)..."
          value={resourceFilter}
          onChange={(e) => {
            setResourceFilter(e.target.value)
            setPage(1)
          }}
          className="bank-input sm:max-w-xs"
        />
      </div>

      <div className="bank-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
              <tr>
                <th className="px-4 py-2.5 font-medium">Event ID</th>
                <th className="px-4 py-2.5 font-medium">Timestamp</th>
                <th className="px-4 py-2.5 font-medium">User</th>
                <th className="px-4 py-2.5 font-medium">Action</th>
                <th className="px-4 py-2.5 font-medium">Resource</th>
                <th className="px-4 py-2.5 font-medium">Status</th>
                <th className="px-4 py-2.5 font-medium">Correlation ID</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {isLoading ? (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-slate-500">
                    Loading audit logs...
                  </td>
                </tr>
              ) : (
                data?.items.map((log) => (
                  <tr key={log.id} className="hover:bg-slate-50">
                    <td className="px-4 py-2.5 font-mono text-[11px]">{log.event_id}</td>
                    <td className="px-4 py-2.5 text-slate-600 whitespace-nowrap">
                      {new Date(log.timestamp).toLocaleString('en-IN')}
                    </td>
                    <td className="px-4 py-2.5 font-medium">{log.username || 'system'}</td>
                    <td className="px-4 py-2.5 font-semibold text-slate-800">{log.action}</td>
                    <td className="px-4 py-2.5 text-slate-600">
                      {log.resource_type} {log.resource_id ? `#${log.resource_id}` : ''}
                    </td>
                    <td className="px-4 py-2.5"><StatusBadge status={log.status} /></td>
                    <td className="px-4 py-2.5 font-mono text-[11px] text-slate-500">
                      {log.correlation_id || '—'}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
        {data && (
          <Pagination
            page={data.page}
            totalPages={data.total_pages}
            total={data.total}
            onPageChange={setPage}
          />
        )}
      </div>
    </div>
  )
}
// PR 103: Implement centralized application audit logging

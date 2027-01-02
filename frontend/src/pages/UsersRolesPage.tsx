import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { UserPlus } from 'lucide-react'
import { api, extractErrorMessage } from '../services/api'
import { useAuth } from '../contexts/AuthContext'
import { useToast } from '../contexts/ToastContext'
import { StatusBadge } from '../components/StatusBadge'
import { Modal } from '../components/Modal'
import type { Branch, PaginatedResponse, Role, UserProfile } from '../types'

export const UsersRolesPage: React.FC = () => {
  const { hasPermission } = useAuth()
  const { showToast } = useToast()
  const queryClient = useQueryClient()

  const [createOpen, setCreateOpen] = useState(false)
  const [username, setUsername] = useState('')
  const [email, setEmail] = useState('')
  const [fullName, setFullName] = useState('')
  const [password, setPassword] = useState('BankRisk@2026')
  const [branchId, setBranchId] = useState('')
  const [roleName, setRoleName] = useState('Loan Officer')

  const { data: usersData } = useQuery({
    queryKey: ['users'],
    queryFn: async () =>
      (await api.get<PaginatedResponse<UserProfile>>('/users', { params: { page: 1, page_size: 50 } })).data,
  })

  const { data: roles = [] } = useQuery({
    queryKey: ['roles'],
    enabled: hasPermission('roles:read'),
    queryFn: async () => (await api.get<Role[]>('/roles')).data,
  })

  const { data: branches = [] } = useQuery({
    queryKey: ['branches'],
    queryFn: async () => (await api.get<Branch[]>('/branches')).data,
  })

  const createMutation = useMutation({
    mutationFn: async () => {
      await api.post('/users', {
        username,
        email,
        full_name: fullName,
        password,
        branch_id: branchId ? Number(branchId) : null,
        role_names: [roleName],
      })
    },
    onSuccess: () => {
      showToast('User created successfully', 'success')
      setCreateOpen(false)
      setUsername('')
      setEmail('')
      setFullName('')
      void queryClient.invalidateQueries({ queryKey: ['users'] })
    },
    onError: (err) => showToast(extractErrorMessage(err), 'error'),
  })

  const toggleActiveMutation = useMutation({
    mutationFn: async ({ id, is_active }: { id: number; is_active: boolean }) => {
      await api.patch(`/users/${id}`, { is_active })
    },
    onSuccess: () => {
      showToast('User status updated', 'success')
      void queryClient.invalidateQueries({ queryKey: ['users'] })
    },
    onError: (err) => showToast(extractErrorMessage(err), 'error'),
  })

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Users & Role-Based Access Control</h1>
          <p className="text-xs text-slate-500">
            Manage platform users, branch assignments, roles, and granular permissions.
          </p>
        </div>
        {hasPermission('users:create') && (
          <button
            type="button"
            onClick={() => setCreateOpen(true)}
            className="bank-btn-primary text-xs"
          >
            <UserPlus className="h-4 w-4" />
            Create User
          </button>
        )}
      </div>

      <div className="bank-card overflow-hidden">
        <div className="border-b border-slate-200 px-4 py-3">
          <h2 className="text-sm font-semibold text-slate-800">User Accounts</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
              <tr>
                <th className="px-4 py-2.5 font-medium">Username</th>
                <th className="px-4 py-2.5 font-medium">Full Name</th>
                <th className="px-4 py-2.5 font-medium">Roles</th>
                <th className="px-4 py-2.5 font-medium">Branch</th>
                <th className="px-4 py-2.5 font-medium">Status</th>
                <th className="px-4 py-2.5 font-medium text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {usersData?.items.map((u) => (
                <tr key={u.id} className="hover:bg-slate-50">
                  <td className="px-4 py-2.5 font-medium text-slate-900">{u.username}</td>
                  <td className="px-4 py-2.5">
                    <div>{u.full_name}</div>
                    <div className="text-[11px] text-slate-500">{u.email}</div>
                  </td>
                  <td className="px-4 py-2.5">{u.roles.join(', ')}</td>
                  <td className="px-4 py-2.5 text-slate-600">{u.branch_name || 'Global'}</td>
                  <td className="px-4 py-2.5">
                    <StatusBadge status={u.is_active ? 'Active' : 'Inactive'} />
                  </td>
                  <td className="px-4 py-2.5 text-right">
                    {hasPermission('users:update') && !u.is_superuser && (
                      <button
                        type="button"
                        onClick={() =>
                          toggleActiveMutation.mutate({ id: u.id, is_active: !u.is_active })
                        }
                        className="bank-btn-secondary px-2.5 py-1 text-xs"
                      >
                        {u.is_active ? 'Deactivate' : 'Activate'}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {roles.length > 0 && (
        <div className="bank-card overflow-hidden">
          <div className="border-b border-slate-200 px-4 py-3">
            <h2 className="text-sm font-semibold text-slate-800">Role Permission Matrix</h2>
          </div>
          <div className="divide-y divide-slate-100">
            {roles.map((r) => (
              <div key={r.id} className="p-4 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-slate-900">{r.name}</span>
                  <span className="text-slate-500">{r.permissions.length} permissions</span>
                </div>
                <p className="mt-1 text-slate-600">{r.description}</p>
                <div className="mt-2 flex flex-wrap gap-1">
                  {r.permissions.slice(0, 14).map((p) => (
                    <span
                      key={p}
                      className="rounded bg-slate-100 px-1.5 py-0.5 text-[11px] text-slate-700"
                    >
                      {p}
                    </span>
                  ))}
                  {r.permissions.length > 14 && (
                    <span className="text-[11px] text-slate-500 px-1.5 py-0.5">
                      +{r.permissions.length - 14} more
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <Modal
        isOpen={createOpen}
        onClose={() => setCreateOpen(false)}
        title="Create Platform User"
        maxWidthClass="max-w-md"
      >
        <div className="space-y-3 text-xs">
          <div>
            <label className="block font-medium text-slate-700 mb-1">Username</label>
            <input value={username} onChange={(e) => setUsername(e.target.value)} className="bank-input" />
          </div>
          <div>
            <label className="block font-medium text-slate-700 mb-1">Full Name</label>
            <input value={fullName} onChange={(e) => setFullName(e.target.value)} className="bank-input" />
          </div>
          <div>
            <label className="block font-medium text-slate-700 mb-1">Email</label>
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} className="bank-input" />
          </div>
          <div>
            <label className="block font-medium text-slate-700 mb-1">Initial Password</label>
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} className="bank-input" />
          </div>
          <div>
            <label className="block font-medium text-slate-700 mb-1">Role</label>
            <select value={roleName} onChange={(e) => setRoleName(e.target.value)} className="bank-input">
              {roles.map((r) => (
                <option key={r.id} value={r.name}>{r.name}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block font-medium text-slate-700 mb-1">Branch</label>
            <select value={branchId} onChange={(e) => setBranchId(e.target.value)} className="bank-input">
              <option value="">Global / Unassigned</option>
              {branches.map((b) => (
                <option key={b.id} value={b.id}>{b.name}</option>
              ))}
            </select>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setCreateOpen(false)} className="bank-btn-secondary">
              Cancel
            </button>
            <button
              type="button"
              onClick={() => createMutation.mutate()}
              disabled={createMutation.isPending}
              className="bank-btn-primary"
            >
              Create User
            </button>
          </div>
        </div>
      </Modal>
    </div>
  )
}

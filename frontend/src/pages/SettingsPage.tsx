import React, { useEffect, useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Save } from 'lucide-react'
import { api, extractErrorMessage } from '../services/api'
import { useAuth } from '../contexts/AuthContext'
import { useToast } from '../contexts/ToastContext'

interface SettingRecord {
  id: number
  key: string
  category: string
  value_json: Record<string, number>
  description?: string | null
}

export const SettingsPage: React.FC = () => {
  const { hasPermission } = useAuth()
  const { showToast } = useToast()
  const queryClient = useQueryClient()

  const { data: settings = [] } = useQuery({
    queryKey: ['system-settings'],
    queryFn: async () => (await api.get<SettingRecord[]>('/settings')).data,
  })

  const [riskJson, setRiskJson] = useState('')
  const [fraudJson, setFraudJson] = useState('')

  useEffect(() => {
    const risk = settings.find((s) => s.key === 'risk_thresholds')
    const fraud = settings.find((s) => s.key === 'fraud_rules')
    if (risk) setRiskJson(JSON.stringify(risk.value_json, null, 2))
    if (fraud) setFraudJson(JSON.stringify(fraud.value_json, null, 2))
  }, [settings])

  const saveMutation = useMutation({
    mutationFn: async ({ key, raw }: { key: string; raw: string }) => {
      const parsed = JSON.parse(raw)
      await api.put(`/settings/${key}`, { value_json: parsed })
    },
    onSuccess: () => {
      showToast('System configuration saved', 'success')
      void queryClient.invalidateQueries({ queryKey: ['system-settings'] })
    },
    onError: (err) => showToast(extractErrorMessage(err), 'error'),
  })

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">System & Risk Threshold Settings</h1>
        <p className="text-xs text-slate-500">
          Configure credit risk scoring thresholds and fraud detection rule parameters.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="bank-card p-4 space-y-3">
          <h2 className="text-sm font-semibold text-slate-800">Credit Risk Thresholds</h2>
          <textarea
            rows={10}
            value={riskJson}
            onChange={(e) => setRiskJson(e.target.value)}
            disabled={!hasPermission('settings:manage')}
            className="bank-input font-mono text-xs"
          />
          {hasPermission('settings:manage') && (
            <button
              type="button"
              onClick={() => saveMutation.mutate({ key: 'risk_thresholds', raw: riskJson })}
              className="bank-btn-primary text-xs"
            >
              <Save className="h-3.5 w-3.5" />
              Save Risk Thresholds
            </button>
          )}
        </div>

        <div className="bank-card p-4 space-y-3">
          <h2 className="text-sm font-semibold text-slate-800">Fraud Detection Rules</h2>
          <textarea
            rows={10}
            value={fraudJson}
            onChange={(e) => setFraudJson(e.target.value)}
            disabled={!hasPermission('settings:manage')}
            className="bank-input font-mono text-xs"
          />
          {hasPermission('settings:manage') && (
            <button
              type="button"
              onClick={() => saveMutation.mutate({ key: 'fraud_rules', raw: fraudJson })}
              className="bank-btn-primary text-xs"
            >
              <Save className="h-3.5 w-3.5" />
              Save Fraud Rules
            </button>
          )}
        </div>
      </div>
    </div>
  )
}

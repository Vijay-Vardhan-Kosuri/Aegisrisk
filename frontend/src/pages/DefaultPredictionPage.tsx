import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { BrainCircuit, Play, CheckCircle2 } from 'lucide-react'
import { api, extractErrorMessage } from '../services/api'
import { useAuth } from '../contexts/AuthContext'
import { useToast } from '../contexts/ToastContext'
import { StatusBadge } from '../components/StatusBadge'
import { formatDate, formatPercent } from '../utils/formatters'
import type {
  DefaultPrediction,
  LoanApplication,
  MLModel,
  PaginatedResponse,
} from '../types'

export const DefaultPredictionPage: React.FC = () => {
  const { hasPermission } = useAuth()
  const { showToast } = useToast()
  const queryClient = useQueryClient()

  const [selectedAppId, setSelectedAppId] = useState('')
  const [algorithm, setAlgorithm] = useState('random_forest')
  const [latestPrediction, setLatestPrediction] = useState<DefaultPrediction | null>(null)

  const { data: appsData } = useQuery({
    queryKey: ['apps-for-ml'],
    queryFn: async () =>
      (await api.get<PaginatedResponse<LoanApplication>>('/loan-applications', { params: { page: 1, page_size: 100 } })).data,
  })

  const { data: predictions = [] } = useQuery({
    queryKey: ['default-predictions'],
    queryFn: async () => (await api.get<DefaultPrediction[]>('/default-prediction')).data,
  })

  const { data: models = [] } = useQuery({
    queryKey: ['ml-models'],
    queryFn: async () => (await api.get<MLModel[]>('/ml-models')).data,
  })

  const predictMutation = useMutation({
    mutationFn: async () => {
      return (
        await api.post<DefaultPrediction>('/default-prediction/predict', {
          application_id: Number(selectedAppId),
        })
      ).data
    },
    onSuccess: (pred) => {
      showToast('Default probability prediction generated', 'success')
      setLatestPrediction(pred)
      void queryClient.invalidateQueries({ queryKey: ['default-predictions'] })
    },
    onError: (err) => showToast(extractErrorMessage(err), 'error'),
  })

  const trainMutation = useMutation({
    mutationFn: async () => {
      return (
        await api.post<MLModel>('/ml-models/train', {
          algorithm,
          tune_hyperparameters: true,
          activate_on_completion: true,
        })
      ).data
    },
    onSuccess: (m) => {
      showToast(`Trained and activated model ${m.version}`, 'success')
      void queryClient.invalidateQueries({ queryKey: ['ml-models'] })
    },
    onError: (err) => showToast(extractErrorMessage(err), 'error'),
  })

  const activateMutation = useMutation({
    mutationFn: async (modelId: number) => {
      await api.post(`/ml-models/${modelId}/activate`)
    },
    onSuccess: () => {
      showToast('Model version activated', 'success')
      void queryClient.invalidateQueries({ queryKey: ['ml-models'] })
    },
    onError: (err) => showToast(extractErrorMessage(err), 'error'),
  })

  const activePrediction = latestPrediction || predictions[0] || null

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">
          ML Loan Default Prediction & Model Registry
        </h1>
        <p className="text-xs text-slate-500">
          Trained Scikit-learn classification models estimating borrower default probability. Predictions are advisory and never auto-approve loans.
        </p>
      </div>

      {/* Inference & Training Controls */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {hasPermission('default_prediction:predict') && (
          <div className="bank-card p-4 space-y-3">
            <h2 className="text-sm font-semibold text-slate-800">
              Generate Default Prediction
            </h2>
            <div className="flex flex-col sm:flex-row gap-2">
              <select
                value={selectedAppId}
                onChange={(e) => setSelectedAppId(e.target.value)}
                className="bank-input flex-1"
              >
                <option value="">Select loan application...</option>
                {appsData?.items.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.application_number} — {a.applicant_name}
                  </option>
                ))}
              </select>
              <button
                type="button"
                disabled={!selectedAppId || predictMutation.isPending}
                onClick={() => predictMutation.mutate()}
                className="bank-btn-primary text-xs"
              >
                <BrainCircuit className="h-4 w-4" />
                {predictMutation.isPending ? 'Predicting...' : 'Predict Default'}
              </button>
            </div>
          </div>
        )}

        {hasPermission('ml_models:train') && (
          <div className="bank-card p-4 space-y-3">
            <h2 className="text-sm font-semibold text-slate-800">
              Train & Evaluate New Model Version
            </h2>
            <div className="flex flex-col sm:flex-row gap-2">
              <select
                value={algorithm}
                onChange={(e) => setAlgorithm(e.target.value)}
                className="bank-input flex-1"
              >
                <option value="random_forest">Random Forest Classifier</option>
                <option value="gradient_boosting">Gradient Boosting Classifier</option>
                <option value="logistic_regression">Logistic Regression</option>
                <option value="decision_tree">Decision Tree Classifier</option>
              </select>
              <button
                type="button"
                disabled={trainMutation.isPending}
                onClick={() => trainMutation.mutate()}
                className="bank-btn-secondary text-xs"
              >
                <Play className="h-4 w-4" />
                {trainMutation.isPending ? 'Training...' : 'Train Model'}
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Latest Prediction Explanation */}
      {activePrediction && (
        <div className="bank-card p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-3">
            <div>
              <h2 className="text-sm font-semibold text-slate-900">
                Prediction Result — Application #{activePrediction.application_id}
              </h2>
              <p className="text-xs text-slate-500">
                Model {activePrediction.model_version} • {formatDate(activePrediction.predicted_at)}
              </p>
            </div>
            <div className="flex items-center gap-3">
              <div className="text-right">
                <div className="text-xs text-slate-500">Default Probability</div>
                <div className="text-xl font-bold tabular-nums text-slate-900">
                  {formatPercent(activePrediction.default_probability * 100)}
                </div>
              </div>
              <StatusBadge status={activePrediction.predicted_category} />
            </div>
          </div>

          <div className="rounded bg-amber-50 border border-amber-200 px-3 py-2 text-xs text-amber-900">
            {activePrediction.disclaimer}
          </div>

          <div>
            <h3 className="text-xs font-semibold text-slate-700 mb-2">
              Top Contributing Risk Features
            </h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2">
              {activePrediction.top_contributing_features.map((f, idx) => (
                <div
                  key={idx}
                  className="flex items-center justify-between rounded border border-slate-200 bg-slate-50 px-3 py-2 text-xs"
                >
                  <div>
                    <div className="font-medium text-slate-800">{f.feature}</div>
                    <div className="text-[11px] text-slate-500">
                      Value: {String(f.applicant_value)}
                    </div>
                  </div>
                  <div className="font-semibold tabular-nums text-slate-700">
                    {(f.importance * 100).toFixed(1)}%
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Registered Models */}
      <div className="bank-card overflow-hidden">
        <div className="border-b border-slate-200 px-4 py-3">
          <h2 className="text-sm font-semibold text-slate-800">
            Registered ML Model Versions & Validation Metrics
          </h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
              <tr>
                <th className="px-4 py-2.5 font-medium">Version</th>
                <th className="px-4 py-2.5 font-medium">Algorithm</th>
                <th className="px-4 py-2.5 font-medium">Accuracy</th>
                <th className="px-4 py-2.5 font-medium">Precision / Recall</th>
                <th className="px-4 py-2.5 font-medium">ROC-AUC</th>
                <th className="px-4 py-2.5 font-medium">Status</th>
                <th className="px-4 py-2.5 font-medium text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {models.map((m) => {
                const metric = m.metrics[0]
                return (
                  <tr key={m.id} className="hover:bg-slate-50">
                    <td className="px-4 py-2.5 font-medium text-slate-900">{m.version}</td>
                    <td className="px-4 py-2.5 text-slate-700">{m.algorithm}</td>
                    <td className="px-4 py-2.5 tabular-nums">
                      {metric ? formatPercent(metric.accuracy * 100) : '—'}
                    </td>
                    <td className="px-4 py-2.5 tabular-nums">
                      {metric
                        ? `${formatPercent(metric.precision * 100)} / ${formatPercent(
                            metric.recall * 100
                          )}`
                        : '—'}
                    </td>
                    <td className="px-4 py-2.5 tabular-nums font-semibold">
                      {metric ? metric.roc_auc.toFixed(3) : '—'}
                    </td>
                    <td className="px-4 py-2.5">
                      <StatusBadge status={m.is_active ? 'Active' : m.status} />
                    </td>
                    <td className="px-4 py-2.5 text-right">
                      {!m.is_active && hasPermission('ml_models:manage') && (
                        <button
                          type="button"
                          onClick={() => activateMutation.mutate(m.id)}
                          className="bank-btn-secondary px-2.5 py-1 text-xs"
                        >
                          <CheckCircle2 className="h-3.5 w-3.5" />
                          Activate
                        </button>
                      )}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

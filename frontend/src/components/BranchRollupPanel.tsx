/**
 * @file        BranchRollupPanel.tsx
 * @project     PrathamOne Academy Coaching Institute Management System
 * @module      frontend.components
 *
 * @author      Jawahar R. Mallah
 * @organization Smritisys & AITDL Networks
 * @client      Prashant Academy Coaching Institute
 * @copyright   Copyright (c) 2026 PrathamOne EduOS
 * @license     Proprietary
 *
 * @version     1.0.0
 * @created     2026-12-03
 * @updated     2026-12-03
 *
 * @description Zero-PII Multi-Branch Director Cloud Rollup panel displaying network KPIs, local digest sync, JSON export, and satellite digest import.
 */

import React, { useEffect, useRef, useState } from 'react'
import {
  Building2, RefreshCw, Download, Upload, CheckCircle2, Clock, AlertCircle,
  Cloud, Send, Settings2, Lock
} from 'lucide-react'
import { institutionsApi } from '../api/endpoints'
import type { BranchRollupResponse, BranchRollupSyncConfig } from '../types'
import toast from 'react-hot-toast'

interface BranchRollupPanelProps {
  institutionId: number
}

function formatInr(amount: number): string {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(amount || 0)
}

export default function BranchRollupPanel({ institutionId }: BranchRollupPanelProps) {
  const [rollup, setRollup] = useState<BranchRollupResponse | null>(null)
  const [hubConfig, setHubConfig] = useState<BranchRollupSyncConfig | null>(null)
  const [loading, setLoading] = useState(true)
  const [syncing, setSyncing] = useState(false)
  const [importing, setImporting] = useState(false)
  const [pushingHub, setPushingHub] = useState(false)
  const [savingHub, setSavingHub] = useState(false)
  const [showHubSettings, setShowHubSettings] = useState(false)
  const [hubUrl, setHubUrl] = useState('')
  const [hubSecret, setHubSecret] = useState('')
  const [autoSyncEnabled, setAutoSyncEnabled] = useState(false)
  const [syncIntervalHours, setSyncIntervalHours] = useState(6)
  const fileInputRef = useRef<HTMLInputElement | null>(null)

  const loadRollup = async () => {
    try {
      setLoading(true)
      const [res, cfgRes] = await Promise.all([
        institutionsApi.getBranchRollup(institutionId),
        institutionsApi.getBranchRollupConfig
          ? institutionsApi.getBranchRollupConfig(institutionId).catch(() => null)
          : Promise.resolve(null),
      ])
      setRollup(res.data)
      if (cfgRes?.data) {
        setHubConfig(cfgRes.data)
        setHubUrl(cfgRes.data.hub_url || '')
        setAutoSyncEnabled(Boolean(cfgRes.data.auto_sync_enabled))
        setSyncIntervalHours(cfgRes.data.sync_interval_hours || 6)
      }
    } catch {
      setRollup(null)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (institutionId > 0) {
      loadRollup()
    }
  }, [institutionId])

  const handleSyncLocal = async () => {
    try {
      setSyncing(true)
      await institutionsApi.syncLocalBranchDigest(institutionId)
      toast.success('Branch KPI digest computed and saved cleanly.')
      await loadRollup()
    } catch {
      toast.error('Failed to sync local branch digest.')
    } finally {
      setSyncing(false)
    }
  }

  const handleExportDigest = () => {
    if (!rollup?.local_digest) return
    const payload = JSON.stringify(rollup.local_digest, null, 2)
    const blob = new Blob([payload], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `branch-digest-${rollup.local_digest.branch_code}.json`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)
    toast.success('Zero-PII Branch KPI digest JSON downloaded for Director rollup.')
  }

  const handleImportDigest = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (!file) return
    try {
      setImporting(true)
      const rawText = await file.text()
      const parsed = JSON.parse(rawText)
      await institutionsApi.ingestBranchDigest(institutionId, parsed)
      toast.success(`Imported branch digest for ${parsed.branch_code || 'center'}.`)
      await loadRollup()
    } catch {
      toast.error('Invalid branch digest JSON payload.')
    } finally {
      setImporting(false)
    }
  }

  const handleSaveHubConfig = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      setSavingHub(true)
      const payload: {
        hub_url: string
        auto_sync_enabled: boolean
        sync_interval_hours: number
        hub_sync_secret?: string
      } = {
        hub_url: hubUrl.trim(),
        auto_sync_enabled: autoSyncEnabled,
        sync_interval_hours: syncIntervalHours,
      }
      if (hubSecret.trim()) {
        payload.hub_sync_secret = hubSecret.trim()
      }
      const res = await institutionsApi.updateBranchRollupConfig(institutionId, payload)
      setHubConfig(res.data)
      setHubSecret('')
      toast.success('Director Cloud Hub auto-sync settings saved.')
    } catch (err: any) {
      toast.error(err?.response?.data?.detail || 'Failed to save Director Hub settings.')
    } finally {
      setSavingHub(false)
    }
  }

  const handlePushToHubNow = async () => {
    try {
      setPushingHub(true)
      const res = await institutionsApi.pushBranchDigestToHub(institutionId)
      toast.success(`Live Zero-PII KPI digest pushed (${res.data.branch_code}).`)
      await loadRollup()
    } catch (err: any) {
      toast.error(err?.response?.data?.detail || 'Failed to push KPI digest to Director Hub.')
    } finally {
      setPushingHub(false)
    }
  }

  const summary = rollup?.summary

  return (
    <div
      data-testid="branch-rollup-panel"
      className="bg-white border border-gray-200 rounded-xl p-5 shadow-2xs space-y-4 max-w-3xl"
    >
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-gray-100 pb-3">
        <div>
          <h3 className="text-sm font-bold text-gray-900 flex items-center gap-2">
            <Building2 className="w-4 h-4 text-primary-600" />
            <span>Multi-Branch Director Rollup (Zero-PII Digest)</span>
          </h3>
          <p className="text-[11px] text-gray-500 mt-0.5">
            Consolidated student, collection, dues, and attendance KPIs across campuses without transferring student records.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={handleSyncLocal}
            disabled={syncing || loading}
            className="inline-flex items-center gap-1 rounded-lg bg-slate-900 px-2.5 py-1.5 text-[11px] font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${syncing ? 'animate-spin' : ''}`} />
            <span>{syncing ? 'Syncing...' : 'Sync This Branch'}</span>
          </button>
          <button
            type="button"
            onClick={handleExportDigest}
            disabled={!rollup?.local_digest}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-[11px] font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
          >
            <Download className="w-3.5 h-3.5" />
            <span>Export JSON</span>
          </button>
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            disabled={importing}
            className="inline-flex items-center gap-1 rounded-lg border border-indigo-200 bg-indigo-50 px-2.5 py-1.5 text-[11px] font-semibold text-indigo-800 hover:bg-indigo-100 disabled:opacity-50"
          >
            <Upload className="w-3.5 h-3.5" />
            <span>{importing ? 'Importing...' : 'Import Branch JSON'}</span>
          </button>
          <button
            type="button"
            onClick={() => setShowHubSettings((prev) => !prev)}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-[11px] font-semibold text-slate-700 hover:bg-slate-50"
          >
            <Settings2 className="w-3.5 h-3.5 text-primary-600" />
            <span>Hub Auto-Sync</span>
            {hubConfig?.auto_sync_enabled && (
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" title="Scheduled Hub Sync Active" />
            )}
          </button>
          {hubConfig?.hub_url && (
            <button
              type="button"
              onClick={handlePushToHubNow}
              disabled={pushingHub}
              className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-2.5 py-1.5 text-[11px] font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
            >
              <Send className="w-3.5 h-3.5" />
              <span>{pushingHub ? 'Pushing...' : 'Push Live to Hub'}</span>
            </button>
          )}
          <input
            ref={fileInputRef}
            type="file"
            accept="application/json,.json"
            className="hidden"
            onChange={handleImportDigest}
          />
        </div>
      </div>

      {showHubSettings && (
        <form
          onSubmit={handleSaveHubConfig}
          data-testid="branch-hub-sync-panel"
          className="rounded-lg border border-slate-200 bg-slate-50/80 p-3.5 space-y-3"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-1.5 text-xs font-bold text-slate-800">
              <Cloud className="w-4 h-4 text-primary-600" />
              <span>Unattended Director Hub Auto-Sync (HMAC-SHA256)</span>
            </div>
            {hubConfig?.last_push_at && (
              <span className="text-[10px] font-mono text-slate-500">
                Last Push: {new Date(hubConfig.last_push_at).toLocaleString()} ({hubConfig.last_push_status || 'ok'})
              </span>
            )}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            <div>
              <label className="block text-[10px] font-semibold uppercase text-slate-600 mb-1">
                Director Hub Webhook URL
              </label>
              <input
                type="url"
                value={hubUrl}
                onChange={(e) => setHubUrl(e.target.value)}
                placeholder="https://hq.institute.com/api/v1/institutions/1/branch-rollup/webhook-ingest"
                className="w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900 focus:border-primary-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-[10px] font-semibold uppercase text-slate-600 mb-1 flex items-center gap-1">
                <Lock className="w-3 h-3 text-slate-400" /> Shared HMAC Secret
              </label>
              <input
                type="password"
                value={hubSecret}
                onChange={(e) => setHubSecret(e.target.value)}
                placeholder={
                  hubConfig?.has_hub_secret
                    ? 'Encrypted secret configured (enter to rotate)'
                    : 'Enter shared HMAC-SHA256 secret'
                }
                className="w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900 focus:border-primary-500 focus:outline-none"
              />
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
            <div className="flex flex-wrap items-center gap-4">
              <label className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-700 cursor-pointer">
                <input
                  type="checkbox"
                  checked={autoSyncEnabled}
                  onChange={(e) => setAutoSyncEnabled(e.target.checked)}
                  className="rounded border-slate-300 text-primary-600 focus:ring-primary-500"
                />
                <span>Enable Scheduled Push</span>
              </label>
              <div className="inline-flex items-center gap-1.5 text-xs text-slate-600">
                <span>Every</span>
                <select
                  value={syncIntervalHours}
                  onChange={(e) => setSyncIntervalHours(Number(e.target.value) || 6)}
                  className="rounded border border-slate-300 bg-white px-2 py-1 text-xs font-mono text-slate-800"
                >
                  <option value={1}>1h</option>
                  <option value={3}>3h</option>
                  <option value={6}>6h</option>
                  <option value={12}>12h</option>
                  <option value={24}>24h</option>
                </select>
              </div>
            </div>

            <div className="flex items-center gap-2">
              {hubConfig?.last_push_error && (
                <span className="text-[10px] text-rose-600 truncate max-w-[220px]" title={hubConfig.last_push_error}>
                  {hubConfig.last_push_error}
                </span>
              )}
              <button
                type="submit"
                disabled={savingHub}
                className="inline-flex items-center gap-1 rounded-md bg-slate-900 px-3 py-1.5 text-[11px] font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
              >
                <span>{savingHub ? 'Saving...' : 'Save Hub Config'}</span>
              </button>
            </div>
          </div>
        </form>
      )}

      {summary && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
          <div className="rounded-lg border border-slate-200 bg-slate-50/70 p-2.5">
            <div className="text-[10px] font-semibold uppercase text-slate-500">Branches Live</div>
            <div className="text-sm font-bold text-slate-900 font-mono mt-0.5">
              {summary.synced_branches} / {summary.total_branches}
            </div>
          </div>
          <div className="rounded-lg border border-slate-200 bg-slate-50/70 p-2.5">
            <div className="text-[10px] font-semibold uppercase text-slate-500">Network Students</div>
            <div className="text-sm font-bold text-slate-900 font-mono mt-0.5">
              {summary.total_active_students}
            </div>
          </div>
          <div className="rounded-lg border border-emerald-200 bg-emerald-50/60 p-2.5">
            <div className="text-[10px] font-semibold uppercase text-emerald-700">Total Collected</div>
            <div className="text-sm font-bold text-emerald-900 font-mono mt-0.5">
              {formatInr(summary.total_fees_collected)}
            </div>
          </div>
          <div className="rounded-lg border border-amber-200 bg-amber-50/60 p-2.5">
            <div className="text-[10px] font-semibold uppercase text-amber-800">Outstanding Dues</div>
            <div className="text-sm font-bold text-amber-950 font-mono mt-0.5">
              {formatInr(summary.total_fees_pending)}
            </div>
          </div>
        </div>
      )}

      {loading ? (
        <div className="text-xs text-slate-500 py-4 text-center">Loading multi-branch KPI rollup...</div>
      ) : !rollup || rollup.branches.length === 0 ? (
        <div className="text-xs text-slate-500 py-4 text-center border border-dashed border-slate-200 rounded-lg">
          No branch digests synced yet.
        </div>
      ) : (
        <div className="overflow-x-auto border border-slate-200 rounded-lg">
          <table className="min-w-full text-left text-[11px]">
            <thead className="bg-slate-50 text-slate-600 uppercase text-[10px]">
              <tr>
                <th className="px-3 py-2 font-semibold">Center</th>
                <th className="px-3 py-2 font-semibold text-right">Students</th>
                <th className="px-3 py-2 font-semibold text-right">Collected</th>
                <th className="px-3 py-2 font-semibold text-right">Pending</th>
                <th className="px-3 py-2 font-semibold text-right">Attendance</th>
                <th className="px-3 py-2 font-semibold text-center">Sync Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {rollup.branches.map((br) => (
                <tr key={br.branch_code} className="hover:bg-slate-50/60">
                  <td className="px-3 py-2">
                    <div className="font-semibold text-slate-900">{br.branch_name}</div>
                    <div className="font-mono text-[10px] text-slate-500">
                      {br.branch_code}{br.city ? ` · ${br.city}` : ''}
                    </div>
                  </td>
                  <td className="px-3 py-2 text-right font-mono">{br.active_students}</td>
                  <td className="px-3 py-2 text-right font-mono text-emerald-700 font-semibold">
                    {formatInr(br.total_fees_collected)}
                  </td>
                  <td className="px-3 py-2 text-right font-mono text-amber-700">
                    {formatInr(br.total_fees_pending)}
                  </td>
                  <td className="px-3 py-2 text-right font-mono">
                    {br.today_attendance_pct > 0 ? `${br.today_attendance_pct}%` : '—'}
                  </td>
                  <td className="px-3 py-2 text-center">
                    {br.status === 'live' || br.status === 'synced' ? (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-100 text-emerald-800">
                        <CheckCircle2 className="w-3 h-3" /> {br.status === 'live' ? 'Live' : 'Synced'}
                      </span>
                    ) : br.status === 'stale' ? (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-amber-100 text-amber-800">
                        <AlertCircle className="w-3 h-3" /> Stale
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-slate-100 text-slate-600">
                        <Clock className="w-3 h-3" /> Pending
                      </span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

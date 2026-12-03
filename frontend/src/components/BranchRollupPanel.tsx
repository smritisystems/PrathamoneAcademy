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
import { Building2, RefreshCw, Download, Upload, CheckCircle2, Clock, AlertCircle } from 'lucide-react'
import { institutionsApi } from '../api/endpoints'
import type { BranchRollupResponse } from '../types'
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
  const [loading, setLoading] = useState(true)
  const [syncing, setSyncing] = useState(false)
  const [importing, setImporting] = useState(false)
  const fileInputRef = useRef<HTMLInputElement | null>(null)

  const loadRollup = async () => {
    try {
      setLoading(true)
      const res = await institutionsApi.getBranchRollup(institutionId)
      setRollup(res.data)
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
          <input
            ref={fileInputRef}
            type="file"
            accept="application/json,.json"
            className="hidden"
            onChange={handleImportDigest}
          />
        </div>
      </div>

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

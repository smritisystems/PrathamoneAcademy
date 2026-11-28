/**
 * @file        BackupRestore.tsx
 * @project     PrathamOne Academy Coaching Institute Management System
 * @module      frontend.pages.BackupRestore
 *
 * @author      Jawahar R. Mallah
 * @organization Smritisys & AITDL Networks
 * @client      Prashant Academy Coaching Institute
 * @copyright   Copyright (c) 2026 PrathamOne EduOS
 * @license     Proprietary
 *
 * @version     1.0.0
 * @created     2026-11-28
 * @updated     2026-11-29
 *
 * @description Proprietary .edu v3 Identity-Bound Encrypted Backup & Restore Wizard with pre-decrypt version gate, offline license unlock, and online email OTP recovery.
 */

import React, { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Database,
  Download,
  FileKey2,
  KeyRound,
  Lock,
  Mail,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Upload,
} from 'lucide-react'
import { backupApi, type EduBackupInspectResponse } from '../api/endpoints'
import { useBranding } from '../config/branding'
import { extractApiErrorMessage } from '../utils/errorTaxonomy'

interface StoredBackupRow {
  filename: string
  source: string
  format: string
  app_version?: string | null
  alembic_head?: string | null
  license_hint?: string | null
  email_hint?: string | null
  size_bytes: number
  size_human: string
  created_at: string
  label: string
  verified: boolean
}

export default function BackupRestore() {
  const navigate = useNavigate()
  const branding = useBranding()
  const fileInputRef = useRef<HTMLInputElement | null>(null)

  const [storedBackups, setStoredBackups] = useState<StoredBackupRow[]>([])
  const [loadingList, setLoadingList] = useState(false)
  const [creatingBackup, setCreatingBackup] = useState(false)

  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [selectedStored, setSelectedStored] = useState<{ filename: string; source: string } | null>(null)
  const [inspecting, setInspecting] = useState(false)
  const [inspection, setInspection] = useState<EduBackupInspectResponse | null>(null)
  const [inspectError, setInspectError] = useState<string | null>(null)

  const [unlockTab, setUnlockTab] = useState<'license' | 'email'>('license')
  const [licenseNumber, setLicenseNumber] = useState('')
  const [registeredEmail, setRegisteredEmail] = useState('')
  const [otpChallengeId, setOtpChallengeId] = useState<string | null>(null)
  const [otpCode, setOtpCode] = useState('')
  const [emailUnlockToken, setEmailUnlockToken] = useState<string | null>(null)
  const [otpLoading, setOtpLoading] = useState(false)
  const [otpMessage, setOtpMessage] = useState<string | null>(null)

  const [confirmationPhrase, setConfirmationPhrase] = useState('')
  const [restoreReason, setRestoreReason] = useState('')
  const [restoring, setRestoring] = useState(false)
  const [statusBanner, setStatusBanner] = useState<{ type: 'success' | 'error'; text: string } | null>(null)

  const loadBackups = async () => {
    setLoadingList(true)
    try {
      const res = await backupApi.list(true)
      setStoredBackups((res.data?.backups || []) as StoredBackupRow[])
    } catch (err) {
      setStatusBanner({ type: 'error', text: extractApiErrorMessage(err, 'Failed to load encrypted backups.') })
    } finally {
      setLoadingList(false)
    }
  }

  useEffect(() => {
    loadBackups()
  }, [])

  const resetUnlockState = () => {
    setLicenseNumber('')
    setRegisteredEmail('')
    setOtpChallengeId(null)
    setOtpCode('')
    setEmailUnlockToken(null)
    setOtpMessage(null)
  }

  const handleSelectUploadFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (!file) return
    if (!file.name.toLowerCase().endsWith('.edu')) {
      setInspectError('Only encrypted .edu backup archives are allowed. Raw .dump, .sql, and .zip files are prohibited.')
      setInspection(null)
      return
    }
    setSelectedFile(file)
    setSelectedStored(null)
    setInspectError(null)
    setStatusBanner(null)
    resetUnlockState()
    setInspecting(true)
    try {
      const form = new FormData()
      form.append('file', file)
      const res = await backupApi.inspect(form)
      setInspection(res.data)
    } catch (err) {
      setInspection(null)
      setInspectError(extractApiErrorMessage(err, 'Failed to inspect encrypted .edu archive.'))
    } finally {
      setInspecting(false)
    }
  }

  const handleInspectStored = async (filename: string, source: string) => {
    setSelectedFile(null)
    setSelectedStored({ filename, source })
    setInspectError(null)
    setStatusBanner(null)
    resetUnlockState()
    setInspecting(true)
    try {
      const form = new FormData()
      form.append('filename', filename)
      form.append('source', source)
      const res = await backupApi.inspect(form)
      setInspection(res.data)
    } catch (err) {
      setInspection(null)
      setInspectError(extractApiErrorMessage(err, 'Failed to inspect stored .edu archive.'))
    } finally {
      setInspecting(false)
    }
  }

  const handleCreateBackup = async () => {
    setCreatingBackup(true)
    setStatusBanner(null)
    try {
      const res = await backupApi.create({
        label: 'encrypted_v3',
        backup_format: 'edu',
        notes: 'Created from Encrypted .edu v3 Backup & Restore Wizard',
      })
      setStatusBanner({
        type: 'success',
        text: `Created encrypted .edu v3 archive ${res.data.filename} (${res.data.toc_entries} objects verified).`,
      })
      await loadBackups()
    } catch (err) {
      setStatusBanner({ type: 'error', text: extractApiErrorMessage(err, 'Backup creation failed.') })
    } finally {
      setCreatingBackup(false)
    }
  }

  const handleSendOtp = async () => {
    setOtpLoading(true)
    setOtpMessage(null)
    setStatusBanner(null)
    try {
      const res = await backupApi.requestEmailOtp(registeredEmail)
      setOtpChallengeId(res.data.challenge_id)
      setOtpMessage(res.data.message || 'Verification OTP sent to your registered email.')
    } catch (err) {
      setStatusBanner({ type: 'error', text: extractApiErrorMessage(err, 'Failed to send verification OTP.') })
    } finally {
      setOtpLoading(false)
    }
  }

  const handleVerifyOtp = async () => {
    if (!otpChallengeId) return
    setOtpLoading(true)
    setStatusBanner(null)
    try {
      const res = await backupApi.verifyEmailOtp({
        challenge_id: otpChallengeId,
        code: otpCode,
        email: registeredEmail,
      })
      setEmailUnlockToken(res.data.email_unlock_token)
      setOtpMessage(res.data.message || 'Email verified cleanly. Ready to restore.')
    } catch (err) {
      setStatusBanner({ type: 'error', text: extractApiErrorMessage(err, 'Invalid or expired OTP code.') })
    } finally {
      setOtpLoading(false)
    }
  }

  const handleExecuteRestore = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!inspection || !inspection.can_restore) return
    setRestoring(true)
    setStatusBanner(null)
    try {
      const form = new FormData()
      if (selectedFile) {
        form.append('file', selectedFile)
      } else if (selectedStored) {
        form.append('filename', selectedStored.filename)
        form.append('source', selectedStored.source)
      }
      form.append('confirmation_phrase', confirmationPhrase.trim())
      form.append('reason', restoreReason.trim())

      if (inspection.auto_unlock_available) {
        form.append('unlock_mode', 'auto')
      } else if (unlockTab === 'license') {
        form.append('unlock_mode', 'license')
        form.append('license_number', licenseNumber.trim())
      } else {
        form.append('unlock_mode', 'email')
        form.append('registered_email', registeredEmail.trim())
        if (emailUnlockToken) form.append('email_unlock_token', emailUnlockToken)
      }

      const res = await backupApi.restore(form)
      setStatusBanner({
        type: 'success',
        text: `Vault restored cleanly from v${res.data.backup_version} into v${res.data.running_version}${
          res.data.alembic_upgraded ? ' (Forward schema upgrade applied)' : ''
        }. Safety snapshot: ${res.data.safety_snapshot}.`,
      })
      setConfirmationPhrase('')
      setRestoreReason('')
      await loadBackups()
    } catch (err) {
      setStatusBanner({ type: 'error', text: extractApiErrorMessage(err, 'Encrypted restore failed.') })
    } finally {
      setRestoring(false)
    }
  }

  const unlockReady = Boolean(
    inspection?.can_restore &&
      (inspection.auto_unlock_available ||
        (unlockTab === 'license' && licenseNumber.trim().length > 0) ||
        (unlockTab === 'email' && Boolean(emailUnlockToken)))
  )

  return (
    <div className="max-w-6xl mx-auto px-4 py-4 space-y-4">
      {/* Header Command Bar (Rule 014 Sleek Deck) */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl px-4 py-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => navigate('/housekeeping')}
            className="p-2 rounded-xl border border-slate-200 dark:border-slate-700 text-slate-600 hover:bg-slate-50 dark:text-slate-300"
            title="Back to Housekeeping"
          >
            <ArrowLeft className="w-4 h-4" />
          </button>
          <div>
            <h1 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <FileKey2 className="w-4 h-4 text-primary-600" />
              <span>Encrypted .edu v3 Backup &amp; Identity-Bound Restore</span>
            </h1>
            <p className="text-[11px] text-slate-500 dark:text-slate-400">
              Zero temp-file RAM streaming · AES-256-GCM + HMAC-SHA256 · App v{branding.version}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={loadBackups}
            disabled={loadingList}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-semibold text-slate-700 dark:text-slate-200 hover:bg-slate-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loadingList ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>
          <button
            type="button"
            onClick={handleCreateBackup}
            disabled={creatingBackup}
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-primary-600 hover:bg-primary-700 text-white text-xs font-bold disabled:opacity-50"
          >
            <Database className="w-3.5 h-3.5" />
            <span>{creatingBackup ? 'Encrypting in RAM...' : 'Create .edu v3 Backup'}</span>
          </button>
        </div>
      </div>

      {statusBanner && (
        <div
          className={`p-3 rounded-xl border text-xs flex items-center gap-2 ${
            statusBanner.type === 'success'
              ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
              : 'bg-rose-50 border-rose-200 text-rose-800'
          }`}
        >
          {statusBanner.type === 'success' ? (
            <CheckCircle2 className="w-4 h-4 shrink-0" />
          ) : (
            <AlertTriangle className="w-4 h-4 shrink-0" />
          )}
          <span>{statusBanner.text}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        {/* Step 1: Select .edu File (Upload or Local Vault) */}
        <div className="lg:col-span-5 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-4 space-y-4">
          <div>
            <h2 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">
              1. Select Encrypted .edu Archive
            </h2>
            <input
              ref={fileInputRef}
              type="file"
              accept=".edu"
              onChange={handleSelectUploadFile}
              className="hidden"
            />
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              className="w-full py-3 px-4 rounded-xl border-2 border-dashed border-slate-300 dark:border-slate-700 hover:border-primary-500 text-xs font-semibold text-slate-700 dark:text-slate-200 flex items-center justify-center gap-2 transition-colors"
            >
              <Upload className="w-4 h-4 text-primary-600" />
              <span>{selectedFile ? selectedFile.name : 'Choose External .edu File to Inspect'}</span>
            </button>
            <p className="text-[11px] text-slate-400 mt-1.5">
              Raw <code className="font-mono">.dump</code> and <code className="font-mono">.sql</code> uploads are
              blocked; supports <code className="font-mono">.edu</code> v3 and Admin-only legacy archives.
            </p>
          </div>

          <div className="border-t border-slate-100 dark:border-slate-800 pt-3">
            <div className="text-xs font-bold text-slate-700 dark:text-slate-300 mb-2">
              Or Inspect Stored Vault Backups ({storedBackups.length})
            </div>
            <div className="max-h-72 overflow-y-auto space-y-1.5 pr-1">
              {storedBackups.length === 0 ? (
                <div className="text-xs text-slate-400 py-6 text-center">No .edu backups in vault yet.</div>
              ) : (
                storedBackups.map((bk) => {
                  const isActive =
                    selectedStored?.filename === bk.filename && selectedStored?.source === bk.source
                  return (
                    <div
                      key={`${bk.source}:${bk.filename}`}
                      className={`p-2.5 rounded-xl border text-xs flex items-center justify-between gap-2 transition-colors ${
                        isActive
                          ? 'border-primary-500 bg-primary-50/40 dark:bg-primary-950/20'
                          : 'border-slate-200 dark:border-slate-800 hover:border-slate-300'
                      }`}
                    >
                      <button
                        type="button"
                        onClick={() => handleInspectStored(bk.filename, bk.source)}
                        className="text-left min-w-0 flex-1"
                      >
                        <div className="font-mono font-semibold text-slate-800 dark:text-slate-200 truncate">
                          {bk.filename}
                        </div>
                        <div className="text-[10px] text-slate-500 flex items-center gap-2 mt-0.5">
                          <span>{bk.size_human}</span>
                          {bk.app_version && <span>· v{bk.app_version}</span>}
                          {bk.license_hint && <span>· {bk.license_hint}</span>}
                        </div>
                      </button>
                      <a
                        href={backupApi.downloadUrl(bk.filename, bk.source)}
                        className="p-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-slate-500 hover:text-primary-600"
                        title="Download encrypted .edu"
                      >
                        <Download className="w-3.5 h-3.5" />
                      </a>
                    </div>
                  )
                })
              )}
            </div>
          </div>
        </div>

        {/* Step 2: Inspection Hints, Version Gate & Identity Unlock */}
        <div className="lg:col-span-7 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-4 space-y-4">
          <h2 className="text-xs font-bold uppercase tracking-wider text-slate-500">
            2. Cryptographic Inspection &amp; Version Compatibility Gate
          </h2>

          {inspecting && (
            <div className="py-10 text-center text-xs text-slate-500">
              Verifying POEDU\x03 magic header and HMAC-SHA256 manifest in RAM...
            </div>
          )}

          {inspectError && (
            <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-800 flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              <span>{inspectError}</span>
            </div>
          )}

          {!inspecting && !inspection && !inspectError && (
            <div className="py-12 text-center text-xs text-slate-400">
              Choose an external <code className="font-mono">.edu</code> file or select one from your vault to inspect
              version compatibility and identity hints.
            </div>
          )}

          {inspection && (
            <form onSubmit={handleExecuteRestore} className="space-y-4">
              {/* Manifest Hints Grid */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 text-xs">
                <div className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-100 dark:border-slate-800">
                  <div className="text-[10px] font-bold uppercase text-slate-500">Backup Version</div>
                  <div className="font-mono font-bold text-slate-900 dark:text-white mt-0.5">
                    v{inspection.backup_version}
                  </div>
                </div>
                <div className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-100 dark:border-slate-800">
                  <div className="text-[10px] font-bold uppercase text-slate-500">Created At</div>
                  <div className="font-semibold text-slate-800 dark:text-slate-200 mt-0.5 truncate">
                    {inspection.created_at ? new Date(inspection.created_at).toLocaleString() : '—'}
                  </div>
                </div>
                <div className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-100 dark:border-slate-800">
                  <div className="text-[10px] font-bold uppercase text-slate-500">License Hint</div>
                  <div className="font-mono font-semibold text-slate-800 dark:text-slate-200 mt-0.5 truncate">
                    {inspection.license_hint || '—'}
                  </div>
                </div>
                <div className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-100 dark:border-slate-800">
                  <div className="text-[10px] font-bold uppercase text-slate-500">Registered Email Hint</div>
                  <div className="font-mono font-semibold text-slate-800 dark:text-slate-200 mt-0.5 truncate">
                    {inspection.email_hint || '—'}
                  </div>
                </div>
              </div>

              {/* Same-or-Higher Version Gate Banner */}
              <div
                className={`p-3 rounded-xl border text-xs flex items-start gap-2.5 ${
                  !inspection.can_restore
                    ? 'bg-rose-50 border-rose-300 text-rose-900'
                    : inspection.requires_alembic_upgrade
                    ? 'bg-amber-50 border-amber-200 text-amber-900'
                    : 'bg-emerald-50 border-emerald-200 text-emerald-900'
                }`}
              >
                {!inspection.can_restore ? (
                  <Lock className="w-4 h-4 shrink-0 mt-0.5 text-rose-600" />
                ) : (
                  <ShieldCheck className="w-4 h-4 shrink-0 mt-0.5 text-emerald-600" />
                )}
                <div>
                  <div className="font-bold">
                    {!inspection.can_restore
                      ? `Restore Blocked — Update Required (v${inspection.running_version} < v${inspection.backup_version})`
                      : inspection.requires_alembic_upgrade
                      ? `Forward Migration Mode (v${inspection.backup_version} -> v${inspection.running_version})`
                      : `Version Aligned (v${inspection.running_version})`}
                  </div>
                  <div className="mt-0.5">{inspection.message}</div>
                </div>
              </div>

              {/* Identity Unlock Section */}
              {inspection.can_restore && (
                <>
                  {inspection.auto_unlock_available ? (
                    <div className="p-3 rounded-xl bg-indigo-50 border border-indigo-200 text-xs text-indigo-900 flex items-center gap-2.5">
                      <Sparkles className="w-4 h-4 text-indigo-600 shrink-0" />
                      <div>
                        <span className="font-bold">1-Click License Auto-Unlock Ready:</span> Your active
                        installation license matches Slot 1 (<code className="font-mono">{inspection.license_hint}</code>
                        ). No password required.
                      </div>
                    </div>
                  ) : (
                    <div className="border border-slate-200 dark:border-slate-800 rounded-xl p-3 space-y-3">
                      <div className="flex items-center gap-2 border-b border-slate-100 dark:border-slate-800 pb-2">
                        <button
                          type="button"
                          onClick={() => setUnlockTab('license')}
                          className={`px-3 py-1.5 rounded-lg text-xs font-bold inline-flex items-center gap-1.5 ${
                            unlockTab === 'license'
                              ? 'bg-primary-600 text-white'
                              : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                          }`}
                        >
                          <KeyRound className="w-3.5 h-3.5" />
                          <span>Unlock with License Number (Offline)</span>
                        </button>
                        <button
                          type="button"
                          onClick={() => setUnlockTab('email')}
                          className={`px-3 py-1.5 rounded-lg text-xs font-bold inline-flex items-center gap-1.5 ${
                            unlockTab === 'email'
                              ? 'bg-primary-600 text-white'
                              : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                          }`}
                        >
                          <Mail className="w-3.5 h-3.5" />
                          <span>Unlock with Registered Email (OTP)</span>
                        </button>
                      </div>

                      {unlockTab === 'license' ? (
                        <div className="space-y-1.5">
                          <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300">
                            License Number (Hint: {inspection.license_hint || 'Check certificate'})
                          </label>
                          <input
                            type="text"
                            value={licenseNumber}
                            onChange={(e) => setLicenseNumber(e.target.value)}
                            placeholder="e.g. SMR-LIC-..."
                            className="w-full px-3 py-2 text-xs font-mono rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950"
                          />
                        </div>
                      ) : (
                        <div className="space-y-2.5">
                          <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300">
                            Registered Email (Hint: {inspection.email_hint || 'Not set'})
                          </label>
                          <div className="flex gap-2">
                            <input
                              type="email"
                              value={registeredEmail}
                              onChange={(e) => setRegisteredEmail(e.target.value)}
                              placeholder="registered@institute.edu"
                              className="flex-1 px-3 py-2 text-xs rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950"
                            />
                            <button
                              type="button"
                              onClick={handleSendOtp}
                              disabled={otpLoading || !registeredEmail.trim()}
                              className="px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-900 text-white text-xs font-bold disabled:opacity-50"
                            >
                              Send OTP
                            </button>
                          </div>

                          {otpChallengeId && (
                            <div className="flex gap-2">
                              <input
                                type="text"
                                value={otpCode}
                                onChange={(e) => setOtpCode(e.target.value)}
                                placeholder="Enter verification OTP"
                                className="flex-1 px-3 py-2 text-xs font-mono rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950"
                              />
                              <button
                                type="button"
                                onClick={handleVerifyOtp}
                                disabled={otpLoading || !otpCode.trim()}
                                className="px-3 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold disabled:opacity-50"
                              >
                                Verify OTP
                              </button>
                            </div>
                          )}

                          {otpMessage && (
                            <div className="text-[11px] text-emerald-700 font-semibold">{otpMessage}</div>
                          )}
                        </div>
                      )}
                    </div>
                  )}

                  {/* Audit & Confirmation Controls */}
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div>
                      <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                        Confirmation Phrase (<code className="font-mono">RESTORE PRASHANT_ACADEMY</code>)
                      </label>
                      <input
                        type="text"
                        value={confirmationPhrase}
                        onChange={(e) => setConfirmationPhrase(e.target.value)}
                        placeholder="RESTORE PRASHANT_ACADEMY"
                        className="w-full px-3 py-2 text-xs font-mono rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950"
                        required
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                        Audit Reason (min 10 characters)
                      </label>
                      <input
                        type="text"
                        value={restoreReason}
                        onChange={(e) => setRestoreReason(e.target.value)}
                        placeholder="Reason for restoring encrypted .edu v3 snapshot"
                        minLength={10}
                        className="w-full px-3 py-2 text-xs rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950"
                        required
                      />
                    </div>
                  </div>
                </>
              )}

              <div className="flex justify-end pt-1">
                <button
                  type="submit"
                  disabled={!unlockReady || restoring || confirmationPhrase.trim() !== 'RESTORE PRASHANT_ACADEMY' || restoreReason.trim().length < 10}
                  className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-primary-600 hover:bg-primary-700 text-white text-xs font-bold disabled:opacity-40 disabled:cursor-not-allowed"
                >
                  <ShieldCheck className="w-4 h-4" />
                  <span>
                    {restoring
                      ? 'Decrypting in RAM & Restoring Vault...'
                      : inspection.auto_unlock_available
                      ? '1-Click Auto-Unlock & Restore'
                      : 'Unlock & Restore Database'}
                  </span>
                </button>
              </div>
            </form>
          )}
        </div>
      </div>
    </div>
  )
}

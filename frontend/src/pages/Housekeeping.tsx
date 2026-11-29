/**
 * @file        Housekeeping.tsx
 * @project     PrathamOne Academy Coaching Institute Management System
 * @module      frontend.pages
 *
 * @author      Jawahar R. Mallah
 * @organization Smritisys & AITDL Networks
 * @client      Prashant Academy Coaching Institute
 * @copyright   Copyright (c) 2026 PrathamOne EduOS
 * @license     Proprietary
 *
 * @version     1.0.0
 * @created     2026-11-11
 * @updated     2026-11-29
 *
 * @description Housekeeping & Data Vault Workspace for automated & on-demand .edu v3 encrypted vault snapshots, SHA-256 verification, GFS pruning, sandbox restore drills, guarded production restoration, storage optimization, SSOT ledger parity, and scheduler policies.
 */

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate, useParams, useSearchParams } from 'react-router-dom'
import {
  Activity,
  AlertTriangle,
  Archive,
  Bell,
  Calendar,
  Check,
  CheckCircle2,
  Clock,
  Cloud,
  Copy,
  Database,
  Download,
  Edit3,
  ExternalLink,
  Eye,
  FileCheck2,
  FolderMinus,
  FolderSync,
  Globe,
  HardDrive,
  Laptop,
  Lock,
  Mail,
  Network,
  Play,
  Plus,
  Radio,
  RefreshCw,
  RotateCcw,
  Save,
  Server,
  ShieldAlert,
  ShieldCheck,
  Terminal,
  Trash2,
  Upload,
  Wrench,
  X,
} from 'lucide-react'
import toast from 'react-hot-toast'
import { housekeepingApi } from '../api/endpoints'
import { useBranding } from '../config/branding'
import { EditModeBar, LockedButton, ContextualHelpButton, ElementHelpTip } from '../components/common'
import { useEditModeStore } from '../store/editModeStore'
import { useAuthStore } from '../store/authStore'
import type {
  BackupDestination,
  BackupDispatchResult,
  DestinationTestResult,
  HousekeepingAlertNotifyResponse,
  HousekeepingAlertsSummary,
  HousekeepingBackupItem,
  HousekeepingCreateBackupResponse,
  HousekeepingDrillResponse,
  HousekeepingHistoryEvent,
  HousekeepingIntegrityReport,
  HousekeepingIntegrityRepairResponse,
  HousekeepingLogCleanupExecuteResponse,
  HousekeepingLogCleanupPreview,
  HousekeepingOverview,
  HousekeepingPolicy,
  HousekeepingReconciliationResult,
  HousekeepingRestoreResponse,
  HousekeepingStorageTelemetry,
  HousekeepingVacuumResponse,
  HousekeepingVerifyResponse,
} from '../types'

type HousekeepingTab = 'overview' | 'backups' | 'restore' | 'maintenance' | 'schedules' | 'integrity'

const TAB_CONFIG: Array<{
  id: HousekeepingTab
  label: string
  path: string
  icon: React.ComponentType<{ className?: string }>
}> = [
  { id: 'overview', label: 'Overview & Health', path: '/housekeeping', icon: Activity },
  { id: 'backups', label: 'Database Backups', path: '/housekeeping/backups', icon: Database },
  { id: 'restore', label: 'Restore & Drill', path: '/housekeeping/restore', icon: RotateCcw },
  { id: 'maintenance', label: 'Maintenance & Integrity', path: '/housekeeping/maintenance', icon: Wrench },
  { id: 'schedules', label: 'Schedules & CLI', path: '/housekeeping/schedules', icon: Calendar },
  { id: 'integrity', label: 'System Integrity & Recovery', path: '/housekeeping/integrity', icon: ShieldAlert },
]

const RESTORE_CONFIRMATION_PHRASE = 'RESTORE PRASHANT_ACADEMY'

function resolveTab(routeTab?: string, queryTab?: string | null): HousekeepingTab {
  const candidate = (routeTab || queryTab || 'overview').toLowerCase()
  if (candidate === 'backups') return 'backups'
  if (candidate === 'restore') return 'restore'
  if (candidate === 'maintenance') return 'maintenance'
  if (candidate === 'schedules') return 'schedules'
  if (candidate === 'integrity') return 'integrity'
  return 'overview'
}

function formatDateTime(iso?: string | null): string {
  if (!iso) return 'Never'
  try {
    return new Date(iso).toLocaleString('en-IN', {
      dateStyle: 'medium',
      timeStyle: 'short',
    })
  } catch {
    return iso
  }
}

function getApiError(err: any, fallback: string): string {
  return err?.response?.data?.detail || err?.message || fallback
}

export default function Housekeeping() {
  const { tab: routeTab } = useParams<{ tab?: string }>()
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()

  const activeTab = useMemo(
    () => resolveTab(routeTab, searchParams.get('tab')),
    [routeTab, searchParams]
  )

  const { user } = useAuthStore()
  const branding = useBranding()
  const isEditMode = useEditModeStore((s) => !!s.scopes['system:housekeeping'])
  const isHousekeepingRole = ['superadmin', 'super_admin', 'sysadmin', 'admin'].includes(
    (user?.role || '').toLowerCase()
  )
  const canManage = isHousekeepingRole
  const canCreateBackup = canManage

  // Core state
  const [loading, setLoading] = useState(true)
  const [overview, setOverview] = useState<HousekeepingOverview | null>(null)
  const [backups, setBackups] = useState<HousekeepingBackupItem[]>([])
  const [history, setHistory] = useState<HousekeepingHistoryEvent[]>([])

  // Create Backup form state
  const [backupLabel, setBackupLabel] = useState('manual')
  const [backupFormat, setBackupFormat] = useState<'edu' | 'edu_sql' | 'custom' | 'plain_sql'>('edu')
  const [backupNotes, setBackupNotes] = useState('')
  const [mirrorDirOverride, setMirrorDirOverride] = useState('')
  const [creatingBackup, setCreatingBackup] = useState(false)
  const [lastCreatedBackup, setLastCreatedBackup] = useState<HousekeepingCreateBackupResponse | null>(null)
  const [lastVerification, setLastVerification] = useState<HousekeepingVerifyResponse | null>(null)

  // Upload & Prune state
  const fileInputRef = useRef<HTMLInputElement | null>(null)
  const [uploading, setUploading] = useState(false)
  const [pruning, setPruning] = useState(false)
  const [verifyingKey, setVerifyingKey] = useState<string | null>(null)

  // Restore & Drill state
  const [selectedArchiveKey, setSelectedArchiveKey] = useState<string>('')
  const [runningDrill, setRunningDrill] = useState(false)
  const [drillResult, setDrillResult] = useState<HousekeepingDrillResponse | null>(null)
  const [restoreModalOpen, setRestoreModalOpen] = useState(false)
  const [confirmPhrase, setConfirmPhrase] = useState('')
  const [restoreReason, setRestoreReason] = useState('')
  const [executingRestore, setExecutingRestore] = useState(false)
  const [restoreResult, setRestoreResult] = useState<HousekeepingRestoreResponse | null>(null)

  // Maintenance & Reconciliation state
  const [selectedVacuumTable, setSelectedVacuumTable] = useState<string>('')
  const [runningVacuum, setRunningVacuum] = useState(false)
  const [vacuumResult, setVacuumResult] = useState<HousekeepingVacuumResponse | null>(null)
  const [runningReconcile, setRunningReconcile] = useState(false)
  const [reconcileResult, setReconcileResult] = useState<HousekeepingReconciliationResult | null>(null)

  // Policy / Schedule state
  const [policyForm, setPolicyForm] = useState<HousekeepingPolicy>({
    backup_frequency: 'daily',
    backup_time: '02:00',
    backup_format: 'edu',
    backup_destination: 'Local & Mirror',
    offsite_mirror_path: '',
    retain_daily: 7,
    retain_weekly: 4,
    retain_monthly: 6,
    auto_vacuum_enabled: true,
    log_retention_days: 90,
    alert_enabled: true,
    alert_email: '',
    alert_max_backup_age_hours: 36,
    alert_min_free_disk_percent: 15,
    dead_tuple_alert_threshold: 10000,
    archive_before_purge: true,
  })
  const [policyReason, setPolicyReason] = useState('')
  const [savingPolicy, setSavingPolicy] = useState(false)

  // Storage, Log Archival Cleanup & Health Alerts state
  const [storageTelemetry, setStorageTelemetry] = useState<HousekeepingStorageTelemetry | null>(null)
  const [alertsSummary, setAlertsSummary] = useState<HousekeepingAlertsSummary | null>(null)
  const [cleaningOrphans, setCleaningOrphans] = useState(false)
  const [cleanupRetentionDays, setCleanupRetentionDays] = useState<number>(90)
  const [selectedCleanupCategories, setSelectedCleanupCategories] = useState<string[]>([
    'navigation_activity',
    'expired_tokens',
    'communication_logs',
    'routine_audit_logs',
  ])
  const [loadingCleanupPreview, setLoadingCleanupPreview] = useState(false)
  const [cleanupPreview, setCleanupPreview] = useState<HousekeepingLogCleanupPreview | null>(null)
  const [cleanupModalOpen, setCleanupModalOpen] = useState(false)
  const [executingCleanup, setExecutingCleanup] = useState(false)
  const [cleanupResult, setCleanupResult] = useState<HousekeepingLogCleanupExecuteResponse | null>(null)
  const [dispatchingAlert, setDispatchingAlert] = useState(false)
  const [lastAlertDispatch, setLastAlertDispatch] = useState<HousekeepingAlertNotifyResponse | null>(null)

  // Multi-Destination Backup & Cloud Sync state
  const [destinations, setDestinations] = useState<BackupDestination[]>([])

  // System Integrity & Recovery state
  const [integrityReport, setIntegrityReport] = useState<HousekeepingIntegrityReport | null>(null)
  const [loadingIntegrity, setLoadingIntegrity] = useState(false)
  const [runningRepairMode, setRunningRepairMode] = useState<string | null>(null)
  const [lastRepairResult, setLastRepairResult] = useState<HousekeepingIntegrityRepairResponse | null>(null)
  const [showIntegrityTechnical, setShowIntegrityTechnical] = useState(false)
  const [destinationModalOpen, setDestinationModalOpen] = useState(false)
  const [destForm, setDestForm] = useState<Partial<BackupDestination>>({
    name: 'Secondary Storage Drive',
    type: 'local_path',
    path: '',
    endpoint_url: '',
    bucket_name: '',
    region: 'auto',
    access_key_id: '',
    secret_access_key: '',
    is_enabled: true,
    retention_days: 30,
  })
  const [savingDestination, setSavingDestination] = useState(false)
  const [testingDestinationId, setTestingDestinationId] = useState<string | null>(null)
  const [testingModalDest, setTestingModalDest] = useState(false)
  const [modalTestResult, setModalTestResult] = useState<DestinationTestResult | null>(null)
  const [inlineTestResults, setInlineTestResults] = useState<Record<string, DestinationTestResult>>({})
  const [dispatchingDestId, setDispatchingDestId] = useState<string | null>(null)
  const [lastDispatchResult, setLastDispatchResult] = useState<BackupDispatchResult | null>(null)

  const loadWorkspaceData = useCallback(async (silent = false) => {
    if (!silent) setLoading(true)
    try {
      const [ovRes, bkRes, histRes, storRes, destRes] = await Promise.all([
        housekeepingApi.getOverview(),
        housekeepingApi.listBackups(true),
        housekeepingApi.getHistory(40),
        housekeepingApi.getStorage?.().catch(() => null),
        housekeepingApi.getDestinations().catch(() => ({ data: { destinations: [] } })),
      ])
      setOverview(ovRes.data)
      if (ovRes.data.storage) {
        setStorageTelemetry(ovRes.data.storage)
      } else if (storRes?.data) {
        setStorageTelemetry(storRes.data)
      }
      if (ovRes.data.alerts_summary) {
        setAlertsSummary(ovRes.data.alerts_summary)
      }
      const list = bkRes.data.backups || []
      setBackups(list)
      setHistory(histRes.data.events || [])
      setDestinations(destRes?.data?.destinations || [])
      if (ovRes.data.policy) {
        setPolicyForm((prev) => ({ ...prev, ...ovRes.data.policy }))
        setCleanupRetentionDays(Number(ovRes.data.policy.log_retention_days || 90))
        setMirrorDirOverride((curr) => curr || ovRes.data.policy.offsite_mirror_path || '')
      }
      setSelectedArchiveKey((curr) => {
        if (curr && list.some((b) => `${b.source}::${b.filename}` === curr)) return curr
        return list.length > 0 ? `${list[0].source}::${list[0].filename}` : ''
      })
    } catch (err: any) {
      toast.error(getApiError(err, 'Failed to load Housekeeping telemetry'))
    } finally {
      if (!silent) setLoading(false)
    }
  }, [])

  const loadIntegrityReport = useCallback(async (silent = false) => {
    if (!silent) setLoadingIntegrity(true)
    try {
      const res = await housekeepingApi.getIntegrity({
        frontend_version: branding.version,
        frontend_build: branding.buildNumber,
      })
      setIntegrityReport(res.data)
    } catch (err: any) {
      if (!silent) {
        toast.error(getApiError(err, 'Failed to run System Integrity diagnostics'))
      }
    } finally {
      if (!silent) setLoadingIntegrity(false)
    }
  }, [branding.version, branding.buildNumber])

  useEffect(() => {
    loadWorkspaceData()
  }, [loadWorkspaceData])

  useEffect(() => {
    if (activeTab === 'integrity') {
      loadIntegrityReport()
    }
  }, [activeTab, loadIntegrityReport])

  const handleRunIntegrityRepair = async (
    mode: 'migrate' | 'rebuild_indexes' | 'rebuild_masters' | 'cleanup_locks'
  ) => {
    if (!isEditMode || !canManage) {
      toast.error('Activate Edit Mode in the Housekeeping bar before executing recovery actions.')
      return
    }
    setRunningRepairMode(mode)
    try {
      const res = await housekeepingApi.repairIntegrity(mode)
      setLastRepairResult(res.data)
      if (res.data.diagnostics) {
        setIntegrityReport(res.data.diagnostics)
      }
      const snapName = res.data.pre_repair_backup?.captured
        ? ` · Pre-repair snapshot: ${res.data.pre_repair_backup.filename}`
        : ''
      toast.success(`Recovery action '${mode}' completed${snapName}`)
      loadWorkspaceData(true)
    } catch (err: any) {
      toast.error(getApiError(err, `Integrity repair '${mode}' failed`))
    } finally {
      setRunningRepairMode(null)
    }
  }

  const selectedArchive = useMemo(() => {
    if (!selectedArchiveKey) return backups[0] || null
    const [src, fname] = selectedArchiveKey.split('::')
    return backups.find((b) => b.source === src && b.filename === fname) || backups[0] || null
  }, [backups, selectedArchiveKey])

  const handleTabChange = (tabId: HousekeepingTab) => {
    const target = TAB_CONFIG.find((t) => t.id === tabId)
    if (target) navigate(target.path)
  }

  const copyText = async (text: string, label: string) => {
    try {
      await navigator.clipboard.writeText(text)
      toast.success(`${label} copied to clipboard`)
    } catch {
      toast.error('Clipboard copy unavailable in this browser context')
    }
  }

  const handleOpenAddDestination = (presetType: 'local_path' | 'network_share' | 'gdrive_sync' | 's3_compatible' = 'local_path') => {
    const presets: Record<string, { name: string; path?: string; endpoint?: string; bucket?: string }> = {
      local_path: { name: 'Secondary USB / HDD Storage', path: 'D:\\PrathamOne_Backups' },
      network_share: { name: 'Office Network Share / NAS', path: '\\\\192.168.1.150\\Backups\\POeduOS' },
      gdrive_sync: { name: 'Institute Google Drive Sync', path: 'G:\\My Drive\\PrathamOne_Backups' },
      s3_compatible: { name: 'Cloudflare R2 Cold Storage Vault', endpoint: 'https://<account-id>.r2.cloudflarestorage.com', bucket: 'prathamone-academy-vault' },
    }
    const def = presets[presetType]
    setDestForm({
      name: def.name,
      type: presetType,
      path: def.path || '',
      endpoint_url: def.endpoint || '',
      bucket_name: def.bucket || '',
      region: 'auto',
      access_key_id: '',
      secret_access_key: '',
      is_enabled: true,
      retention_days: 30,
    })
    setModalTestResult(null)
    setDestinationModalOpen(true)
  }

  const handleOpenEditDestination = (dest: BackupDestination) => {
    setDestForm({ ...dest })
    setModalTestResult(null)
    setDestinationModalOpen(true)
  }

  const handleTestModalDestination = async () => {
    setTestingModalDest(true)
    setModalTestResult(null)
    try {
      const res = await housekeepingApi.testDestination(destForm)
      setModalTestResult(res.data)
      if (res.data.success) {
        toast.success(res.data.message)
      } else {
        toast.error(res.data.message || res.data.error || 'Test probe failed')
      }
    } catch (err: any) {
      const msg = getApiError(err, 'Failed to test destination connectivity')
      setModalTestResult({ success: false, error: msg, message: msg })
      toast.error(msg)
    } finally {
      setTestingModalDest(false)
    }
  }

  const handleTestInlineDestination = async (dest: BackupDestination) => {
    setTestingDestinationId(dest.id)
    try {
      const res = await housekeepingApi.testDestination(dest)
      setInlineTestResults((prev) => ({ ...prev, [dest.id]: res.data }))
      if (res.data.success) {
        toast.success(`${dest.name}: ${res.data.message}`)
      } else {
        toast.error(`${dest.name}: ${res.data.message || res.data.error}`)
      }
    } catch (err: any) {
      const msg = getApiError(err, 'Test probe failed')
      setInlineTestResults((prev) => ({ ...prev, [dest.id]: { success: false, error: msg, message: msg } }))
      toast.error(msg)
    } finally {
      setTestingDestinationId(null)
    }
  }

  const handleSaveDestination = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!canManage) {
      toast.error('Admin or SysAdmin privilege required to configure backup destinations.')
      return
    }
    setSavingDestination(true)
    try {
      const res = await housekeepingApi.saveDestination(destForm)
      toast.success(res.data.message || 'Backup destination saved.')
      setDestinationModalOpen(false)
      const refreshed = await housekeepingApi.getDestinations()
      setDestinations(refreshed.data.destinations || [])
    } catch (err: any) {
      toast.error(getApiError(err, 'Failed to save backup destination'))
    } finally {
      setSavingDestination(false)
    }
  }

  const handleDeleteDestination = async (dest: BackupDestination) => {
    if (!canManage) {
      toast.error('Admin or SysAdmin privilege required to remove backup destinations.')
      return
    }
    if (!window.confirm(`Are you sure you want to remove the destination "${dest.name}"? Historical archives on the target will be preserved.`)) {
      return
    }
    try {
      await housekeepingApi.deleteDestination(dest.id)
      toast.success(`Removed destination "${dest.name}".`)
      setDestinations((prev) => prev.filter((d) => d.id !== dest.id))
    } catch (err: any) {
      toast.error(getApiError(err, 'Failed to remove backup destination'))
    }
  }

  const handleToggleDestination = async (dest: BackupDestination) => {
    if (!canManage) return
    try {
      await housekeepingApi.saveDestination({ ...dest, is_enabled: !dest.is_enabled })
      setDestinations((prev) =>
        prev.map((d) => (d.id === dest.id ? { ...d, is_enabled: !dest.is_enabled } : d))
      )
      toast.success(`${dest.name} is now ${!dest.is_enabled ? 'Active' : 'Paused'}.`)
    } catch (err: any) {
      toast.error(getApiError(err, 'Failed to toggle destination status'))
    }
  }

  const handleDispatchToDestinations = async () => {
    if (!canManage) {
      toast.error('Admin or SysAdmin privilege required to dispatch backups.')
      return
    }
    const latest = backups.find((b) => b.source === 'backups') || backups[0]
    if (!latest) {
      toast.error('No verified backup found in catalog to replicate.')
      return
    }
    setDispatchingDestId('all')
    try {
      const res = await housekeepingApi.dispatchBackup({ filename: latest.filename })
      setLastDispatchResult(res.data)
      toast.success(`Dispatched ${latest.filename} to ${res.data.dispatched_count} destination(s).`)
      const refreshed = await housekeepingApi.getDestinations()
      setDestinations(refreshed.data.destinations || [])
    } catch (err: any) {
      toast.error(getApiError(err, 'Failed to dispatch backup to destinations'))
    } finally {
      setDispatchingDestId(null)
    }
  }

  const handleCreateBackup = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!isEditMode || !canCreateBackup) return
    setCreatingBackup(true)
    try {
      const res = await housekeepingApi.createBackup({
        label: backupLabel.trim() || 'manual',
        backup_format: backupFormat,
        notes: backupNotes.trim() || undefined,
        mirror_dir: mirrorDirOverride.trim() || undefined,
      })
      setLastCreatedBackup(res.data)
      setBackupNotes('')
      toast.success(`Backup created & verified: ${res.data.filename}`)
      await loadWorkspaceData(true)
    } catch (err: any) {
      toast.error(getApiError(err, 'Failed to create database backup'))
    } finally {
      setCreatingBackup(false)
    }
  }

  const handleVerifyBackup = async (item: HousekeepingBackupItem) => {
    if (!isEditMode || !canManage) return
    const key = `${item.source}::${item.filename}`
    setVerifyingKey(key)
    try {
      const res = await housekeepingApi.verifyBackup(item.filename, item.source)
      setLastVerification(res.data)
      if (res.data.verified) {
        toast.success(`Verified ${item.filename}: ${res.data.detail}`)
      } else {
        toast.error(`Verification warning on ${item.filename}: ${res.data.detail}`)
      }
      await loadWorkspaceData(true)
    } catch (err: any) {
      toast.error(getApiError(err, 'Backup verification failed'))
    } finally {
      setVerifyingKey(null)
    }
  }

  const handleDownloadBackup = async (item: HousekeepingBackupItem) => {
    try {
      const res = await housekeepingApi.downloadBackup(item.filename, item.source)
      const blob = res.data instanceof Blob ? res.data : new Blob([res.data])
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = item.filename
      document.body.appendChild(a)
      a.click()
      a.remove()
      window.URL.revokeObjectURL(url)
      toast.success(`Downloading ${item.filename}`)
    } catch (err: any) {
      toast.error(getApiError(err, 'Failed to download backup archive'))
    }
  }

  const handleUploadFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    setUploading(true)
    try {
      const res = await housekeepingApi.uploadBackup(file)
      setLastVerification(res.data)
      toast.success(`Uploaded & verified archive: ${res.data.filename}`)
      await loadWorkspaceData(true)
    } catch (err: any) {
      toast.error(getApiError(err, 'Backup archive upload failed'))
    } finally {
      setUploading(false)
      if (fileInputRef.current) fileInputRef.current.value = ''
    }
  }

  const handlePruneBackups = async () => {
    if (!isEditMode || !canManage) return
    setPruning(true)
    try {
      const res = await housekeepingApi.pruneBackups({
        retain_daily: Number(policyForm.retain_daily) || 7,
        retain_weekly: Number(policyForm.retain_weekly) || 4,
        retain_monthly: Number(policyForm.retain_monthly) || 6,
      })
      if (res.data.deleted.length === 0) {
        toast.success(`GFS check complete: all ${res.data.kept_count} backup(s) retained within policy`)
      } else {
        toast.success(`Pruned ${res.data.deleted.length} expired archive(s), kept ${res.data.kept_count}`)
      }
      await loadWorkspaceData(true)
    } catch (err: any) {
      toast.error(getApiError(err, 'Failed to prune expired backups'))
    } finally {
      setPruning(false)
    }
  }

  const handleRunRestoreDrill = async () => {
    if (!isEditMode || !canManage || !selectedArchive) return
    setRunningDrill(true)
    try {
      const res = await housekeepingApi.runRestoreDrill({
        filename: selectedArchive.filename,
        source: selectedArchive.source,
      })
      setDrillResult(res.data)
      toast.success(`Sandbox drill passed on ${res.data.sandbox_db} (${res.data.tables_restored} tables verified)`)
      await loadWorkspaceData(true)
    } catch (err: any) {
      toast.error(getApiError(err, 'Sandbox restore drill failed'))
    } finally {
      setRunningDrill(false)
    }
  }

  const handleExecuteLiveRestore = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!isEditMode || !canManage || !selectedArchive) return
    if (confirmPhrase.trim() !== RESTORE_CONFIRMATION_PHRASE) {
      toast.error(`Type exact confirmation phrase: ${RESTORE_CONFIRMATION_PHRASE}`)
      return
    }
    if (restoreReason.trim().length < 10) {
      toast.error('Provide an audit reason of at least 10 characters')
      return
    }
    setExecutingRestore(true)
    try {
      const res = await housekeepingApi.executeLiveRestore({
        filename: selectedArchive.filename,
        source: selectedArchive.source,
        confirmation_phrase: confirmPhrase.trim(),
        reason: restoreReason.trim(),
      })
      setRestoreResult(res.data)
      setRestoreModalOpen(false)
      setConfirmPhrase('')
      setRestoreReason('')
      toast.success(`Database restored cleanly. Safety snapshot: ${res.data.safety_snapshot}`)
      await loadWorkspaceData(true)
    } catch (err: any) {
      toast.error(getApiError(err, 'Live database restoration failed'))
    } finally {
      setExecutingRestore(false)
    }
  }

  const handleRunVacuum = async () => {
    if (!isEditMode || !canManage) return
    setRunningVacuum(true)
    try {
      const tables = selectedVacuumTable ? [selectedVacuumTable] : undefined
      const res = await housekeepingApi.runVacuum(tables)
      setVacuumResult(res.data)
      toast.success(`Completed ${res.data.command}`)
      await loadWorkspaceData(true)
    } catch (err: any) {
      toast.error(getApiError(err, 'VACUUM ANALYZE failed'))
    } finally {
      setRunningVacuum(false)
    }
  }

  const handleRunReconcile = async () => {
    setRunningReconcile(true)
    try {
      const res = await housekeepingApi.runReconcile({ is_demo: false })
      setReconcileResult(res.data)
      if (res.data.is_reconciled) {
        toast.success('SSOT Financial Ledger Parity: PASS (₹0.00 variance)')
      } else {
        toast.error(`Ledger discrepancy detected: variance ${res.data.ledger_audit.variance}`)
      }
    } catch (err: any) {
      toast.error(getApiError(err, 'Failed to run financial ledger reconciliation'))
    } finally {
      setRunningReconcile(false)
    }
  }

  const handleSavePolicy = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!isEditMode || !canManage) return
    setSavingPolicy(true)
    try {
      const updated = await housekeepingApi.updatePolicy({
        backup_frequency: policyForm.backup_frequency,
        backup_time: policyForm.backup_time,
        backup_format: policyForm.backup_format,
        backup_destination: policyForm.backup_destination,
        offsite_mirror_path: policyForm.offsite_mirror_path,
        retain_daily: Number(policyForm.retain_daily),
        retain_weekly: Number(policyForm.retain_weekly),
        retain_monthly: Number(policyForm.retain_monthly),
        auto_vacuum_enabled: policyForm.auto_vacuum_enabled,
        log_retention_days: Number(policyForm.log_retention_days),
        alert_enabled: policyForm.alert_enabled,
        alert_email: policyForm.alert_email || '',
        alert_max_backup_age_hours: Number(policyForm.alert_max_backup_age_hours || 36),
        alert_min_free_disk_percent: Number(policyForm.alert_min_free_disk_percent || 15),
        dead_tuple_alert_threshold: Number(policyForm.dead_tuple_alert_threshold || 10000),
        archive_before_purge: policyForm.archive_before_purge ?? true,
        reason: policyReason.trim() || 'Updated from Housekeeping Policy Workspace',
      })
      setPolicyForm((prev) => ({ ...prev, ...updated.data }))
      setPolicyReason('')
      toast.success('Housekeeping retention & schedule policy saved')
      await loadWorkspaceData(true)
    } catch (err: any) {
      toast.error(getApiError(err, 'Failed to save housekeeping policy'))
    } finally {
      setSavingPolicy(false)
    }
  }

  const handleCleanOrphans = async () => {
    if (!isEditMode || !canManage) return
    setCleaningOrphans(true)
    try {
      const res = await housekeepingApi.cleanOrphans()
      if (res.data.deleted.length === 0) {
        toast.success('Storage clean: 0 orphan sidecars or temporary files found')
      } else {
        toast.success(`Removed ${res.data.deleted.length} orphan file(s), freed ${(res.data.freed_bytes / 1024).toFixed(1)} KB`)
      }
      await loadWorkspaceData(true)
    } catch (err: any) {
      toast.error(getApiError(err, 'Failed to clean orphan storage files'))
    } finally {
      setCleaningOrphans(false)
    }
  }

  const isCleanupPreviewCurrent = (preview: HousekeepingLogCleanupPreview | null) => {
    if (!preview || preview.retention_days !== Math.max(7, Number(cleanupRetentionDays) || 90)) {
      return false
    }
    const previewCategories = preview.categories.map((category) => category.category).sort()
    const selectedCategories = [...selectedCleanupCategories].sort()
    return (
      previewCategories.length === selectedCategories.length &&
      previewCategories.every((category, index) => category === selectedCategories[index])
    )
  }

  const handlePreviewCleanup = async (openConfirmation = false) => {
    setLoadingCleanupPreview(true)
    try {
      const res = await housekeepingApi.previewLogCleanup({
        retention_days: Math.max(7, Number(cleanupRetentionDays) || 90),
        categories: selectedCleanupCategories,
      })
      setCleanupPreview(res.data)
      toast.success(`Dry-run preview: ${res.data.total_eligible.toLocaleString()} log row(s) eligible for archival`)
      if (openConfirmation) setCleanupModalOpen(true)
    } catch (err: any) {
      setCleanupPreview(null)
      setCleanupModalOpen(false)
      toast.error(getApiError(err, 'Failed to preview log archival cleanup'))
    } finally {
      setLoadingCleanupPreview(false)
    }
  }

  const handleExecuteCleanup = async () => {
    if (!isEditMode || !canManage) return
    if (!isCleanupPreviewCurrent(cleanupPreview)) {
      toast.error('Run a fresh dry-run preview for the selected retention window and categories before cleanup.')
      setCleanupModalOpen(false)
      return
    }
    setExecutingCleanup(true)
    try {
      const res = await housekeepingApi.executeLogCleanup({
        retention_days: Math.max(7, Number(cleanupRetentionDays) || 90),
        categories: selectedCleanupCategories,
        confirm: true,
      })
      setCleanupResult(res.data)
      setCleanupModalOpen(false)
      setCleanupPreview(null)
      toast.success(`Archived & purged ${res.data.total_purged.toLocaleString()} historical log row(s)`)
      await loadWorkspaceData(true)
    } catch (err: any) {
      toast.error(getApiError(err, 'Log archival cleanup failed'))
    } finally {
      setExecutingCleanup(false)
    }
  }

  const handleDownloadLogArchive = async (filename: string) => {
    try {
      const res = await housekeepingApi.downloadLogArchive(filename)
      const blob = res.data instanceof Blob ? res.data : new Blob([res.data])
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = filename
      document.body.appendChild(a)
      a.click()
      a.remove()
      window.URL.revokeObjectURL(url)
      toast.success(`Downloading ${filename}`)
    } catch (err: any) {
      toast.error(getApiError(err, 'Failed to download log archive'))
    }
  }

  const handleDispatchAlertEmail = async () => {
    if (!isEditMode || !canManage) return
    setDispatchingAlert(true)
    try {
      const res = await housekeepingApi.dispatchAlertEmail({
        recipient_email: policyForm.alert_email || undefined,
      })
      setLastAlertDispatch(res.data)
      toast.success(`Health digest sent to ${res.data.recipient} (${res.data.status})`)
      await loadWorkspaceData(true)
    } catch (err: any) {
      toast.error(getApiError(err, 'Failed to dispatch health alert digest'))
    } finally {
      setDispatchingAlert(false)
    }
  }

  if (!isHousekeepingRole) {
    return (
      <div className="p-6 max-w-4xl mx-auto">
        <div className="bg-amber-50 border border-amber-200 rounded-2xl p-6 flex items-start gap-4">
          <Lock className="w-6 h-6 text-amber-600 shrink-0 mt-0.5" />
          <div>
            <h2 className="text-base font-bold text-amber-900">Housekeeping Access Restricted</h2>
            <p className="text-sm text-amber-800 mt-1">
              Housekeeping telemetry, database backups, restores, and maintenance operations require Admin or SysAdmin access.
            </p>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-6 pb-12">
      {/* Header Banner */}
      <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-2xs flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div className="flex items-start gap-3.5">
          <div className="p-3 rounded-xl bg-emerald-50 text-emerald-700 border border-emerald-200 shrink-0">
            <HardDrive className="w-6 h-6" />
          </div>
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <h1 className="text-xl font-bold text-slate-900">Housekeeping & Database Governance</h1>
              <span className="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-slate-100 text-slate-700 border border-slate-200">
                PrathamOne Data Vault
              </span>
              {overview && (
                <span
                  className={`px-2 py-0.5 rounded-full text-[11px] font-semibold border ${
                    overview.backups_summary.backup_status === 'Verified Healthy'
                      ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                      : 'bg-amber-50 text-amber-700 border-amber-200'
                  }`}
                >
                  {overview.backups_summary.backup_status}
                </span>
              )}
              {alertsSummary && (
                <span
                  className={`px-2 py-0.5 rounded-full text-[11px] font-semibold border inline-flex items-center gap-1 ${
                    alertsSummary.health_status === 'healthy'
                      ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                      : alertsSummary.health_status === 'critical'
                      ? 'bg-rose-50 text-rose-700 border-rose-200'
                      : 'bg-amber-50 text-amber-700 border-amber-200'
                  }`}
                >
                  <Bell className="w-3 h-3" />
                  <span>
                    {alertsSummary.total_alerts === 0
                      ? '0 Active Alerts'
                      : `${alertsSummary.total_alerts} Alert${alertsSummary.total_alerts > 1 ? 's' : ''}`}
                  </span>
                </span>
              )}
            </div>
            <p className="text-xs text-slate-500 mt-1">
              Manage encrypted .edu v3 vault snapshots, SHA-256 verification, GFS retention pruning, guarded restoration,
              and ledger parity audits.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 self-start lg:self-auto">
          <ContextualHelpButton moduleKey="housekeeping" variant="pill" label="Housekeeping Help" />
          <ElementHelpTip
            title="Backup & Restore Governance"
            description="Always enable Edit Mode to create encrypted .edu v3 vault snapshots, verify cryptographic hashes, run sandbox drills, or execute retention pruning."
            moduleKey="housekeeping"
          />
          <button
            type="button"
            onClick={() => loadWorkspaceData()}
            disabled={loading}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-700 text-xs font-semibold transition-colors"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            <span>Refresh Telemetry</span>
          </button>
        </div>
      </div>

      {/* Rule 010 Global View-First EditModeBar */}
      <EditModeBar
        scope="system:housekeeping"
        title="Housekeeping & Database Operations"
        requiredPermission={isHousekeepingRole ? undefined : 'system:housekeeping'}
      />

      {/* Navigation Tabs */}
      <div className="bg-white border border-slate-200 rounded-2xl p-1.5 shadow-2xs flex flex-wrap gap-1">
        {TAB_CONFIG.map((tab) => {
          const Icon = tab.icon
          const isActive = activeTab === tab.id
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => handleTabChange(tab.id)}
              className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold transition-all ${
                isActive
                  ? 'bg-primary-600 text-white shadow-sm'
                  : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
              }`}
            >
              <Icon className="w-4 h-4" />
              <span>{tab.label}</span>
            </button>
          )
        })}
      </div>

      {loading && !overview ? (
        <div className="bg-white border border-slate-200 rounded-2xl p-12 text-center text-sm text-slate-500">
          Loading Data Vault telemetry and encrypted backup catalog...
        </div>
      ) : null}

      {/* ─── TAB 1: OVERVIEW & HEALTH ───────────────────────────────────────── */}
      {activeTab === 'overview' && overview && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
            <div className="bg-white border border-slate-200 rounded-2xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-xs text-slate-500 font-medium">
                <span>Live Database Footprint</span>
                <Server className="w-4 h-4 text-indigo-600" />
              </div>
              <div className="mt-2 text-2xl font-bold text-slate-900">{overview.database.size_pretty}</div>
              <div className="mt-1 text-[11px] text-slate-500 font-mono">
                {overview.database.name} @ {overview.database.host}
              </div>
            </div>

            <div className="bg-white border border-slate-200 rounded-2xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-xs text-slate-500 font-medium">
                <span>Verified Backup Archives</span>
                <ShieldCheck className="w-4 h-4 text-emerald-600" />
              </div>
              <div className="mt-2 text-2xl font-bold text-slate-900">
                {overview.backups_summary.verified_count} / {overview.backups_summary.total_count}
              </div>
              <div className="mt-1 text-[11px] text-slate-500">
                Total Archive Storage: {overview.backups_summary.total_size_human}
              </div>
            </div>

            <div className="bg-white border border-slate-200 rounded-2xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-xs text-slate-500 font-medium">
                <span>Connections & Tuple Bloat</span>
                <Activity className="w-4 h-4 text-sky-600" />
              </div>
              <div className="mt-2 text-2xl font-bold text-slate-900">
                {overview.database.active_connections} / {overview.database.total_connections}
              </div>
              <div className="mt-1 text-[11px] text-slate-500">
                Dead tuples (Top 15 tables): {overview.database.dead_tuples_top15.toLocaleString()}
              </div>
            </div>

            <div className="bg-white border border-slate-200 rounded-2xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-xs text-slate-500 font-medium">
                <span>Active GFS Schedule</span>
                <Clock className="w-4 h-4 text-amber-600" />
              </div>
              <div className="mt-2 text-2xl font-bold text-slate-900 capitalize">
                {overview.policy.backup_frequency} @ {overview.policy.backup_time}
              </div>
              <div className="mt-1 text-[11px] text-slate-500">
                Retention: {overview.policy.retain_daily}D / {overview.policy.retain_weekly}W /{' '}
                {overview.policy.retain_monthly}M
              </div>
            </div>
          </div>

          {/* Latest Backup Health Strip */}
          <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-2xs flex flex-col md:flex-row md:items-center md:justify-between gap-4">
            <div className="space-y-1">
              <div className="text-xs font-bold text-slate-500 uppercase tracking-wider">Latest Recorded Snapshot</div>
              <div className="text-sm font-bold text-slate-900 font-mono">
                {overview.backups_summary.last_backup_file || 'No snapshot taken yet'}
              </div>
              <div className="text-xs text-slate-500">
                Captured: {formatDateTime(overview.backups_summary.last_backup_date)} · Last VACUUM:{' '}
                {formatDateTime(overview.policy.last_vacuum_at)}
              </div>
            </div>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => handleTabChange('backups')}
                className="px-3.5 py-2 rounded-xl bg-primary-600 hover:bg-primary-700 text-white text-xs font-semibold inline-flex items-center gap-1.5"
              >
                <Database className="w-3.5 h-3.5" />
                <span>Manage Backups</span>
              </button>
              <button
                type="button"
                onClick={() => handleTabChange('restore')}
                className="px-3.5 py-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-700 text-xs font-semibold inline-flex items-center gap-1.5"
              >
                <Play className="w-3.5 h-3.5 text-emerald-600" />
                <span>Sandbox Restore Drill</span>
              </button>
              <button
                type="button"
                onClick={() => handleTabChange('maintenance')}
                className="px-3.5 py-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-700 text-xs font-semibold inline-flex items-center gap-1.5"
              >
                <ShieldCheck className="w-3.5 h-3.5 text-indigo-600" />
                <span>Ledger & VACUUM</span>
              </button>
            </div>
          </div>

          {/* Proactive Health Alerts & Host Disk Capacity */}
          {(alertsSummary || storageTelemetry) && (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
              <div className="lg:col-span-2 bg-white border border-slate-200 rounded-2xl p-5 shadow-2xs space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                    <Bell className="w-4 h-4 text-amber-600" />
                    <span>Proactive Health & Backup Alerts</span>
                  </h2>
                  <LockedButton
                    isEditMode={isEditMode}
                    isAuthorized={canManage}
                    disabled={dispatchingAlert}
                    onClick={handleDispatchAlertEmail}
                    icon={Mail}
                    variant="secondary"
                    size="xs"
                  >
                    {dispatchingAlert ? 'Sending Digest...' : 'Send Digest Email'}
                  </LockedButton>
                </div>

                {lastAlertDispatch && (
                  <div className="bg-sky-50 border border-sky-200 rounded-xl px-3 py-2 text-xs text-sky-900">
                    Alert digest sent to <strong>{lastAlertDispatch.recipient}</strong> ({lastAlertDispatch.status} ·
                    ref: <code className="font-mono">{lastAlertDispatch.reference}</code>)
                  </div>
                )}

                {!alertsSummary || alertsSummary.items.length === 0 ? (
                  <div className="bg-emerald-50 border border-emerald-200 rounded-xl p-3.5 text-xs text-emerald-900 flex items-center gap-2">
                    <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
                    <span>All backup freshness, verification, disk capacity, and bloat thresholds are healthy.</span>
                  </div>
                ) : (
                  <div className="space-y-2">
                    {alertsSummary.items.map((al) => (
                      <div
                        key={al.id}
                        className={`border rounded-xl p-3 text-xs flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 ${
                          al.severity === 'critical'
                            ? 'bg-rose-50 border-rose-200 text-rose-950'
                            : al.severity === 'warning'
                            ? 'bg-amber-50 border-amber-200 text-amber-950'
                            : 'bg-sky-50 border-sky-200 text-sky-950'
                        }`}
                      >
                        <div>
                          <div className="font-bold flex items-center gap-1.5">
                            <span className="uppercase text-[10px] px-1.5 py-0.5 rounded bg-white/70 border border-current/20">
                              {al.severity}
                            </span>
                            <span>{al.title}</span>
                          </div>
                          <div className="text-[11px] opacity-90 mt-0.5">{al.detail}</div>
                        </div>
                        <button
                          type="button"
                          onClick={() => handleTabChange(al.recommended_tab as HousekeepingTab)}
                          className="px-2.5 py-1 rounded-lg bg-white/80 hover:bg-white border border-current/20 text-[11px] font-semibold shrink-0 self-start sm:self-auto"
                        >
                          Inspect →
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {storageTelemetry && (
                <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-2xs flex flex-col justify-between space-y-3">
                  <div className="space-y-2">
                    <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                      <HardDrive className="w-4 h-4 text-emerald-600" />
                      <span>Backup Volume Storage</span>
                    </h2>
                    <div className="text-2xl font-bold text-slate-900">
                      {storageTelemetry.disk.free_human}{' '}
                      <span className="text-xs font-semibold text-slate-500">
                        free ({storageTelemetry.disk.free_percent}%)
                      </span>
                    </div>
                    <div className="w-full bg-slate-100 rounded-full h-2 overflow-hidden">
                      <div
                        className={`h-full rounded-full ${
                          storageTelemetry.disk.free_percent < 10 ? 'bg-rose-600' : 'bg-emerald-600'
                        }`}
                        style={{ width: `${Math.min(100, Math.max(2, storageTelemetry.disk.used_percent))}%` }}
                      />
                    </div>
                    <div className="text-[11px] text-slate-500">
                      Total Volume: {storageTelemetry.disk.total_human}
                    </div>
                  </div>

                  <div className="pt-2 border-t border-slate-100 text-[11px] text-slate-600 space-y-1">
                    <div className="flex justify-between">
                      <span>EduOS (.edu) Archives:</span>
                      <strong className="font-mono">{storageTelemetry.breakdown.edu_count}</strong>
                    </div>
                    <div className="flex justify-between">
                      <span>Log (.jsonl.gz) Archives:</span>
                      <strong className="font-mono">{storageTelemetry.breakdown.log_archive_count}</strong>
                    </div>
                    <div className="flex justify-between">
                      <span>Orphan / Temp Files:</span>
                      <strong className="font-mono">{storageTelemetry.breakdown.orphan_count}</strong>
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Top 15 Tables Telemetry */}
          <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-2xs space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-bold text-slate-900">Top 15 Data Relations by Storage Footprint</h2>
              <span className="text-[11px] text-slate-500">Live Data Vault Storage Telemetry</span>
            </div>
            <div className="overflow-x-auto border border-slate-200 rounded-xl">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-200 text-slate-600 font-semibold">
                    <th className="px-4 py-2.5">Table Name</th>
                    <th className="px-4 py-2.5 text-right">Size</th>
                    <th className="px-4 py-2.5 text-right">Live Rows</th>
                    <th className="px-4 py-2.5 text-right">Dead Tuples</th>
                    <th className="px-4 py-2.5">Last Vacuum</th>
                    <th className="px-4 py-2.5">Last Analyze</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {overview.top_tables.map((t) => (
                    <tr key={t.table_name} className="hover:bg-slate-50">
                      <td className="px-4 py-2 font-mono font-semibold text-slate-800">{t.table_name}</td>
                      <td className="px-4 py-2 text-right font-mono text-slate-700">{t.size_pretty}</td>
                      <td className="px-4 py-2 text-right font-mono text-slate-700">{t.live_rows.toLocaleString()}</td>
                      <td className="px-4 py-2 text-right font-mono">
                        <span className={t.dead_tuples > 500 ? 'text-amber-700 font-semibold' : 'text-slate-600'}>
                          {t.dead_tuples.toLocaleString()}
                        </span>
                      </td>
                      <td className="px-4 py-2 text-slate-500">{formatDateTime(t.last_vacuum)}</td>
                      <td className="px-4 py-2 text-slate-500">{formatDateTime(t.last_analyze)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* ─── TAB 2: DATABASE BACKUPS ────────────────────────────────────────── */}
      {activeTab === 'backups' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
            {/* Create Backup Form */}
            <form
              onSubmit={handleCreateBackup}
              className="lg:col-span-2 bg-white border border-slate-200 rounded-2xl p-5 shadow-2xs space-y-4"
            >
              <div className="flex items-center justify-between border-b border-slate-100 pb-3">
                <div>
                  <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                    <Database className="w-4 h-4 text-primary-600" />
                    <span>Create On-Demand Verified Backup</span>
                  </h2>
                  <p className="text-xs text-slate-500 mt-0.5">
                    Creates an identity-bound AES-256-GCM encrypted .edu v3 snapshot and verifies cryptographic integrity immediately.
                  </p>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Snapshot Label</label>
                  <input
                    type="text"
                    value={backupLabel}
                    onChange={(e) => setBackupLabel(e.target.value)}
                    disabled={!isEditMode}
                    placeholder="e.g. manual, pre_upgrade"
                    maxLength={40}
                    className="w-full px-3 py-2 text-xs rounded-xl border border-slate-300 bg-white disabled:bg-slate-50 focus:outline-none focus:ring-2 focus:ring-primary-500"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Archive Format</label>
                  <select
                    value={backupFormat}
                    onChange={(e) => setBackupFormat(e.target.value as 'edu')}
                    disabled={!isEditMode}
                    className="w-full px-3 py-2 text-xs rounded-xl border border-slate-300 bg-white disabled:bg-slate-50 focus:outline-none focus:ring-2 focus:ring-primary-500"
                  >
                    <option value="edu">PrathamOne Encrypted Vault (.edu v3 · Identity-Bound)</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Optional Offsite / Mirror Path
                  </label>
                  <input
                    type="text"
                    value={mirrorDirOverride}
                    onChange={(e) => setMirrorDirOverride(e.target.value)}
                    disabled={!isEditMode || !canManage}
                    placeholder="Optional approved mirror/ sub-folder (or configure Multi-Path below)"
                    className="w-full px-3 py-2 text-xs rounded-xl border border-slate-300 bg-white disabled:bg-slate-50 focus:outline-none focus:ring-2 focus:ring-primary-500"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Operator Notes</label>
                  <input
                    type="text"
                    value={backupNotes}
                    onChange={(e) => setBackupNotes(e.target.value)}
                    disabled={!isEditMode}
                    placeholder="Reason or milestone tag"
                    maxLength={250}
                    className="w-full px-3 py-2 text-xs rounded-xl border border-slate-300 bg-white disabled:bg-slate-50 focus:outline-none focus:ring-2 focus:ring-primary-500"
                  />
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
                <span className="text-[11px] text-slate-500">
                  Saved as self-contained encrypted .edu v3 package in <code className="font-mono">backups/</code>.
                </span>
                <LockedButton
                  isEditMode={isEditMode}
                  isAuthorized={canCreateBackup}
                  disabled={creatingBackup}
                  type="submit"
                  onClick={() => undefined}
                  icon={Database}
                  variant="primary"
                  size="sm"
                >
                  {creatingBackup ? 'Creating & Verifying...' : 'Create Verified Backup'}
                </LockedButton>
              </div>
            </form>

            {/* Upload & GFS Prune Card */}
            <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-2xs flex flex-col justify-between space-y-4">
              <div className="space-y-3">
                <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                  <Upload className="w-4 h-4 text-indigo-600" />
                  <span>Import & Retention Control</span>
                </h2>
                <p className="text-xs text-slate-500">
                  Supports <code className="font-mono">.edu</code> v3 identity-bound packages and Admin-only legacy{' '}
                  <code className="font-mono">.edu</code> archives; raw <code className="font-mono">.dump</code> and{' '}
                  <code className="font-mono">.sql</code> uploads are blocked.
                </p>

                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".edu"
                  onChange={handleUploadFileChange}
                  className="hidden"
                />
                <LockedButton
                  isEditMode={isEditMode}
                  isAuthorized={canManage}
                  disabled={uploading}
                  onClick={() => fileInputRef.current?.click()}
                  icon={Upload}
                  variant="secondary"
                  size="sm"
                  className="w-full justify-center"
                >
                  {uploading ? 'Validating Upload...' : 'Upload .edu Backup'}
                </LockedButton>
                <button
                  type="button"
                  onClick={() => navigate('/backup-restore')}
                  className="w-full py-1.5 px-3 rounded-xl border border-indigo-200 bg-indigo-50/70 hover:bg-indigo-100 text-indigo-700 text-xs font-semibold transition-colors"
                >
                  Open .edu v3 Identity Restore Wizard →
                </button>
              </div>

              <div className="pt-3 border-t border-slate-100 space-y-2">
                <div className="text-xs font-semibold text-slate-700">
                  GFS Policy: {policyForm.retain_daily} Daily · {policyForm.retain_weekly} Weekly ·{' '}
                  {policyForm.retain_monthly} Monthly
                </div>
                <p className="text-[11px] text-slate-500">
                  Newest archive, legacy snapshots, and 48h pre-restore safety snapshots are always preserved.
                </p>
                <LockedButton
                  isEditMode={isEditMode}
                  isAuthorized={canManage}
                  disabled={pruning}
                  onClick={handlePruneBackups}
                  icon={Trash2}
                  variant="outline"
                  size="sm"
                  className="w-full justify-center"
                >
                  {pruning ? 'Pruning Expired...' : 'Prune Expired Backups'}
                </LockedButton>
              </div>
            </div>
          </div>

          {lastCreatedBackup && (
            <div className="bg-emerald-50 border border-emerald-200 rounded-2xl p-4 text-xs text-emerald-900 flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2 flex-wrap">
                <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
                <span>
                  Created <strong className="font-mono">{lastCreatedBackup.filename}</strong> ·{' '}
                  <span className="font-semibold">AES-256-GCM Encrypted · Identity-Bound</span> (
                  {(lastCreatedBackup.size_bytes / 1024).toFixed(1)} KB, {lastCreatedBackup.toc_entries} objects verified, SHA-256{' '}
                  <code className="font-mono">{lastCreatedBackup.sha256.slice(0, 16)}...</code>)
                </span>
              </div>
              <button
                type="button"
                onClick={() => setLastCreatedBackup(null)}
                className="text-emerald-700 hover:text-emerald-900 font-semibold"
              >
                Dismiss
              </button>
            </div>
          )}

          {lastVerification && (
            <div
              className={`border rounded-2xl p-4 text-xs flex flex-wrap items-center justify-between gap-3 ${
                lastVerification.verified
                  ? 'bg-sky-50 border-sky-200 text-sky-900'
                  : 'bg-amber-50 border-amber-200 text-amber-900'
              }`}
            >
              <div className="flex items-center gap-2">
                <FileCheck2 className="w-4 h-4 shrink-0" />
                <span>
                  Verification of <strong className="font-mono">{lastVerification.filename}</strong>:{' '}
                  {lastVerification.detail} (Checksum match: {lastVerification.checksum_match ? 'YES' : 'NO'})
                </span>
              </div>
              <button
                type="button"
                onClick={() => setLastVerification(null)}
                className="font-semibold underline"
              >
                Dismiss
              </button>
            </div>
          )}

          {/* Multi-Path Backup Destinations & Cloud Sync Card */}
          <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-2xs space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-100 pb-3">
              <div>
                <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                  <FolderSync className="w-4 h-4 text-primary-600" />
                  <span>Multi-Path Backup Destinations & Cloud Sync</span>
                </h2>
                <p className="text-xs text-slate-500 mt-0.5">
                  Industry standard 3-2-1 backup replication: mirror verified .edu packages simultaneously across secondary local disks, office NAS network shares, Google Drive, or Cloudflare R2 / AWS S3.
                </p>
              </div>

              <div className="flex items-center gap-2">
                {destinations.length > 0 && (
                  <LockedButton
                    isEditMode={isEditMode}
                    isAuthorized={canManage}
                    disabled={dispatchingDestId !== null}
                    onClick={() => handleDispatchToDestinations()}
                    icon={RefreshCw}
                    variant="outline"
                    size="sm"
                  >
                    {dispatchingDestId === 'all' ? 'Replicating...' : 'Sync Now'}
                  </LockedButton>
                )}
                <LockedButton
                  isEditMode={isEditMode}
                  isAuthorized={canManage}
                  onClick={() => handleOpenAddDestination('local_path')}
                  icon={Plus}
                  variant="primary"
                  size="sm"
                >
                  Add Destination
                </LockedButton>
              </div>
            </div>

            {lastDispatchResult && (
              <div className="bg-emerald-50 border border-emerald-200 rounded-xl p-3 text-xs text-emerald-950 flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
                  <span>
                    Replicated <strong>{lastDispatchResult.filename}</strong> to {lastDispatchResult.dispatched_count} destination(s).
                  </span>
                </div>
                <button
                  type="button"
                  onClick={() => setLastDispatchResult(null)}
                  className="font-semibold underline text-emerald-800 hover:text-emerald-950"
                >
                  Dismiss
                </button>
              </div>
            )}

            {destinations.length === 0 ? (
              <div className="bg-slate-50 border border-slate-200/80 rounded-2xl p-6 text-center space-y-4">
                <div className="max-w-md mx-auto space-y-1">
                  <div className="inline-flex p-3 rounded-2xl bg-primary-50 text-primary-600 mb-1">
                    <Cloud className="w-6 h-6" />
                  </div>
                  <h3 className="text-sm font-bold text-slate-900">Zero Secondary Backup Paths Registered</h3>
                  <p className="text-xs text-slate-500">
                    Your database currently writes backups only to the local drive. Click a preset below to register a secondary location and protect against local drive failures or ransomware:
                  </p>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 max-w-4xl mx-auto pt-2">
                  <button
                    type="button"
                    onClick={() => handleOpenAddDestination('local_path')}
                    className="p-3.5 rounded-xl border border-slate-200 bg-white hover:border-primary-500 hover:shadow-xs transition text-left space-y-1.5 group"
                  >
                    <div className="flex items-center gap-2 text-slate-900 font-bold text-xs group-hover:text-primary-600">
                      <HardDrive className="w-4 h-4 text-slate-600 group-hover:text-primary-600" />
                      <span>Secondary Disk / USB</span>
                    </div>
                    <p className="text-[11px] text-slate-500 leading-tight">
                      Fast local mirroring to drive D:\ or attached external USB storage.
                    </p>
                  </button>

                  <button
                    type="button"
                    onClick={() => handleOpenAddDestination('network_share')}
                    className="p-3.5 rounded-xl border border-slate-200 bg-white hover:border-primary-500 hover:shadow-xs transition text-left space-y-1.5 group"
                  >
                    <div className="flex items-center gap-2 text-slate-900 font-bold text-xs group-hover:text-primary-600">
                      <Network className="w-4 h-4 text-emerald-600" />
                      <span>Office Network NAS</span>
                    </div>
                    <p className="text-[11px] text-slate-500 leading-tight">
                      High-speed Gigabit LAN copy to Synology, QNAP, or Windows SMB UNC share.
                    </p>
                  </button>

                  <button
                    type="button"
                    onClick={() => handleOpenAddDestination('gdrive_sync')}
                    className="p-3.5 rounded-xl border border-slate-200 bg-white hover:border-primary-500 hover:shadow-xs transition text-left space-y-1.5 group"
                  >
                    <div className="flex items-center gap-2 text-slate-900 font-bold text-xs group-hover:text-primary-600">
                      <Laptop className="w-4 h-4 text-sky-600" />
                      <span>Google Drive (Desktop)</span>
                    </div>
                    <p className="text-[11px] text-slate-500 leading-tight">
                      Zero-API sync using Google Drive client. Accessible from mobile phone app!
                    </p>
                  </button>

                  <button
                    type="button"
                    onClick={() => handleOpenAddDestination('s3_compatible')}
                    className="p-3.5 rounded-xl border border-slate-200 bg-white hover:border-primary-500 hover:shadow-xs transition text-left space-y-1.5 group"
                  >
                    <div className="flex items-center gap-2 text-slate-900 font-bold text-xs group-hover:text-primary-600">
                      <Cloud className="w-4 h-4 text-purple-600" />
                      <span>Cloudflare R2 / S3</span>
                    </div>
                    <p className="text-[11px] text-slate-500 leading-tight">
                      Offsite immutable cloud vault with $0 egress restore fees and S3 API.
                    </p>
                  </button>
                </div>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {destinations.map((dest) => {
                  const testRes = inlineTestResults[dest.id]
                  const isTesting = testingDestinationId === dest.id
                  const typeMeta = {
                    local_path: { label: 'Local / USB Drive', icon: HardDrive, color: 'text-slate-700 bg-slate-100' },
                    network_share: { label: 'Network UNC (NAS)', icon: Network, color: 'text-emerald-700 bg-emerald-100' },
                    gdrive_sync: { label: 'Google Drive Sync', icon: Laptop, color: 'text-sky-700 bg-sky-100' },
                    s3_compatible: { label: 'Cloudflare R2 / S3', icon: Cloud, color: 'text-purple-700 bg-purple-100' },
                  }[dest.type] || { label: dest.type, icon: HardDrive, color: 'text-slate-700 bg-slate-100' }
                  const IconComp = typeMeta.icon

                  return (
                    <div
                      key={dest.id}
                      className={`border rounded-2xl p-4 flex flex-col justify-between space-y-3 transition ${
                        !dest.is_enabled
                          ? 'bg-slate-50/60 border-slate-200 opacity-70'
                          : dest.last_sync_status === 'failed'
                          ? 'bg-rose-50/30 border-rose-200'
                          : 'bg-white border-slate-200 shadow-2xs hover:border-primary-300'
                      }`}
                    >
                      <div className="space-y-2">
                        <div className="flex items-start justify-between gap-2">
                          <div className="flex items-center gap-2">
                            <span className={`p-1.5 rounded-lg ${typeMeta.color}`}>
                              <IconComp className="w-4 h-4" />
                            </span>
                            <div>
                              <h4 className="text-xs font-bold text-slate-900 leading-snug">{dest.name}</h4>
                              <span className="text-[10px] text-slate-500 font-medium">{typeMeta.label}</span>
                            </div>
                          </div>

                          <span
                            className={`text-[10px] font-semibold px-2 py-0.5 rounded-full inline-flex items-center gap-1 ${
                              !dest.is_enabled
                                ? 'bg-slate-100 text-slate-600'
                                : dest.last_sync_status === 'success'
                                ? 'bg-emerald-100 text-emerald-800'
                                : dest.last_sync_status === 'failed'
                                ? 'bg-rose-100 text-rose-800'
                                : 'bg-amber-100 text-amber-800'
                            }`}
                          >
                            <span
                              className={`w-1.5 h-1.5 rounded-full ${
                                !dest.is_enabled
                                  ? 'bg-slate-400'
                                  : dest.last_sync_status === 'success'
                                  ? 'bg-emerald-600'
                                  : dest.last_sync_status === 'failed'
                                  ? 'bg-rose-600'
                                  : 'bg-amber-600'
                              }`}
                            />
                            <span>
                              {!dest.is_enabled
                                ? 'Paused'
                                : dest.last_sync_status === 'success'
                                ? 'Active & Synced'
                                : dest.last_sync_status === 'failed'
                                ? 'Sync Error'
                                : 'Ready'}
                            </span>
                          </span>
                        </div>

                        <div className="bg-slate-50 border border-slate-200/70 rounded-xl px-2.5 py-1.5 font-mono text-[11px] text-slate-700 truncate">
                          {dest.path || dest.bucket_name ? (
                            <span>{dest.path || `s3://${dest.bucket_name}`}</span>
                          ) : (
                            <span className="text-slate-400 italic">No path configured</span>
                          )}
                        </div>

                        <div className="grid grid-cols-2 gap-2 text-[10px] text-slate-500 pt-0.5">
                          <div>
                            Retention: <strong className="text-slate-700">{dest.retention_days} days</strong>
                          </div>
                          <div className="text-right truncate">
                            Synced:{' '}
                            <strong className="text-slate-700">
                              {dest.last_sync_time ? formatDateTime(dest.last_sync_time) : 'Never'}
                            </strong>
                          </div>
                        </div>

                        {dest.last_error && (
                          <div className="bg-rose-50 border border-rose-200 rounded-lg p-2 text-[11px] text-rose-800">
                            <strong>Sync Alert:</strong> {dest.last_error}
                          </div>
                        )}

                        {testRes && (
                          <div
                            className={`border rounded-lg p-2 text-[11px] ${
                              testRes.success
                                ? 'bg-emerald-50 border-emerald-200 text-emerald-900'
                                : 'bg-rose-50 border-rose-200 text-rose-900'
                            }`}
                          >
                            <div className="font-semibold flex items-center gap-1">
                              {testRes.success ? (
                                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 shrink-0" />
                              ) : (
                                <AlertTriangle className="w-3.5 h-3.5 text-rose-600 shrink-0" />
                              )}
                              <span>{testRes.success ? 'Probe Verified' : 'Probe Failed'}</span>
                            </div>
                            <div className="text-[10px] opacity-90 mt-0.5">{testRes.message}</div>
                          </div>
                        )}
                      </div>

                      <div className="flex items-center justify-between gap-1 pt-2 border-t border-slate-100">
                        <button
                          type="button"
                          disabled={isTesting}
                          onClick={() => handleTestInlineDestination(dest)}
                          className="px-2.5 py-1 rounded-lg border border-slate-200 hover:bg-slate-50 text-[11px] font-semibold text-slate-700 inline-flex items-center gap-1 disabled:opacity-50"
                        >
                          <Activity className={`w-3 h-3 ${isTesting ? 'animate-spin text-primary-600' : 'text-slate-500'}`} />
                          <span>{isTesting ? 'Probing...' : 'Test Path'}</span>
                        </button>

                        <div className="flex items-center gap-1">
                          <LockedButton
                            isEditMode={isEditMode}
                            isAuthorized={canManage}
                            onClick={() => handleToggleDestination(dest)}
                            variant="ghost"
                            size="xs"
                          >
                            <Radio className={`w-3.5 h-3.5 ${dest.is_enabled ? 'text-emerald-600' : 'text-slate-400'}`} />
                          </LockedButton>

                          <LockedButton
                            isEditMode={isEditMode}
                            isAuthorized={canManage}
                            onClick={() => handleOpenEditDestination(dest)}
                            variant="ghost"
                            size="xs"
                          >
                            <Edit3 className="w-3.5 h-3.5 text-slate-600" />
                          </LockedButton>

                          <LockedButton
                            isEditMode={isEditMode}
                            isAuthorized={canManage}
                            onClick={() => handleDeleteDestination(dest)}
                            variant="ghost"
                            size="xs"
                            className="text-rose-600 hover:text-rose-700 hover:bg-rose-50"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </LockedButton>
                        </div>
                      </div>
                    </div>
                  )
                })}
              </div>
            )}
          </div>

          {/* Backups Catalog Table */}
          <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-2xs space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-bold text-slate-900">Available Backup Archives ({backups.length})</h2>
              <span className="text-[11px] text-slate-500">Includes managed backups/ and legacy data/backups/</span>
            </div>
            <div className="overflow-x-auto border border-slate-200 rounded-xl">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-200 text-slate-600 font-semibold">
                    <th className="px-4 py-2.5">Archive Filename</th>
                    <th className="px-4 py-2.5">Source / Format</th>
                    <th className="px-4 py-2.5 text-right">Size</th>
                    <th className="px-4 py-2.5">Created</th>
                    <th className="px-4 py-2.5">SHA-256 & Verification</th>
                    <th className="px-4 py-2.5 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {backups.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="px-4 py-8 text-center text-slate-500">
                        No backup archives found yet. Switch on Edit Mode above and create your first verified backup.
                      </td>
                    </tr>
                  ) : (
                    backups.map((b) => {
                      const key = `${b.source}::${b.filename}`
                      const isVerifying = verifyingKey === key
                      return (
                        <tr key={key} className="hover:bg-slate-50">
                          <td className="px-4 py-2.5">
                            <div className="font-mono font-semibold text-slate-900">{b.filename}</div>
                            <div className="text-[11px] text-slate-500">
                              Label: <span className="font-medium text-slate-700">{b.label}</span>
                              {b.notes ? ` · ${b.notes}` : ''}
                            </div>
                          </td>
                          <td className="px-4 py-2.5 space-y-1">
                            <div>
                              <span
                                className={`inline-block px-2 py-0.5 rounded-full text-[10px] font-semibold ${
                                  b.source === 'backups'
                                    ? 'bg-indigo-50 text-indigo-700 border border-indigo-200'
                                    : 'bg-slate-100 text-slate-700 border border-slate-200'
                                }`}
                              >
                                {b.source === 'backups' ? 'Managed backups/' : 'Legacy data/backups/'}
                              </span>
                            </div>
                            <div className="text-[11px] text-slate-500">
                              {b.format === 'edu_v3'
                                ? 'PrathamOne Encrypted Vault (.edu v3 · AES-256-GCM)'
                                : 'Legacy Encrypted Vault (.edu)'}
                            </div>
                          </td>
                          <td className="px-4 py-2.5 text-right font-mono text-slate-700">{b.size_human}</td>
                          <td className="px-4 py-2.5">
                            <div className="text-slate-800">{formatDateTime(b.created_at)}</div>
                            <div className="text-[11px] text-slate-500">by {b.created_by}</div>
                          </td>
                          <td className="px-4 py-2.5">
                            <div className="flex items-center gap-1.5">
                              {b.verified ? (
                                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
                                  <CheckCircle2 className="w-3 h-3" />
                                  Verified
                                </span>
                              ) : (
                                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-amber-50 text-amber-700 border border-amber-200">
                                  <AlertTriangle className="w-3 h-3" />
                                  Unverified
                                </span>
                              )}
                            </div>
                            {b.sha256 ? (
                              <button
                                type="button"
                                onClick={() => copyText(b.sha256!, 'SHA-256')}
                                className="mt-1 inline-flex items-center gap-1 font-mono text-[10px] text-slate-500 hover:text-slate-800"
                                title="Copy full SHA-256 digest"
                              >
                                <span>{b.sha256.slice(0, 14)}...</span>
                                <Copy className="w-2.5 h-2.5" />
                              </button>
                            ) : (
                              <div className="mt-1 text-[10px] text-slate-400">No digest yet</div>
                            )}
                          </td>
                          <td className="px-4 py-2.5">
                            <div className="flex items-center justify-end gap-1.5">
                              <LockedButton
                                isEditMode={isEditMode}
                                isAuthorized={canManage}
                                disabled={isVerifying}
                                onClick={() => handleVerifyBackup(b)}
                                icon={ShieldCheck}
                                variant="secondary"
                                size="xs"
                              >
                                {isVerifying ? 'Checking...' : 'Verify'}
                              </LockedButton>
                              <button
                                type="button"
                                onClick={() => handleDownloadBackup(b)}
                                disabled={!canManage}
                                title={canManage ? 'Download backup archive' : 'Admin or SysAdmin only'}
                                className="px-2.5 py-1 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-slate-700 text-xs font-semibold inline-flex items-center gap-1 disabled:cursor-not-allowed disabled:opacity-50"
                              >
                                <Download className="w-3 h-3" />
                                <span>Download</span>
                              </button>
                              <button
                                type="button"
                                onClick={() => {
                                  setSelectedArchiveKey(key)
                                  handleTabChange('restore')
                                }}
                                className="px-2.5 py-1 rounded-lg border border-indigo-200 bg-indigo-50 hover:bg-indigo-100 text-indigo-700 text-xs font-semibold inline-flex items-center gap-1"
                              >
                                <RotateCcw className="w-3 h-3" />
                                <span>Drill / Restore</span>
                              </button>
                            </div>
                          </td>
                        </tr>
                      )
                    })
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* ─── TAB 3: RESTORE & SANDBOX DRILL ─────────────────────────────────── */}
      {activeTab === 'restore' && (
        <div className="space-y-6">
          {/* Archive Selection Card */}
          <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-2xs space-y-3">
            <label className="block text-xs font-bold text-slate-700">
              Select Target Archive for Drill or Restoration
            </label>
            <select
              value={selectedArchiveKey}
              onChange={(e) => setSelectedArchiveKey(e.target.value)}
              className="w-full px-3 py-2.5 text-xs font-mono rounded-xl border border-slate-300 bg-white focus:outline-none focus:ring-2 focus:ring-primary-500"
            >
              {backups.length === 0 && <option value="">No backups available</option>}
              {backups.map((b) => {
                const k = `${b.source}::${b.filename}`
                return (
                  <option key={k} value={k}>
                    [{b.source}] {b.filename} ({b.size_human}) {b.verified ? '✓ Verified' : '· Unverified'}
                  </option>
                )
              })}
            </select>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            {/* Step 1: Non-Destructive Sandbox Restore Drill */}
            <div className="bg-white border border-emerald-200 rounded-2xl p-5 shadow-2xs flex flex-col justify-between space-y-4">
              <div className="space-y-2">
                <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 text-[11px] font-bold">
                  <ShieldCheck className="w-3.5 h-3.5" />
                  <span>SAFE · NON-DESTRUCTIVE</span>
                </div>
                <h2 className="text-base font-bold text-slate-900">1. Sandbox Restore Verification Drill</h2>
                <p className="text-xs text-slate-600 leading-relaxed">
                  Restores the selected encrypted vault archive into a uniquely named temporary sandbox that is removed
                  after the drill, upgrades schema integrity, verifies table &amp; student counts, and runs the SSOT
                  financial ledger reconciliation audit — without modifying production data.
                </p>
              </div>

              {drillResult && (
                <div className="bg-emerald-50 border border-emerald-200 rounded-xl p-3.5 text-xs space-y-1 text-emerald-900">
                  <div className="font-bold flex items-center gap-1.5">
                    <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                    <span>Drill Passed on {drillResult.sandbox_db}</span>
                  </div>
                  <div>
                    Restored Tables: <strong>{drillResult.tables_restored}</strong> · Students:{' '}
                    <strong>{drillResult.students_restored}</strong>
                  </div>
                  <div>
                    Ledger Reconciled: <strong>{drillResult.is_reconciled ? 'PASS' : 'CHECK'}</strong> (Variance:{' '}
                    {drillResult.variance})
                  </div>
                  <div className="text-[11px] text-emerald-700">Verified: {formatDateTime(drillResult.verified_at)}</div>
                </div>
              )}

              <LockedButton
                isEditMode={isEditMode}
                isAuthorized={canManage}
                disabled={runningDrill || !selectedArchive}
                onClick={handleRunRestoreDrill}
                icon={Play}
                variant="primary"
                size="sm"
              >
                {runningDrill ? 'Running Sandbox Drill...' : 'Run Non-Destructive Sandbox Drill'}
              </LockedButton>
            </div>

            {/* Step 2: Guarded Live Restore */}
            <div className="bg-white border border-rose-200 rounded-2xl p-5 shadow-2xs flex flex-col justify-between space-y-4">
              <div className="space-y-2">
                <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-rose-50 text-rose-700 border border-rose-200 text-[11px] font-bold">
                  <AlertTriangle className="w-3.5 h-3.5" />
                  <span>DESTRUCTIVE · GUARDED PRODUCTION OVERWRITE</span>
                </div>
                <h2 className="text-base font-bold text-slate-900">2. Guarded Production Database Restore</h2>
                <p className="text-xs text-slate-600 leading-relaxed">
                  Replaces the active live PrathamOne Data Vault with the selected encrypted snapshot. Before restoring,
                  PrathamOne{' '}
                  <strong>automatically captures an encrypted pre-restore .edu v3 safety snapshot</strong>, upgrades
                  vault schema compatibility, logs a security{' '}
                  <code className="font-mono">AuditLog</code>, and runs financial reconciliation.
                </p>
              </div>

              {restoreResult && (
                <div className="bg-indigo-50 border border-indigo-200 rounded-xl p-3.5 text-xs space-y-1 text-indigo-900">
                  <div className="font-bold">Live Database Restored Successfully</div>
                  <div>
                    From: <code className="font-mono">{restoreResult.restored_from}</code> ({restoreResult.source})
                  </div>
                  <div>
                    Pre-Restore Safety Snapshot: <code className="font-mono">{restoreResult.safety_snapshot}</code>
                  </div>
                  <div>
                    Reconciled: <strong>{restoreResult.is_reconciled ? 'PASS' : 'CHECK'}</strong> (Variance:{' '}
                    {restoreResult.variance}, Broken Invoices: {restoreResult.broken_invoices})
                  </div>
                </div>
              )}

              <LockedButton
                isEditMode={isEditMode}
                isAuthorized={canManage}
                disabled={!selectedArchive}
                onClick={() => setRestoreModalOpen(true)}
                icon={RotateCcw}
                variant="danger"
                size="sm"
              >
                Execute Guarded Live Restore...
              </LockedButton>
            </div>
          </div>
        </div>
      )}

      {/* ─── TAB 4: MAINTENANCE & INTEGRITY ─────────────────────────────────── */}
      {activeTab === 'maintenance' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            {/* PostgreSQL VACUUM ANALYZE */}
            <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-2xs space-y-4">
              <div>
                <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                  <Wrench className="w-4 h-4 text-amber-600" />
                  <span>Data Vault Optimization (VACUUM ANALYZE)</span>
                </h2>
                <p className="text-xs text-slate-500 mt-1">
                  Reclaims dead tuple space and updates planner statistics cleanly without locking application reads.
                </p>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Target Scope</label>
                <select
                  value={selectedVacuumTable}
                  onChange={(e) => setSelectedVacuumTable(e.target.value)}
                  disabled={!isEditMode || !canManage}
                  className="w-full px-3 py-2 text-xs rounded-xl border border-slate-300 bg-white disabled:bg-slate-50"
                >
                  <option value="">All Database Tables (Full VACUUM ANALYZE)</option>
                  {overview?.top_tables.map((t) => (
                    <option key={t.table_name} value={t.table_name}>
                      {t.table_name} ({t.dead_tuples} dead tuples · {t.size_pretty})
                    </option>
                  ))}
                </select>
              </div>

              {vacuumResult && (
                <div className="bg-emerald-50 border border-emerald-200 rounded-xl p-3 text-xs text-emerald-900">
                  Executed <code className="font-mono font-bold">{vacuumResult.command}</code> at{' '}
                  {formatDateTime(vacuumResult.executed_at)}.
                </div>
              )}

              <LockedButton
                isEditMode={isEditMode}
                isAuthorized={canManage}
                disabled={runningVacuum}
                onClick={handleRunVacuum}
                icon={Wrench}
                variant="secondary"
                size="sm"
              >
                {runningVacuum ? 'Running VACUUM (ANALYZE)...' : 'Run VACUUM (ANALYZE)'}
              </LockedButton>
            </div>

            {/* SSOT Financial Ledger Parity Check */}
            <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-2xs space-y-4">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                    <ShieldCheck className="w-4 h-4 text-emerald-600" />
                    <span>SSOT Financial Ledger Parity Check</span>
                  </h2>
                  <p className="text-xs text-slate-500 mt-1">
                    Executes <code className="font-mono">FinancialGovernanceService.reconcile_financial_ledgers</code>{' '}
                    against live tables to confirm zero discrepancy across fee assessments, concessions, payments &
                    invoices.
                  </p>
                </div>
              </div>

              <button
                type="button"
                onClick={handleRunReconcile}
                disabled={runningReconcile}
                className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-60 text-white text-xs font-semibold inline-flex items-center gap-2"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${runningReconcile ? 'animate-spin' : ''}`} />
                <span>{runningReconcile ? 'Auditing Ledgers...' : 'Run Ledger Parity Audit'}</span>
              </button>

              {reconcileResult && (
                <div
                  className={`rounded-xl border p-4 text-xs space-y-2 ${
                    reconcileResult.is_reconciled
                      ? 'bg-emerald-50 border-emerald-200 text-emerald-950'
                      : 'bg-rose-50 border-rose-200 text-rose-950'
                  }`}
                >
                  <div className="flex items-center justify-between font-bold">
                    <span>Parity Status: {reconcileResult.is_reconciled ? 'PASS — ZERO VARIANCE' : 'DISCREPANCY DETECTED'}</span>
                    <span className="font-mono">Variance: {reconcileResult.ledger_audit.variance}</span>
                  </div>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 pt-1">
                    <div>
                      <div className="text-[10px] opacity-75">Gross Assessed</div>
                      <div className="font-mono font-bold">
                        {reconcileResult.currency.symbol}
                        {reconcileResult.ledger_audit.gross_assessed.toLocaleString()}
                      </div>
                    </div>
                    <div>
                      <div className="text-[10px] opacity-75">Net Invoiced</div>
                      <div className="font-mono font-bold">
                        {reconcileResult.currency.symbol}
                        {reconcileResult.ledger_audit.net_invoiced.toLocaleString()}
                      </div>
                    </div>
                    <div>
                      <div className="text-[10px] opacity-75">Total Collected</div>
                      <div className="font-mono font-bold">
                        {reconcileResult.currency.symbol}
                        {reconcileResult.ledger_audit.total_collected.toLocaleString()}
                      </div>
                    </div>
                    <div>
                      <div className="text-[10px] opacity-75">Outstanding</div>
                      <div className="font-mono font-bold">
                        {reconcileResult.currency.symbol}
                        {reconcileResult.ledger_audit.total_outstanding.toLocaleString()}
                      </div>
                    </div>
                  </div>
                  <div className="text-[11px] opacity-85">
                    Broken Invoices: {reconcileResult.broken_invoices.length} · Payment/Invoice Variance:{' '}
                    {reconcileResult.ledger_audit.payment_vs_invoice_variance}
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Storage Breakdown & Orphan Sidecar Cleanup + Log Archival Cleanup */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            {/* Storage Breakdown & Orphan Cleanup */}
            <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-2xs space-y-4">
              <div>
                <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                  <FolderMinus className="w-4 h-4 text-sky-600" />
                  <span>Storage Breakdown & Orphan File Cleanup</span>
                </h2>
                <p className="text-xs text-slate-500 mt-1">
                  Inspect backup volume capacity and safely remove orphaned legacy metadata or leftover temporary files with no matching archive.
                </p>
              </div>

              {storageTelemetry ? (
                <div className="bg-slate-50 border border-slate-200 rounded-xl p-3.5 text-xs space-y-2">
                  <div className="flex justify-between">
                    <span className="text-slate-600">Disk Free / Total:</span>
                    <strong className="font-mono text-slate-900">
                      {storageTelemetry.disk.free_human} / {storageTelemetry.disk.total_human} (
                      {storageTelemetry.disk.free_percent}%)
                    </strong>
                  </div>
                  <div className="grid grid-cols-2 gap-2 pt-1 text-[11px]">
                    <div>
                      EduOS (.edu): <strong>{storageTelemetry.breakdown.edu_count}</strong> (
                      {(storageTelemetry.breakdown.edu_bytes / 1024).toFixed(1)} KB)
                    </div>
                    <div>
                      Legacy Unencrypted: <strong>{storageTelemetry.breakdown.raw_dump_sql_count}</strong> (
                      {(storageTelemetry.breakdown.raw_dump_sql_bytes / (1024 * 1024)).toFixed(2)} MB)
                    </div>
                    <div>
                      Legacy (data/): <strong>{storageTelemetry.breakdown.legacy_count}</strong> (
                      {(storageTelemetry.breakdown.legacy_bytes / (1024 * 1024)).toFixed(2)} MB)
                    </div>
                    <div>
                      Orphans / Temp: <strong>{storageTelemetry.breakdown.orphan_count}</strong> (
                      {(storageTelemetry.breakdown.orphan_bytes / 1024).toFixed(1)} KB)
                    </div>
                  </div>
                </div>
              ) : (
                <div className="text-xs text-slate-500">Storage telemetry unavailable.</div>
              )}

              <LockedButton
                isEditMode={isEditMode}
                isAuthorized={canManage}
                disabled={cleaningOrphans}
                onClick={handleCleanOrphans}
                icon={FolderMinus}
                variant="outline"
                size="sm"
              >
                {cleaningOrphans ? 'Cleaning Orphans...' : 'Clean Orphan Sidecars & Temp Files'}
              </LockedButton>

              {storageTelemetry && storageTelemetry.log_archives.length > 0 && (
                <div className="pt-2 border-t border-slate-100 space-y-2">
                  <div className="text-xs font-bold text-slate-700">
                    Exported Log Archives ({storageTelemetry.log_archives.length})
                  </div>
                  <div className="space-y-1.5 max-h-36 overflow-y-auto">
                    {storageTelemetry.log_archives.map((arch) => (
                      <div
                        key={arch.filename}
                        className="flex items-center justify-between gap-2 bg-slate-50 border border-slate-200 rounded-lg px-2.5 py-1.5 text-[11px]"
                      >
                        <div className="truncate font-mono text-slate-800">
                          {arch.filename} <span className="text-slate-500">({arch.size_human})</span>
                        </div>
                        <button
                          type="button"
                          onClick={() => handleDownloadLogArchive(arch.filename)}
                          className="text-primary-600 hover:text-primary-800 font-semibold shrink-0 inline-flex items-center gap-1"
                        >
                          <Download className="w-3 h-3" />
                          <span>Download</span>
                        </button>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* Log Archival & Retention Cleanup */}
            <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-2xs space-y-4">
              <div>
                <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                  <Archive className="w-4 h-4 text-amber-600" />
                  <span>Log Archival & Retention Cleanup</span>
                </h2>
                <p className="text-xs text-slate-500 mt-1">
                  Exports eligible historical operational logs into gzipped{' '}
                  <code className="font-mono">.jsonl.gz</code> archives before purging.{' '}
                  <strong>Financial ledgers, FeeReceipts, SettingAuditLog & WARNING/CRITICAL audit records are permanently immune.</strong>
                </p>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Retention Window (min 7 days)</label>
                  <input
                    type="number"
                    min={7}
                    max={3650}
                    value={cleanupRetentionDays}
                    onChange={(e) => {
                      setCleanupRetentionDays(Number(e.target.value))
                      setCleanupPreview(null)
                    }}
                    disabled={loadingCleanupPreview || cleanupModalOpen || executingCleanup}
                    className="w-full px-3 py-1.5 rounded-xl border border-slate-300 bg-white"
                  />
                </div>
                <div className="space-y-1">
                  <div className="font-semibold text-slate-700">Categories</div>
                  {[
                    { id: 'navigation_activity', label: 'Navigation Telemetry' },
                    { id: 'expired_tokens', label: 'Expired Share Tokens' },
                    { id: 'communication_logs', label: 'Communication Dispatch Logs' },
                    { id: 'routine_audit_logs', label: 'Routine Info Audit Logs' },
                  ].map((cat) => (
                    <label key={cat.id} className="flex items-center gap-2 text-[11px] text-slate-700">
                      <input
                        type="checkbox"
                        checked={selectedCleanupCategories.includes(cat.id)}
                        disabled={loadingCleanupPreview || cleanupModalOpen || executingCleanup}
                        onChange={(e) => {
                          setSelectedCleanupCategories((prev) =>
                            e.target.checked ? [...prev, cat.id] : prev.filter((x) => x !== cat.id)
                          )
                          setCleanupPreview(null)
                        }}
                        className="rounded border-slate-300 text-primary-600"
                      />
                      <span>{cat.label}</span>
                    </label>
                  ))}
                </div>
              </div>

              {cleanupPreview && (
                <div className="bg-amber-50 border border-amber-200 rounded-xl p-3 text-xs space-y-1.5 text-amber-950">
                  <div className="font-bold">
                    Dry-Run Preview: {cleanupPreview.total_eligible.toLocaleString()} row(s) older than{' '}
                    {cleanupPreview.retention_days} days
                  </div>
                  <div className="grid grid-cols-2 gap-1 text-[11px]">
                    {cleanupPreview.categories.map((c) => (
                      <div key={c.category}>
                        {c.category}: <strong className="font-mono">{c.eligible_count.toLocaleString()}</strong>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {cleanupResult && (
                <div className="bg-emerald-50 border border-emerald-200 rounded-xl p-3 text-xs text-emerald-950">
                  Archived & purged <strong>{cleanupResult.total_purged.toLocaleString()}</strong> row(s) into{' '}
                  <strong>{cleanupResult.archived_files.length}</strong> <code className="font-mono">.jsonl.gz</code>{' '}
                  archive(s).
                </div>
              )}

              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => handlePreviewCleanup()}
                  disabled={loadingCleanupPreview || executingCleanup || selectedCleanupCategories.length === 0}
                  className="px-3.5 py-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-700 text-xs font-semibold inline-flex items-center gap-1.5"
                >
                  <Eye className="w-3.5 h-3.5" />
                  <span>{loadingCleanupPreview ? 'Counting...' : 'Dry-Run Preview'}</span>
                </button>
                <LockedButton
                  isEditMode={isEditMode}
                  isAuthorized={canManage}
                  disabled={
                    loadingCleanupPreview ||
                    executingCleanup ||
                    selectedCleanupCategories.length === 0
                  }
                  onClick={() => handlePreviewCleanup(true)}
                  icon={Archive}
                  variant="warning"
                  size="sm"
                >
                  Archive & Purge Eligible Logs...
                </LockedButton>
              </div>
            </div>
          </div>

          {/* Housekeeping Operation History */}
          <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-2xs space-y-3">
            <h2 className="text-sm font-bold text-slate-900">Housekeeping Operations & Audit Log</h2>
            <div className="overflow-x-auto border border-slate-200 rounded-xl">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-200 text-slate-600 font-semibold">
                    <th className="px-4 py-2.5">Timestamp</th>
                    <th className="px-4 py-2.5">Action</th>
                    <th className="px-4 py-2.5">Status</th>
                    <th className="px-4 py-2.5">Actor</th>
                    <th className="px-4 py-2.5">Details</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {history.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="px-4 py-6 text-center text-slate-500">
                        No housekeeping operations recorded yet.
                      </td>
                    </tr>
                  ) : (
                    history.map((ev, idx) => (
                      <tr key={`${ev.timestamp}-${idx}`} className="hover:bg-slate-50">
                        <td className="px-4 py-2 font-mono text-slate-500">{formatDateTime(ev.timestamp)}</td>
                        <td className="px-4 py-2 font-mono font-semibold text-slate-900">{ev.action}</td>
                        <td className="px-4 py-2">
                          <span
                            className={`px-2 py-0.5 rounded-full text-[10px] font-semibold ${
                              ev.status === 'success'
                                ? 'bg-emerald-50 text-emerald-700'
                                : 'bg-amber-50 text-amber-700'
                            }`}
                          >
                            {ev.status}
                          </span>
                        </td>
                        <td className="px-4 py-2 text-slate-700">{ev.actor || 'system'}</td>
                        <td className="px-4 py-2 text-slate-600 font-mono text-[11px]">
                          {ev.details || ev.filename || ev.reason || '-'}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* ─── TAB 5: SCHEDULES & CLI AUTOMATION ──────────────────────────────── */}
      {activeTab === 'schedules' && (
        <div className="space-y-6">
          <form
            onSubmit={handleSavePolicy}
            className="bg-white border border-slate-200 rounded-2xl p-5 shadow-2xs space-y-4"
          >
            <div className="border-b border-slate-100 pb-3">
              <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                <Calendar className="w-4 h-4 text-primary-600" />
                <span>Automated Backup Schedule & GFS Retention Policy</span>
              </h2>
              <p className="text-xs text-slate-500 mt-0.5">
                Persisted in <code className="font-mono">InstitutionSetting</code> (category{' '}
                <code className="font-mono">housekeeping</code>) with full <code className="font-mono">SettingAuditLog</code>{' '}
                traceability.
              </p>
            </div>

            <fieldset disabled={!isEditMode || !canManage} className="contents">
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Backup Frequency</label>
                <select
                  value={policyForm.backup_frequency}
                  onChange={(e) => setPolicyForm({ ...policyForm, backup_frequency: e.target.value })}
                  disabled={!isEditMode}
                  className="w-full px-3 py-2 text-xs rounded-xl border border-slate-300 bg-white disabled:bg-slate-50"
                >
                  <option value="hourly">Hourly</option>
                  <option value="daily">Daily</option>
                  <option value="weekly">Weekly</option>
                  <option value="monthly">Monthly</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Scheduled Time (24h)</label>
                <input
                  type="text"
                  value={policyForm.backup_time}
                  onChange={(e) => setPolicyForm({ ...policyForm, backup_time: e.target.value })}
                  disabled={!isEditMode}
                  placeholder="02:00"
                  className="w-full px-3 py-2 text-xs rounded-xl border border-slate-300 bg-white disabled:bg-slate-50"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Default Format</label>
                <select
                  value={policyForm.backup_format}
                  onChange={(e) => setPolicyForm({ ...policyForm, backup_format: e.target.value })}
                  disabled={!isEditMode}
                  className="w-full px-3 py-2 text-xs rounded-xl border border-slate-300 bg-white disabled:bg-slate-50"
                >
                  <option value="edu">PrathamOne Encrypted Vault (.edu v3 · Identity-Bound)</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Retain Daily (count)</label>
                <input
                  type="number"
                  min={1}
                  max={90}
                  value={policyForm.retain_daily}
                  onChange={(e) => setPolicyForm({ ...policyForm, retain_daily: Number(e.target.value) })}
                  disabled={!isEditMode}
                  className="w-full px-3 py-2 text-xs rounded-xl border border-slate-300 bg-white disabled:bg-slate-50"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Retain Weekly (count)</label>
                <input
                  type="number"
                  min={0}
                  max={52}
                  value={policyForm.retain_weekly}
                  onChange={(e) => setPolicyForm({ ...policyForm, retain_weekly: Number(e.target.value) })}
                  disabled={!isEditMode}
                  className="w-full px-3 py-2 text-xs rounded-xl border border-slate-300 bg-white disabled:bg-slate-50"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Retain Monthly (count)</label>
                <input
                  type="number"
                  min={0}
                  max={36}
                  value={policyForm.retain_monthly}
                  onChange={(e) => setPolicyForm({ ...policyForm, retain_monthly: Number(e.target.value) })}
                  disabled={!isEditMode}
                  className="w-full px-3 py-2 text-xs rounded-xl border border-slate-300 bg-white disabled:bg-slate-50"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Destination Label</label>
                <input
                  type="text"
                  value={policyForm.backup_destination}
                  onChange={(e) => setPolicyForm({ ...policyForm, backup_destination: e.target.value })}
                  disabled={!isEditMode}
                  className="w-full px-3 py-2 text-xs rounded-xl border border-slate-300 bg-white disabled:bg-slate-50"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Offsite / NAS Mirror Path</label>
                <input
                  type="text"
                  value={policyForm.offsite_mirror_path}
                  onChange={(e) => setPolicyForm({ ...policyForm, offsite_mirror_path: e.target.value })}
                  disabled={!isEditMode}
                  placeholder="Optional offsite directory path"
                  className="w-full px-3 py-2 text-xs rounded-xl border border-slate-300 bg-white disabled:bg-slate-50"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Audit Log Retention (days)</label>
                <input
                  type="number"
                  min={7}
                  max={3650}
                  value={policyForm.log_retention_days}
                  onChange={(e) => setPolicyForm({ ...policyForm, log_retention_days: Number(e.target.value) })}
                  disabled={!isEditMode}
                  className="w-full px-3 py-2 text-xs rounded-xl border border-slate-300 bg-white disabled:bg-slate-50"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Alert Digest Email</label>
                <input
                  type="email"
                  value={policyForm.alert_email || ''}
                  onChange={(e) => setPolicyForm({ ...policyForm, alert_email: e.target.value })}
                  disabled={!isEditMode}
                  placeholder="admin@institute.edu (optional)"
                  className="w-full px-3 py-2 text-xs rounded-xl border border-slate-300 bg-white disabled:bg-slate-50"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Max Backup Age Alert (hours)</label>
                <input
                  type="number"
                  min={1}
                  max={720}
                  value={policyForm.alert_max_backup_age_hours ?? 36}
                  onChange={(e) => setPolicyForm({ ...policyForm, alert_max_backup_age_hours: Number(e.target.value) })}
                  disabled={!isEditMode}
                  className="w-full px-3 py-2 text-xs rounded-xl border border-slate-300 bg-white disabled:bg-slate-50"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Min Free Disk Alert (%)</label>
                <input
                  type="number"
                  min={1}
                  max={80}
                  value={policyForm.alert_min_free_disk_percent ?? 15}
                  onChange={(e) => setPolicyForm({ ...policyForm, alert_min_free_disk_percent: Number(e.target.value) })}
                  disabled={!isEditMode}
                  className="w-full px-3 py-2 text-xs rounded-xl border border-slate-300 bg-white disabled:bg-slate-50"
                />
              </div>
            </div>

            <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3 pt-2">
              <div className="flex flex-wrap items-center gap-4">
                <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-700">
                  <input
                    type="checkbox"
                    checked={policyForm.auto_vacuum_enabled}
                    onChange={(e) => setPolicyForm({ ...policyForm, auto_vacuum_enabled: e.target.checked })}
                    disabled={!isEditMode}
                    className="rounded border-slate-300 text-primary-600"
                  />
                  <span>Scheduled VACUUM tracking</span>
                </label>
                <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-700">
                  <input
                    type="checkbox"
                    checked={policyForm.alert_enabled ?? true}
                    onChange={(e) => setPolicyForm({ ...policyForm, alert_enabled: e.target.checked })}
                    disabled={!isEditMode}
                    className="rounded border-slate-300 text-primary-600"
                  />
                  <span>Proactive Health Alerts</span>
                </label>
                <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-700">
                  <input
                    type="checkbox"
                    checked={policyForm.archive_before_purge ?? true}
                    onChange={(e) => setPolicyForm({ ...policyForm, archive_before_purge: e.target.checked })}
                    disabled={!isEditMode}
                    className="rounded border-slate-300 text-primary-600"
                  />
                  <span>Archive .jsonl.gz before purge</span>
                </label>
              </div>

              <div className="flex flex-wrap items-center gap-2 flex-1 max-w-xl justify-end">
                <input
                  type="text"
                  value={policyReason}
                  onChange={(e) => setPolicyReason(e.target.value)}
                  disabled={!isEditMode}
                  placeholder="Optional change audit note"
                  className="flex-1 min-w-[160px] px-3 py-1.5 text-xs rounded-xl border border-slate-300 bg-white disabled:bg-slate-50"
                />
                <LockedButton
                  isEditMode={isEditMode}
                  isAuthorized={canManage}
                  disabled={dispatchingAlert}
                  onClick={handleDispatchAlertEmail}
                  icon={Mail}
                  variant="secondary"
                  size="sm"
                >
                  {dispatchingAlert ? 'Sending...' : 'Send Digest Email'}
                </LockedButton>
                <LockedButton
                  isEditMode={isEditMode}
                  isAuthorized={canManage}
                  disabled={savingPolicy}
                  type="submit"
                  onClick={() => undefined}
                  icon={Save}
                  variant="primary"
                  size="sm"
                >
                  {savingPolicy ? 'Saving...' : 'Save Policy'}
                </LockedButton>
              </div>
            </div>
            </fieldset>
          </form>

          {/* OS Scheduler & CLI Commands */}
          {overview && (
            <div className="bg-slate-900 text-slate-100 rounded-2xl p-5 space-y-4">
              <div className="flex items-center gap-2 text-sm font-bold text-white">
                <Terminal className="w-4 h-4 text-emerald-400" />
                <span>Automated CLI & OS Task Scheduler Commands</span>
              </div>
              <p className="text-xs text-slate-300">
                Both the UI and OS scheduler write to the exact same <code className="text-emerald-300">backups/</code>{' '}
                vault catalog as self-contained <code className="text-emerald-300">.edu v3</code> encrypted packages.
              </p>

              <div className="space-y-3 text-xs">
                <div className="bg-slate-950 border border-slate-800 rounded-xl p-3">
                  <div className="flex items-center justify-between text-slate-400 mb-1.5">
                    <span className="font-semibold">Windows Task Scheduler (Run in Elevated PowerShell)</span>
                    <button
                      type="button"
                      onClick={() => copyText(overview.scheduler_commands.windows_task_scheduler, 'Windows command')}
                      className="inline-flex items-center gap-1 text-emerald-400 hover:text-emerald-300"
                    >
                      <Copy className="w-3.5 h-3.5" />
                      <span>Copy</span>
                    </button>
                  </div>
                  <code className="block font-mono text-emerald-300 break-all">
                    {overview.scheduler_commands.windows_task_scheduler}
                  </code>
                </div>

                <div className="bg-slate-950 border border-slate-800 rounded-xl p-3">
                  <div className="flex items-center justify-between text-slate-400 mb-1.5">
                    <span className="font-semibold">Linux / Server Crontab</span>
                    <button
                      type="button"
                      onClick={() => copyText(overview.scheduler_commands.linux_cron, 'Cron expression')}
                      className="inline-flex items-center gap-1 text-emerald-400 hover:text-emerald-300"
                    >
                      <Copy className="w-3.5 h-3.5" />
                      <span>Copy</span>
                    </button>
                  </div>
                  <code className="block font-mono text-sky-300 break-all">
                    {overview.scheduler_commands.linux_cron}
                  </code>
                </div>

                <div className="bg-slate-950 border border-slate-800 rounded-xl p-3">
                  <div className="text-slate-400 font-semibold mb-1.5">Common Host CLI Operations</div>
                  <pre className="font-mono text-[11px] text-slate-300 whitespace-pre-wrap">
                    {`python scripts/db_backup.py backup --label nightly --prune\npython scripts/db_backup.py verify --file <POeduOS_Date_Time.edu>\npython scripts/db_backup.py drill --file <POeduOS_Date_Time.edu>\npython scripts/db_backup.py restore --file <POeduOS_Date_Time.edu> --yes`}
                  </pre>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* ─── TAB 6: SYSTEM INTEGRITY & RECOVERY ─────────────────────────────── */}
      {activeTab === 'integrity' && (
        <div className="space-y-6">
          {/* Status Summary Banner */}
          <div
            className={`rounded-2xl border p-5 shadow-2xs flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4 ${
              integrityReport?.status === 'critical'
                ? 'bg-rose-50/70 border-rose-200 text-rose-950'
                : integrityReport?.status === 'warning'
                ? 'bg-amber-50/70 border-amber-200 text-amber-950'
                : 'bg-emerald-50/70 border-emerald-200 text-emerald-950'
            }`}
          >
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <ShieldAlert className="w-5 h-5 shrink-0" />
                <h2 className="text-base font-bold">System Integrity &amp; Recovery Diagnostics</h2>
                <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-white/80 border border-current/15 font-mono">
                  {integrityReport?.recommendation || (loadingIntegrity ? 'SCANNING' : 'READY')}
                </span>
              </div>
              <p className="text-xs opacity-90">
                {integrityReport?.reason ||
                  'Audits application build parity, Data Vault core health, schema alignment, storage locks, ledger parity, and .edu v3 snapshots.'}
              </p>
              {integrityReport && (
                <div className="text-[11px] font-mono opacity-80">
                  Checked {formatDateTime(integrityReport.checked_at)} · Free volume storage:{' '}
                  {integrityReport.free_disk_mb.toLocaleString()} MB
                </div>
              )}
            </div>
            <div className="flex flex-wrap items-center gap-2 shrink-0">
              <button
                type="button"
                onClick={() => loadIntegrityReport()}
                disabled={loadingIntegrity}
                className="px-3.5 py-2 rounded-xl bg-white border border-slate-200 text-slate-800 hover:bg-slate-50 text-xs font-semibold inline-flex items-center gap-1.5 shadow-2xs disabled:opacity-50"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${loadingIntegrity ? 'animate-spin' : ''}`} />
                <span>{loadingIntegrity ? 'Scanning...' : 'Re-Run Diagnostics'}</span>
              </button>
              <button
                type="button"
                onClick={() => navigate('/housekeeping/restore')}
                className="px-3.5 py-2 rounded-xl bg-slate-900 text-white hover:bg-slate-800 text-xs font-semibold inline-flex items-center gap-1.5 shadow-2xs"
              >
                <RotateCcw className="w-3.5 h-3.5" />
                <span>Open .edu v3 Restore</span>
              </button>
            </div>
          </div>

          {lastRepairResult && (
            <div className="bg-emerald-50 border border-emerald-200 rounded-2xl p-4 text-xs text-emerald-950 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
              <div className="flex items-start gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
                <div>
                  <div className="font-bold">
                    Recovery Complete: <span className="font-mono">{lastRepairResult.mode}</span>
                  </div>
                  <div className="text-[11px] text-emerald-800 mt-0.5">
                    {lastRepairResult.pre_repair_backup?.captured
                      ? `Pre-repair encrypted .edu v3 snapshot saved: ${lastRepairResult.pre_repair_backup.filename}`
                      : lastRepairResult.pre_repair_backup?.reason || 'Completed safely.'}
                  </div>
                </div>
              </div>
              <span className="font-mono text-[11px] text-emerald-700">
                {formatDateTime(lastRepairResult.repaired_at)}
              </span>
            </div>
          )}

          {/* White-Labeled About & Version Matrix */}
          {integrityReport?.about_matrix && integrityReport.about_matrix.length > 0 && (
            <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-2xs space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h3 className="text-sm font-bold text-slate-900">About &amp; System Version Matrix</h3>
                  <p className="text-xs text-slate-500 mt-0.5">
                    Unified runtime parity across PrathamOne EduOS App, Backend Core, PrathamOne Data Vault, and Edition Licensing.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => setShowIntegrityTechnical((v) => !v)}
                  className="text-[11px] font-semibold text-slate-600 hover:text-slate-900 underline"
                >
                  {showIntegrityTechnical ? 'Hide Technical Details' : 'Show Technical Details'}
                </button>
              </div>
              <div className="divide-y divide-slate-100 border border-slate-200 rounded-xl overflow-hidden">
                {integrityReport.about_matrix.map((row) => {
                  const pillCls =
                    row.status === 'critical'
                      ? 'bg-rose-50 text-rose-700 border-rose-200'
                      : row.status === 'warning'
                      ? 'bg-amber-50 text-amber-700 border-amber-200'
                      : 'bg-emerald-50 text-emerald-700 border-emerald-200'
                  return (
                    <div
                      key={row.id}
                      className="px-4 py-3 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 bg-white hover:bg-slate-50/60"
                    >
                      <div className="space-y-0.5">
                        <div className="text-xs font-semibold text-slate-700">{row.label}</div>
                        {showIntegrityTechnical && (
                          <div className="text-[11px] font-mono text-slate-500">{row.technical}</div>
                        )}
                      </div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-xs font-mono font-bold text-slate-900">{row.value}</span>
                        <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-semibold border font-mono ${pillCls}`}>
                          {row.badge}
                        </span>
                      </div>
                    </div>
                  )
                })}
              </div>

              {/* Compact Upgrade & Revision History Table */}
              <div className="pt-2 space-y-2">
                <div className="flex items-center justify-between">
                  <h4 className="text-xs font-bold text-slate-800 uppercase tracking-wider">
                    Upgrade &amp; Revision History ({integrityReport.version_history?.length || 0})
                  </h4>
                  <span className="text-[11px] text-slate-500">
                    Recorded automatically on installs, migrations, repairs, and restores
                  </span>
                </div>
                <div className="overflow-x-auto border border-slate-200 rounded-xl">
                  <table className="w-full text-left border-collapse text-xs">
                    <thead>
                      <tr className="bg-slate-50 border-b border-slate-200 text-slate-600 font-semibold">
                        <th className="px-3.5 py-2">Recorded</th>
                        <th className="px-3.5 py-2">Event</th>
                        <th className="px-3.5 py-2">App Version</th>
                        <th className="px-3.5 py-2">Data Vault</th>
                        <th className="px-3.5 py-2">Target</th>
                        <th className="px-3.5 py-2">Status</th>
                        <th className="px-3.5 py-2">Notes</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {!integrityReport.version_history || integrityReport.version_history.length === 0 ? (
                        <tr>
                          <td colSpan={7} className="px-4 py-4 text-center text-slate-500">
                            No upgrade history events recorded yet.
                          </td>
                        </tr>
                      ) : (
                        integrityReport.version_history.map((ev) => (
                          <tr key={ev.id} className="hover:bg-slate-50/70">
                            <td className="px-3.5 py-2 font-mono text-[11px] text-slate-500 whitespace-nowrap">
                              {formatDateTime(ev.recorded_at)}
                            </td>
                            <td className="px-3.5 py-2">
                              <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-slate-100 text-slate-700 font-mono">
                                {ev.event_type}
                              </span>
                            </td>
                            <td className="px-3.5 py-2 font-mono font-semibold text-slate-900">
                              v{ev.app_version}
                            </td>
                            <td className="px-3.5 py-2 font-mono text-[11px] text-slate-700">
                              {ev.vault_engine_version} · {ev.schema_label}
                              {showIntegrityTechnical && (
                                <div className="text-[10px] text-slate-400">{ev.schema_revision}</div>
                              )}
                            </td>
                            <td className="px-3.5 py-2 text-[11px] text-slate-600">
                              {ev.runtime_target === 'desktop' ? 'Desktop' : 'Hosted'}
                            </td>
                            <td className="px-3.5 py-2">
                              <span
                                className={`px-2 py-0.5 rounded-full text-[10px] font-semibold ${
                                  ev.status === 'SUCCESS'
                                    ? 'bg-emerald-50 text-emerald-700'
                                    : 'bg-rose-50 text-rose-700'
                                }`}
                              >
                                {ev.status}
                              </span>
                            </td>
                            <td className="px-3.5 py-2 text-[11px] text-slate-600 max-w-xs truncate" title={ev.notes || ''}>
                              {ev.notes || '—'}
                            </td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}

          {/* Layer-by-Layer Version & Health Matrix */}
          <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-2xs space-y-4">
            <div className="flex items-center justify-between gap-2">
              <div>
                <h3 className="text-sm font-bold text-slate-900">Layer-by-Layer Version &amp; Health Matrix</h3>
                <p className="text-xs text-slate-500 mt-0.5">
                  Live parity inspection across Web Bundle, Backend Core, PrathamOne Data Vault, Schema Revision, Masters, Locks, and Ledgers.
                </p>
              </div>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-3">
              {(integrityReport?.layers || []).map((layer) => {
                const badgeCls =
                  layer.status === 'critical'
                    ? 'bg-rose-50 text-rose-700 border-rose-200'
                    : layer.status === 'warning'
                    ? 'bg-amber-50 text-amber-700 border-amber-200'
                    : layer.status === 'info'
                    ? 'bg-slate-100 text-slate-600 border-slate-200'
                    : 'bg-emerald-50 text-emerald-700 border-emerald-200'
                return (
                  <div key={layer.id} className="border border-slate-200 rounded-xl p-3.5 bg-slate-50/40 space-y-1.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-bold text-slate-800">{layer.label}</span>
                      <span className={`px-2 py-0.5 rounded-full text-[10px] font-semibold border ${badgeCls}`}>
                        {layer.status}
                      </span>
                    </div>
                    <div className="text-xs font-mono font-semibold text-slate-900 truncate" title={layer.version}>
                      {layer.version || '—'}
                    </div>
                    <div className="text-[11px] text-slate-500">{layer.detail || '—'}</div>
                  </div>
                )
              })}
            </div>
          </div>

          {/* Detected Conflicts & Recommendations */}
          <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-2xs space-y-3">
            <div className="flex items-center justify-between gap-2">
              <h3 className="text-sm font-bold text-slate-900">
                Detected Conflicts &amp; Guided Recovery ({integrityReport?.conflicts?.length || 0})
              </h3>
              <button
                type="button"
                onClick={() => setShowIntegrityTechnical((v) => !v)}
                className="text-[11px] font-semibold text-slate-600 hover:text-slate-900 underline"
              >
                {showIntegrityTechnical ? 'Hide Technical Details' : 'Show Technical Details'}
              </button>
            </div>
            {!integrityReport || integrityReport.conflicts.length === 0 ? (
              <div className="border border-emerald-200 bg-emerald-50/60 rounded-xl p-4 text-xs text-emerald-900 flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
                <span>No conflicts detected across application, schema, vault locks, or ledger parity layers.</span>
              </div>
            ) : (
              <div className="space-y-2.5">
                {integrityReport.conflicts.map((conflict) => {
                  const isRepairable = ['migrate', 'rebuild_indexes', 'rebuild_masters', 'cleanup_locks'].includes(
                    conflict.recommended_mode
                  )
                  return (
                    <div
                      key={conflict.code}
                      className="border border-slate-200 rounded-xl p-4 flex flex-col md:flex-row md:items-center md:justify-between gap-3"
                    >
                      <div className="space-y-1">
                        <div className="flex items-center gap-2">
                          <span
                            className={`px-2 py-0.5 rounded-full text-[10px] font-semibold ${
                              conflict.severity === 'critical'
                                ? 'bg-rose-50 text-rose-700'
                                : conflict.severity === 'warning'
                                ? 'bg-amber-50 text-amber-700'
                                : 'bg-sky-50 text-sky-700'
                            }`}
                          >
                            {conflict.severity.toUpperCase()}
                          </span>
                          <span className="text-xs font-bold text-slate-900">{conflict.title}</span>
                        </div>
                        <p className="text-xs text-slate-600">{conflict.summary}</p>
                        {showIntegrityTechnical && (
                          <div className="text-[11px] font-mono text-slate-500 bg-slate-50 border border-slate-200 rounded-lg px-2.5 py-1.5">
                            [{conflict.code}] {conflict.technical_detail}
                          </div>
                        )}
                      </div>
                      <div className="shrink-0">
                        {isRepairable ? (
                          <LockedButton
                            isEditMode={isEditMode}
                            isAuthorized={canManage}
                            disabled={!!runningRepairMode}
                            onClick={() =>
                              handleRunIntegrityRepair(
                                conflict.recommended_mode as
                                  | 'migrate'
                                  | 'rebuild_indexes'
                                  | 'rebuild_masters'
                                  | 'cleanup_locks'
                              )
                            }
                            icon={Wrench}
                            variant="primary"
                            size="sm"
                          >
                            {runningRepairMode === conflict.recommended_mode
                              ? 'Applying...'
                              : conflict.action_label}
                          </LockedButton>
                        ) : conflict.recommended_mode === 'backup_now' ? (
                          <button
                            type="button"
                            onClick={() => navigate('/housekeeping/backups')}
                            className="px-3 py-1.5 rounded-xl bg-slate-900 text-white text-xs font-semibold hover:bg-slate-800"
                          >
                            {conflict.action_label}
                          </button>
                        ) : (
                          <button
                            type="button"
                            onClick={() => navigate('/housekeeping/restore')}
                            className="px-3 py-1.5 rounded-xl border border-slate-300 text-slate-800 text-xs font-semibold hover:bg-slate-50"
                          >
                            {conflict.action_label}
                          </button>
                        )}
                      </div>
                    </div>
                  )
                })}
              </div>
            )}
          </div>

          {/* Safe Idempotent Recovery Actions */}
          <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-2xs space-y-4">
            <div>
              <h3 className="text-sm font-bold text-slate-900">Guided Non-Destructive Recovery Operations</h3>
              <p className="text-xs text-slate-500 mt-0.5">
                Every mutating recovery step automatically captures a pre-repair encrypted <code className="font-mono">.edu v3</code> snapshot before running and preserves live student, batch, and fee ledger records.
              </p>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {(
                [
                  {
                    mode: 'migrate' as const,
                    title: 'Upgrade & Align Vault Schema',
                    desc: 'Applies any pending forward schema upgrades and verifies target release parity without auto-downgrading data.',
                    btn: 'Run Schema Upgrade',
                  },
                  {
                    mode: 'rebuild_indexes' as const,
                    title: 'Optimize Vault Indexes & Statistics',
                    desc: 'Rebuilds Data Vault storage indexes, refreshes planner statistics, and clears volatile metadata caches cleanly.',
                    btn: 'Optimize Indexes',
                  },
                  {
                    mode: 'rebuild_masters' as const,
                    title: 'Repair Canonical Masters & Permissions',
                    desc: 'Idempotently restores baseline roles, RBAC permissions, canonical subjects, and core settings while keeping live student and fee records untouched.',
                    btn: 'Repair Canonical Masters',
                  },
                  {
                    mode: 'cleanup_locks' as const,
                    title: 'Clear Stale Vault Locks',
                    desc: 'Safely inspects and clears verified orphaned lock markers preventing local Data Vault access.',
                    btn: 'Clear Stale Locks',
                  },
                ]
              ).map((action) => (
                <div
                  key={action.mode}
                  className="border border-slate-200 rounded-xl p-4 flex flex-col justify-between gap-3 bg-slate-50/40"
                >
                  <div>
                    <div className="text-xs font-bold text-slate-900">{action.title}</div>
                    <p className="text-[11px] text-slate-600 mt-1">{action.desc}</p>
                  </div>
                  <div className="flex items-center justify-end">
                    <LockedButton
                      isEditMode={isEditMode}
                      isAuthorized={canManage}
                      disabled={!!runningRepairMode}
                      onClick={() => handleRunIntegrityRepair(action.mode)}
                      icon={Wrench}
                      variant="secondary"
                      size="sm"
                    >
                      {runningRepairMode === action.mode ? 'Running...' : action.btn}
                    </LockedButton>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* ─── GUARDED LIVE RESTORE CONFIRMATION MODAL ─────────────────────────── */}
      {restoreModalOpen && selectedArchive && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Confirm Guarded Database Restore"
          className="fixed inset-0 z-50 bg-slate-950/60 backdrop-blur-xs flex items-center justify-center p-4"
        >
          <div className="bg-white border border-rose-200 rounded-2xl max-w-lg w-full p-6 shadow-2xl space-y-4">
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-center gap-2.5 text-rose-700">
                <AlertTriangle className="w-6 h-6 shrink-0" />
                <div>
                  <h3 className="text-base font-bold">Confirm Guarded Live Database Restore</h3>
                  <p className="text-xs text-slate-500">
                    Automatic pre-restore safety snapshot will be created before overwriting production data.
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setRestoreModalOpen(false)}
                className="p-1 rounded-lg hover:bg-slate-100 text-slate-500"
                aria-label="Close modal"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="bg-slate-50 border border-slate-200 rounded-xl p-3 text-xs space-y-1">
              <div>
                Selected Archive: <strong className="font-mono">{selectedArchive.filename}</strong>
              </div>
              <div>
                Source: <code className="font-mono">{selectedArchive.source}</code> · Format:{' '}
                <code className="font-mono">{selectedArchive.format}</code>
              </div>
            </div>

            <form onSubmit={handleExecuteLiveRestore} className="space-y-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Type exact confirmation phrase: <code className="text-rose-700">{RESTORE_CONFIRMATION_PHRASE}</code>
                </label>
                <input
                  type="text"
                  value={confirmPhrase}
                  onChange={(e) => setConfirmPhrase(e.target.value)}
                  placeholder={RESTORE_CONFIRMATION_PHRASE}
                  className="w-full px-3 py-2 text-xs font-mono rounded-xl border border-slate-300 focus:outline-none focus:ring-2 focus:ring-rose-500"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Mandatory Audit Reason (min 10 characters)
                </label>
                <textarea
                  rows={2}
                  value={restoreReason}
                  onChange={(e) => setRestoreReason(e.target.value)}
                  placeholder="Describe why live restoration is being executed..."
                  className="w-full px-3 py-2 text-xs rounded-xl border border-slate-300 focus:outline-none focus:ring-2 focus:ring-rose-500"
                />
              </div>

              <div className="flex items-center justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setRestoreModalOpen(false)}
                  className="px-4 py-2 rounded-xl border border-slate-200 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={
                    executingRestore ||
                    confirmPhrase.trim() !== RESTORE_CONFIRMATION_PHRASE ||
                    restoreReason.trim().length < 10
                  }
                  className="px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-700 disabled:opacity-50 text-white text-xs font-semibold inline-flex items-center gap-1.5"
                >
                  <RotateCcw className="w-3.5 h-3.5" />
                  <span>{executingRestore ? 'Restoring Live DB...' : 'Confirm & Restore Production DB'}</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* ─── LOG ARCHIVAL & PURGE CONFIRMATION MODAL ─────────────────────────── */}
      {cleanupModalOpen && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Confirm Log Archival & Retention Cleanup"
          className="fixed inset-0 z-50 bg-slate-950/60 backdrop-blur-xs flex items-center justify-center p-4"
        >
          <div className="bg-white border border-amber-200 rounded-2xl max-w-lg w-full p-6 shadow-2xl space-y-4">
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-center gap-2.5 text-amber-800">
                <Archive className="w-6 h-6 shrink-0" />
                <div>
                  <h3 className="text-base font-bold">Confirm Log Archival & Retention Cleanup</h3>
                  <p className="text-xs text-slate-500">
                    All eligible rows are first compressed into <code className="font-mono">.jsonl.gz</code> archives
                    with SHA-256 verification before removal.
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setCleanupModalOpen(false)}
                className="p-1 rounded-lg hover:bg-slate-100 text-slate-500"
                aria-label="Close cleanup modal"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {cleanupPreview && (
              <div className="bg-slate-50 border border-slate-200 rounded-xl p-3 text-xs space-y-1.5">
                <div>
                  Retention Window: <strong>{cleanupPreview.retention_days} days</strong> · Total Eligible Rows:{' '}
                  <strong className="font-mono">{cleanupPreview.total_eligible.toLocaleString()}</strong>
                </div>
                {cleanupPreview.categories.map((c) => (
                  <div key={c.category} className="flex justify-between text-[11px] text-slate-600">
                    <span>{c.label}</span>
                    <strong className="font-mono text-slate-900">{c.eligible_count.toLocaleString()}</strong>
                  </div>
                ))}
                <div className="pt-1 text-[11px] text-emerald-800 font-medium">{cleanupPreview.protected_guarantee}</div>
              </div>
            )}

            <div className="flex items-center justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setCleanupModalOpen(false)}
                className="px-4 py-2 rounded-xl border border-slate-200 text-xs font-semibold text-slate-700 hover:bg-slate-50"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={executingCleanup}
                onClick={handleExecuteCleanup}
                className="px-4 py-2 rounded-xl bg-amber-600 hover:bg-amber-700 disabled:opacity-50 text-white text-xs font-semibold inline-flex items-center gap-1.5"
              >
                <Archive className="w-3.5 h-3.5" />
                <span>{executingCleanup ? 'Archiving & Purging...' : 'Confirm Archive & Purge'}</span>
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ─── CONFIGURE BACKUP DESTINATION MODAL ────────────────────────────── */}
      {destinationModalOpen && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Configure Backup Destination"
          className="fixed inset-0 z-50 bg-slate-950/60 backdrop-blur-xs flex items-center justify-center p-4 overflow-y-auto"
        >
          <div className="bg-white border border-slate-200 rounded-3xl max-w-xl w-full p-6 shadow-2xl space-y-5 my-8">
            <div className="flex items-start justify-between gap-3 border-b border-slate-100 pb-3">
              <div className="flex items-center gap-2.5">
                <div className="p-2.5 rounded-2xl bg-primary-50 text-primary-600">
                  <FolderSync className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-base font-bold text-slate-900">
                    {destForm.id ? 'Edit Backup Destination' : 'Configure Backup Destination'}
                  </h3>
                  <p className="text-xs text-slate-500">
                    Register secondary storage path for automated 3-2-1 backup fan-out and zero data loss.
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setDestinationModalOpen(false)}
                className="p-1 rounded-lg hover:bg-slate-100 text-slate-500"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleSaveDestination} className="space-y-4 text-xs">
              {/* Preset Selector */}
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">Destination Preset</label>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                  {[
                    { id: 'local_path', label: 'Local / USB', icon: HardDrive },
                    { id: 'network_share', label: 'Network NAS', icon: Network },
                    { id: 'gdrive_sync', label: 'Google Drive', icon: Laptop },
                    { id: 's3_compatible', label: 'Cloud R2/S3', icon: Cloud },
                  ].map((p) => {
                    const Icon = p.icon
                    const isSelected = destForm.type === p.id
                    return (
                      <button
                        key={p.id}
                        type="button"
                        onClick={() => {
                          const hints: Record<string, { name: string; path?: string; endpoint?: string; bucket?: string }> = {
                            local_path: { name: 'Secondary Storage Drive', path: 'D:\\PrathamOne_Backups' },
                            network_share: { name: 'Office Synology NAS', path: '\\\\192.168.1.150\\Backups\\POeduOS' },
                            gdrive_sync: { name: 'Institute Google Drive (Cloud)', path: 'G:\\My Drive\\PrathamOne_Backups' },
                            s3_compatible: { name: 'Cloudflare R2 Cold Storage', endpoint: 'https://<account-id>.r2.cloudflarestorage.com', bucket: 'prathamone-academy-vault' },
                          }
                          const h = hints[p.id]
                          setDestForm({
                            ...destForm,
                            type: p.id as any,
                            name: destForm.name && !destForm.name.startsWith('Unnamed') ? destForm.name : h.name,
                            path: p.id !== 's3_compatible' ? (destForm.path || h.path) : '',
                            endpoint_url: p.id === 's3_compatible' ? (destForm.endpoint_url || h.endpoint) : '',
                            bucket_name: p.id === 's3_compatible' ? (destForm.bucket_name || h.bucket) : '',
                          })
                          setModalTestResult(null)
                        }}
                        className={`p-2 rounded-xl border text-center flex flex-col items-center gap-1 transition ${
                          isSelected
                            ? 'bg-primary-50 border-primary-500 text-primary-900 font-bold'
                            : 'bg-white border-slate-200 text-slate-600 hover:bg-slate-50'
                        }`}
                      >
                        <Icon className={`w-4 h-4 ${isSelected ? 'text-primary-600' : 'text-slate-500'}`} />
                        <span className="text-[11px]">{p.label}</span>
                      </button>
                    )
                  })}
                </div>
              </div>

              {/* Destination Name */}
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Destination Name</label>
                <input
                  type="text"
                  required
                  value={destForm.name || ''}
                  onChange={(e) => setDestForm({ ...destForm, name: e.target.value })}
                  placeholder="e.g. Office Synology NAS or Director Google Drive"
                  className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs focus:outline-none focus:ring-2 focus:ring-primary-500"
                />
              </div>

              {/* Path or S3 configuration */}
              {destForm.type !== 's3_compatible' ? (
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    {destForm.type === 'local_path'
                      ? 'Local / External Drive Path'
                      : destForm.type === 'network_share'
                      ? 'Network Share / NAS Path (UNC)'
                      : 'Google Drive Desktop Sync Folder Path'}
                  </label>
                  <input
                    type="text"
                    required
                    value={destForm.path || ''}
                    onChange={(e) => setDestForm({ ...destForm, path: e.target.value })}
                    placeholder={
                      destForm.type === 'local_path'
                        ? 'D:\\PrathamOne_Backups or E:\\USB_Archive'
                        : destForm.type === 'network_share'
                        ? '\\\\192.168.1.150\\Backups\\POeduOS'
                        : 'G:\\My Drive\\PrathamOne_Backups'
                    }
                    className="w-full px-3 py-2 rounded-xl border border-slate-300 font-mono text-xs focus:outline-none focus:ring-2 focus:ring-primary-500"
                  />
                  <p className="text-[11px] text-slate-500 mt-1">
                    {destForm.type === 'local_path' && 'Drive partition or external hard disk path on host system.'}
                    {destForm.type === 'network_share' && 'Standard Windows UNC format (\\\\server\\share\\folder) or mounted volume.'}
                    {destForm.type === 'gdrive_sync' && 'Folder synced by official Google Drive for Desktop client. Files auto-sync to cloud!'}
                  </p>
                </div>
              ) : (
                <div className="space-y-3 bg-purple-50/40 border border-purple-100 rounded-2xl p-3.5">
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div>
                      <label className="block text-xs font-semibold text-slate-700 mb-1">Endpoint URL</label>
                      <input
                        type="url"
                        required
                        value={destForm.endpoint_url || ''}
                        onChange={(e) => setDestForm({ ...destForm, endpoint_url: e.target.value })}
                        placeholder="https://<account-id>.r2.cloudflarestorage.com"
                        className="w-full px-3 py-1.5 rounded-xl border border-slate-300 font-mono text-xs"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-slate-700 mb-1">Bucket Name</label>
                      <input
                        type="text"
                        required
                        value={destForm.bucket_name || ''}
                        onChange={(e) => setDestForm({ ...destForm, bucket_name: e.target.value })}
                        placeholder="prashant-academy-vault"
                        className="w-full px-3 py-1.5 rounded-xl border border-slate-300 font-mono text-xs"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-slate-700 mb-1">Access Key ID</label>
                      <input
                        type="text"
                        value={destForm.access_key_id || ''}
                        onChange={(e) => setDestForm({ ...destForm, access_key_id: e.target.value })}
                        placeholder="R2 / S3 Access Key ID"
                        className="w-full px-3 py-1.5 rounded-xl border border-slate-300 font-mono text-xs"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-slate-700 mb-1">Secret Access Key</label>
                      <input
                        type="password"
                        value={destForm.secret_access_key || ''}
                        onChange={(e) => setDestForm({ ...destForm, secret_access_key: e.target.value })}
                        placeholder="Leave blank to keep existing key"
                        className="w-full px-3 py-1.5 rounded-xl border border-slate-300 font-mono text-xs"
                      />
                    </div>
                  </div>
                  <p className="text-[11px] text-purple-900">
                    💡 Cloudflare R2 provides $0.00 egress restore fees and native S3 API compatibility.
                  </p>
                </div>
              )}

              {/* Retention & Status */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Retention Window (days)</label>
                  <input
                    type="number"
                    min={1}
                    max={365}
                    value={destForm.retention_days ?? 30}
                    onChange={(e) => setDestForm({ ...destForm, retention_days: Number(e.target.value) })}
                    className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs focus:outline-none focus:ring-2 focus:ring-primary-500"
                  />
                </div>
                <div className="flex items-center pt-5">
                  <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-800 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={destForm.is_enabled ?? true}
                      onChange={(e) => setDestForm({ ...destForm, is_enabled: e.target.checked })}
                      className="rounded border-slate-300 text-primary-600 focus:ring-primary-500"
                    />
                    <span>Enable Automated Fan-Out to this destination</span>
                  </label>
                </div>
              </div>

              {/* Test Probe Box */}
              <div className="pt-2 border-t border-slate-100 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] text-slate-500">Live test verifies directory access and file write permissions.</span>
                  <button
                    type="button"
                    disabled={testingModalDest}
                    onClick={handleTestModalDestination}
                    className="px-3 py-1.5 rounded-xl border border-slate-200 hover:bg-slate-50 text-slate-700 font-semibold inline-flex items-center gap-1.5"
                  >
                    <Activity className={`w-3.5 h-3.5 ${testingModalDest ? 'animate-spin text-primary-600' : 'text-slate-500'}`} />
                    <span>{testingModalDest ? 'Running Probe...' : 'Test Path & Permissions'}</span>
                  </button>
                </div>

                {modalTestResult && (
                  <div
                    className={`border rounded-xl p-3 text-xs ${
                      modalTestResult.success
                        ? 'bg-emerald-50 border-emerald-200 text-emerald-950'
                        : 'bg-rose-50 border-rose-200 text-rose-950'
                    }`}
                  >
                    <div className="font-bold flex items-center gap-1.5">
                      {modalTestResult.success ? (
                        <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
                      ) : (
                        <AlertTriangle className="w-4 h-4 text-rose-600 shrink-0" />
                      )}
                      <span>{modalTestResult.success ? 'Path & Permission Test Succeeded' : 'Permission / Path Check Failed'}</span>
                    </div>
                    <div className="text-[11px] opacity-90 mt-1">{modalTestResult.message}</div>
                  </div>
                )}
              </div>

              {/* Modal Actions */}
              <div className="flex items-center justify-end gap-2 pt-3 border-t border-slate-100">
                <button
                  type="button"
                  onClick={() => setDestinationModalOpen(false)}
                  className="px-4 py-2 rounded-xl border border-slate-200 font-semibold text-slate-700 hover:bg-slate-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={savingDestination}
                  className="px-4 py-2 rounded-xl bg-primary-600 hover:bg-primary-700 text-white font-semibold inline-flex items-center gap-1.5 disabled:opacity-50"
                >
                  <Save className="w-3.5 h-3.5" />
                  <span>{savingDestination ? 'Saving...' : 'Save Destination'}</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}

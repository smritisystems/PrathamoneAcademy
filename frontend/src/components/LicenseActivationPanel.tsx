/**
 * @file        LicenseActivationPanel.tsx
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
 * @created     2026-11-14
 * @updated     2026-12-03
 *
 * @description Institution-scoped activation and refresh of signed software licenses.
 */

import { useEffect, useRef, useState, type ChangeEvent } from 'react'
import { Link } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  Clock,
  Download,
  KeyRound,
  Mail,
  Printer,
  RefreshCw,
  Share2,
  ShieldCheck,
  ShieldOff,
  Star,
  Upload,
  CheckCircle2,
  Lock,
  ArrowUpRight,
} from 'lucide-react'
import toast from 'react-hot-toast'
import { licenseApi, type LicenseActivationOption } from '../api/endpoints'
import { isLicenseModuleEnabled } from '../config/modules'
import CustomerLicenseReactivation, { LicenseChoiceCards } from './common/CustomerLicenseReactivation'
import { APP_CONFIG } from '../config/appConfig'
import { useEditModeStore } from '../store/editModeStore'
import { useEnvironmentStore } from '../store/environmentStore'
import type { LicenseStatusResponse } from '../types'
import { printReceiptElement } from '../utils/printReceipt'
import {
  createLicenseCertificateFilename,
  createLicenseCertificatePdf,
  createLicenseVerificationQrDataUrl,
  describeLicenseCertificateStatus,
  downloadLicenseCertificatePdf,
  formatLicenseCertificateEntitlements,
  formatLicenseCertificateDate,
  formatLicenseCertificateDateTime,
  formatLicenseCertificateValidThrough,
  groupLicenseCertificateEntitlements,
  getLicenseCertificateStatus,
  shareLicenseCertificatePdf,
} from '../utils/licenseCertificatePdf'

interface LicenseActivationPanelProps {
  institutionId?: number
  editScope: string
}

interface PlanModulePackSpec {
  id: string
  name: string
  addonPrice: string
  summary: string
  moduleKeys: string[]
}

const COMMERCIAL_PLAN_MODULE_PACKS: PlanModulePackSpec[] = [
  {
    id: 'core',
    name: 'Campus Core OS',
    addonPrice: 'Base Foundation',
    summary: 'Dashboard, Students Master, Academic Structure, Staff RBAC & .edu v3 Backups',
    moduleKeys: ['core', 'dashboard', 'students', 'academic_management', 'staff', 'administration', 'housekeeping'],
  },
  {
    id: 'crm',
    name: 'Pack 1 · Admissions & Growth CRM',
    addonPrice: '+₹3,999 / yr',
    summary: '9-Tab Admissions Pipeline, Forms & KYC Print Studio, 1-Click Bulk Import/Export',
    moduleKeys: ['crm', 'forms', 'data_management'],
  },
  {
    id: 'fees',
    name: 'Pack 2 · Revenue & Fee Control',
    addonPrice: '+₹5,999 / yr',
    summary: 'Fees & Installments, Concessions, Scholarships, Daily Expenses & Budgeting',
    moduleKeys: ['billing', 'accounting', 'reports'],
  },
  {
    id: 'ops',
    name: 'Pack 3 · Attendance, Schedule & Comms',
    addonPrice: '+₹3,999 / yr',
    summary: 'High-Speed QR/Kiosk Attendance, Weekly Timetable, Tasks & WhatsApp/SMS Alerts',
    moduleKeys: ['attendance', 'planning', 'communication'],
  },
  {
    id: 'academic_pay',
    name: 'Pack 4 · Exams, Homework & Payroll',
    addonPrice: '+₹5,999 / yr',
    summary: 'Negative-Marking Exams, Rank Cards, Homework Studio & Teacher Session Payroll',
    moduleKeys: ['examinations', 'homework', 'payroll'],
  },
  {
    id: 'smart_class',
    name: 'Pack 5 · Smart Classroom & Portal',
    addonPrice: '+₹4,999 / yr',
    summary: 'Interactive EduBoard, Courses & Digital Library, Video Studio & CodeX Privacy',
    moduleKeys: ['eduboard', 'study_materials', 'video_studio', 'developer_tools'],
  },
]

function isJsonObject(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

export default function LicenseActivationPanel({ institutionId, editScope }: LicenseActivationPanelProps) {
  const isEditMode = useEditModeStore((state) => !!state.scopes[editScope])
  const isTrainingMode = useEnvironmentStore((state) => state.isTrainingMode)
  const queryClient = useQueryClient()
  const [serialNumber, setSerialNumber] = useState('')
  const [activationKey, setActivationKey] = useState('')
  const [legacyLicenseKey, setLegacyLicenseKey] = useState('')
  const [licenseEmail, setLicenseEmail] = useState('')
  const [targetEmail, setTargetEmail] = useState('')
  const [emailCode, setEmailCode] = useState('')
  const [emailChallengeId, setEmailChallengeId] = useState('')
  const [emailPurpose, setEmailPurpose] = useState<'activation' | 'email_change'>('activation')
  const [emailChangeTargetStep, setEmailChangeTargetStep] = useState(false)
  const [emailLicenseChoices, setEmailLicenseChoices] = useState<LicenseActivationOption[]>([])
  const [selectedEmailLicenseId, setSelectedEmailLicenseId] = useState<number | null>(null)
  const [registration, setRegistration] = useState<NonNullable<LicenseStatusResponse['registration']>>({
    institution_name: '',
    contact_name: '',
    contact_email: '',
    phone: '',
    address: '',
    city: '',
    state: '',
    pincode: '',
    tax_id: '',
    website: '',
  })
  const [registrationConfirmed, setRegistrationConfirmed] = useState(false)
  const [isCertificateBusy, setIsCertificateBusy] = useState(false)
  const [certificateQrDataUrl, setCertificateQrDataUrl] = useState<string | null>(null)
  const [certificateQrError, setCertificateQrError] = useState<string | null>(null)
  const registrationInitialized = useRef(false)

  const {
    data: licenseStatus,
    isLoading: isLicenseLoading,
    isError: isLicenseStatusError,
    refetch: refetchLicenseStatus,
  } = useQuery({
    queryKey: ['license-status', institutionId],
    queryFn: () => licenseApi.getStatus(institutionId).then((response) => response.data),
    enabled: !isTrainingMode,
    retry: false,
  })
  const hasVerifiedLicense = Boolean(licenseStatus?.document_id)
  const hasRegisteredLicenseEmail = Boolean(licenseStatus?.registered_email)

  useEffect(() => {
    if (licenseStatus?.registration && !registrationInitialized.current) {
      setRegistration(licenseStatus.registration)
      registrationInitialized.current = true
    }
  }, [licenseStatus?.registration])

  useEffect(() => {
    registrationInitialized.current = false
    setRegistrationConfirmed(false)
    setLicenseEmail('')
    setTargetEmail('')
    setEmailChallengeId('')
    setEmailCode('')
    setEmailLicenseChoices([])
    setSelectedEmailLicenseId(null)
  }, [institutionId])

  useEffect(() => {
    setLicenseEmail((current) => hasVerifiedLicense
      ? licenseStatus?.registered_email || ''
      : current || licenseStatus?.registered_email || licenseStatus?.registration?.contact_email || '')
  }, [institutionId, hasVerifiedLicense, licenseStatus?.registered_email, licenseStatus?.registration?.contact_email])

  const updateRegistration = (field: keyof NonNullable<LicenseStatusResponse['registration']>, value: string) => {
    setRegistration((current) => ({ ...current, [field]: value }))
    setRegistrationConfirmed(false)
  }
  const isRegistrationComplete = Boolean(
    registration.institution_name.trim() &&
    registration.contact_name.trim() &&
    /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(registration.contact_email.trim()) &&
    registration.phone?.trim(),
  )

  const activateLicenseMutation = useMutation({
    mutationFn: () => licenseApi.activate(
      emailPurpose === 'activation' && emailChallengeId && selectedEmailLicenseId
        ? {
            email: licenseEmail.trim(),
            email_challenge_id: emailChallengeId,
            license_id: selectedEmailLicenseId,
          }
        : serialNumber.trim() && activationKey.trim()
        ? { serial_number: serialNumber.trim(), activation_key: activationKey.trim(), registration }
        : { license_key: legacyLicenseKey.trim() },
      institutionId,
    ),
    onSuccess: (res) => {
      setSerialNumber('')
      setActivationKey('')
      setLegacyLicenseKey('')
      setEmailChallengeId('')
      setEmailCode('')
      setEmailLicenseChoices([])
      setSelectedEmailLicenseId(null)
      queryClient.invalidateQueries({ queryKey: ['license-status', institutionId] })
      const baseMsg = licenseStatus?.document_id
        ? 'Signed license snapshot refreshed.'
        : 'Signed license verified and activated.'
      const remark = res.data?.approval_remark
      toast.success(remark ? `${baseMsg} (${remark})` : baseMsg, { duration: 6000 })
    },
    onError: (error: any) => {
      const detail = error.response?.data?.detail || error.message || ''
      if (typeof detail === 'string' && detail.includes('License authority URL is not configured')) {
        toast.error('License authority URL is not configured on the server. Configure LICENSE_AUTHORITY_URL in server .env, or use the Offline Activation workflow below for air-gapped sites.')
      } else {
        toast.error(`License activation or refresh failed: ${detail}`)
      }
    },
  })

  const startTrialMutation = useMutation({
    mutationFn: () => licenseApi.startTrial(institutionId),
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ['license-status', institutionId] })
      queryClient.invalidateQueries({ queryKey: ['license-status'] })
      toast.success(
        `30-Day Free Trial active (${res.data.days_remaining} days left · up to ${res.data.limits.max_students} students & ${res.data.limits.max_staff} staff).`,
      )
    },
    onError: (error: any) => {
      const detail = error.response?.data?.detail || error.message || 'Failed to start machine trial.'
      toast.error(typeof detail === 'string' ? detail : 'Failed to start machine trial.')
    },
  })

  const requestEmailCodeMutation = useMutation({
    mutationFn: (purpose: 'activation' | 'email_change') => licenseApi.requestEmailCode({
      purpose,
      email: licenseEmail.trim(),
      ...(purpose === 'email_change'
        ? { target_email: targetEmail.trim(), serial_number: licenseStatus?.serial_number || '' }
        : {}),
    }, institutionId),
    onSuccess: (response, purpose) => {
      setEmailPurpose(purpose)
      setEmailChallengeId(response.data.challenge_id)
      setEmailCode('')
      setEmailLicenseChoices([])
      setSelectedEmailLicenseId(null)
      setEmailChangeTargetStep(false)
      toast.success(purpose === 'email_change'
        ? 'If the license matches, a confirmation code was sent to the registered email.'
        : 'If the license matches, a verification code was sent to the registered email.')
    },
    onError: (error: any) => {
      toast.error(`Could not request an email verification code: ${error.response?.data?.detail || error.message}`)
    },
  })

  const verifyEmailCodeMutation = useMutation({
    mutationFn: () => licenseApi.verifyEmailCode(emailChallengeId, emailCode.trim(), institutionId),
    onSuccess: (response) => {
      if (emailPurpose === 'email_change' && response.data.stage === 'target_email') {
        setEmailChangeTargetStep(true)
        setEmailCode('')
        toast.success(response.data.message || 'A confirmation code was sent to the new email address.')
        return
      }
      if (emailPurpose === 'email_change' && response.data.registered_email) {
        setLicenseEmail(response.data.registered_email)
        setTargetEmail('')
        setEmailChallengeId('')
        setEmailCode('')
        setEmailChangeTargetStep(false)
        queryClient.invalidateQueries({ queryKey: ['license-status', institutionId] })
        toast.success('Registered license email updated after verifying both addresses.')
        return
      }
      const choices = response.data.licenses || []
      setEmailLicenseChoices(choices)
      setSelectedEmailLicenseId(choices.length === 1 ? choices[0].license_id : null)
      if (choices.length === 0) {
        toast.error('No eligible license was found for this verified email and institution.')
      } else {
        toast.success('Email verified. Select the license to activate on this installation.')
      }
    },
    onError: (error: any) => {
      toast.error(`Email verification failed: ${error.response?.data?.detail || error.message}`)
    },
  })

  const deactivateLicenseMutation = useMutation({
    mutationFn: () => licenseApi.deactivate(institutionId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['license-status', institutionId] })
      toast.success('This installation was deactivated. Use the registered email to activate it on another machine.')
    },
    onError: (error: any) => {
      toast.error(`License deactivation failed: ${error.response?.data?.detail || error.message}`)
    },
  })

  const createOfflineRequestMutation = useMutation({
    mutationFn: () => licenseApi.createOfflineRequest(serialNumber.trim(), registration, institutionId),
    onSuccess: (response) => {
      const requestFile = JSON.stringify(response.data, null, 2)
      const url = URL.createObjectURL(new Blob([requestFile], { type: 'application/json' }))
      const link = document.createElement('a')
      link.href = url
      link.download = `prathamone-offline-request-${serialNumber.trim().replace(/[^A-Za-z0-9-]/g, '')}.json`
      document.body.append(link)
      link.click()
      link.remove()
      window.setTimeout(() => URL.revokeObjectURL(url), 0)
      toast.success('Offline activation request downloaded. Keep this file and enter the activation key on the licensing website.')
    },
    onError: (error: any) => {
      toast.error(`Could not create offline activation request: ${error.response?.data?.detail || error.message}`)
    },
  })

  const importOfflineArtifactMutation = useMutation({
    mutationFn: (artifact: Record<string, unknown>) => licenseApi.importOfflineArtifact(artifact, institutionId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['license-status', institutionId] })
      toast.success('Signed offline license response imported and verified.')
    },
    onError: (error: any) => {
      toast.error(`Offline license import failed: ${error.response?.data?.detail || error.message}`)
    },
  })

  const handleOfflineArtifactFile = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file) return
    if (file.size > 64 * 1024) {
      toast.error('The signed license response file is too large.')
      return
    }
    try {
      const parsed: unknown = JSON.parse(await file.text())
      if (!isJsonObject(parsed)) {
        throw new Error('The selected file is not a license response object.')
      }
      importOfflineArtifactMutation.mutate(parsed)
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'The selected license response file is invalid.')
    }
  }

  const canActivateCode = Boolean(
    serialNumber.trim() && activationKey.trim() && isRegistrationComplete && registrationConfirmed,
  )
  const canActivateLegacy = Boolean(legacyLicenseKey.trim() && !serialNumber.trim() && !activationKey.trim())
  const canActivateEmail = Boolean(
    emailPurpose === 'activation' && emailChallengeId && emailLicenseChoices.length > 0 && selectedEmailLicenseId,
  )
  const certificateInstitutionName =
    licenseStatus?.registration?.institution_name?.trim() || 'Organization name not recorded'
  const certificateInstitutionAddress = licenseStatus?.registration
    ? [
        licenseStatus.registration.address?.trim(),
        [
          licenseStatus.registration.city?.trim(),
          licenseStatus.registration.state?.trim(),
          licenseStatus.registration.pincode?.trim(),
        ].filter(Boolean).join(', '),
      ].filter(Boolean).join(', ')
    : ''
  const verificationUrl = licenseStatus?.verification_url || null
  const certificateData = licenseStatus?.document_id
    ? {
        institutionName: certificateInstitutionName,
        institutionAddress: certificateInstitutionAddress || null,
        registeredEmail: licenseStatus.registered_email || null,
        mode: licenseStatus.mode,
        licenseStatus: licenseStatus.license_status,
        licenseId: licenseStatus.license_id,
        documentId: licenseStatus.document_id,
        serialNumber: licenseStatus.serial_number,
        edition: licenseStatus.edition === 'coaching-institute'
          ? APP_CONFIG.edition
          : licenseStatus.edition,
        licenseModel: licenseStatus.license_model,
        expiresAt: licenseStatus.expires_at,
        issuedAt: licenseStatus.issued_at,
        generatedAt: new Date().toISOString(),
        entitlements: formatLicenseCertificateEntitlements(licenseStatus.entitlements),
        verificationUrl,
      }
    : null
  const certificateEntitlements = certificateData
    ? groupLicenseCertificateEntitlements(certificateData.entitlements)
    : null
  const certificateStatus = certificateData
    ? getLicenseCertificateStatus(certificateData.licenseStatus, certificateData.mode, certificateData.expiresAt)
    : 'NOT RECORDED'
  const CertificateStatusIcon =
    certificateStatus.startsWith('ACTIVE') || certificateStatus.includes('GRACE') ? ShieldCheck : ShieldOff
  const certificateVerificationHost = (() => {
    try {
      return verificationUrl ? new URL(verificationUrl).host : null
    } catch {
      return 'Licensing authority'
    }
  })()

  useEffect(() => {
    let active = true
    setCertificateQrDataUrl(null)
    setCertificateQrError(null)
    if (!verificationUrl) return () => { active = false }

    createLicenseVerificationQrDataUrl(verificationUrl)
      .then((dataUrl) => {
        if (active) setCertificateQrDataUrl(dataUrl)
      })
      .catch((error: unknown) => {
        if (active) setCertificateQrError(error instanceof Error ? error.message : 'QR generation failed.')
      })
    return () => { active = false }
  }, [verificationUrl])

  const handleDownloadCertificate = async () => {
    if (!certificateData) return
    setIsCertificateBusy(true)
    try {
      const blob = await createLicenseCertificatePdf(certificateData)
      downloadLicenseCertificatePdf(blob, createLicenseCertificateFilename(certificateData))
      toast.success('License certificate PDF downloaded.')
    } catch (error) {
      toast.error(`Could not create the license certificate PDF: ${error instanceof Error ? error.message : 'Unknown error'}`)
    } finally {
      setIsCertificateBusy(false)
    }
  }

  const handleShareCertificate = async () => {
    if (!certificateData) return
    setIsCertificateBusy(true)
    try {
      const blob = await createLicenseCertificatePdf(certificateData)
      const result = await shareLicenseCertificatePdf(
        blob,
        createLicenseCertificateFilename(certificateData),
        certificateData.institutionName,
      )
      if (result === 'shared') toast.success('License certificate shared.')
      if (result === 'downloaded') toast('PDF saved. Attach it in your messaging or email app to share.')
    } catch (error) {
      toast.error(`Could not share the license certificate: ${error instanceof Error ? error.message : 'Unknown error'}`)
    } finally {
      setIsCertificateBusy(false)
    }
  }

  return (
    <div className="max-w-3xl space-y-5">
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
              <KeyRound className="h-5 w-5 text-primary-600" />
              PrathamOne EduOS License
            </h3>
            <p className="mt-1 text-sm text-slate-600">
              {isLicenseLoading
                ? 'Checking the license linked to this institution…'
                : hasVerifiedLicense
                  ? 'This verified license is linked to this installation. Registration and activation credentials are not needed again.'
                  : 'Activate the license for this institution. Registration and activation are bound to this installation.'}
            </p>
          </div>
          <button
            type="button"
            onClick={() => refetchLicenseStatus()}
            disabled={isTrainingMode || isLicenseLoading}
            className="rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-50 disabled:opacity-50"
            aria-label="Reload saved license status"
          >
            <RefreshCw className={`h-4 w-4 ${isLicenseLoading ? 'animate-spin' : ''}`} />
          </button>
        </div>

        {isTrainingMode ? (
          <p className="mt-5 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
            License activation is unavailable in Training Mode.
          </p>
        ) : (
          <>
            <div className="mt-5 grid gap-3 sm:grid-cols-2">
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">License state</p>
                <p className="mt-1 text-sm font-bold capitalize text-slate-900">
                  {licenseStatus?.mode || 'Loading'}
                  {licenseStatus?.provisional && (
                    <span className="ml-2 inline-flex items-center rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-semibold normal-case text-amber-800">
                      7-Day Provisional
                    </span>
                  )}
                </p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Edition / model</p>
                <p className="mt-1 text-sm font-bold text-slate-900">
                  {licenseStatus?.edition || 'Not activated'}
                  {licenseStatus?.license_model ? ` · ${licenseStatus.license_model.replace(/_/g, ' ')}` : ''}
                </p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Rollout</p>
                <p className="mt-1 text-sm font-bold capitalize text-slate-900">{licenseStatus?.rollout_stage || '—'}</p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Subscription expiry</p>
                <p className="mt-1 text-sm font-bold text-slate-900">{licenseStatus?.expires_at || 'No expiry date'}</p>
              </div>
            </div>

            {licenseStatus?.status_reason_message && (
              <div className="mt-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-900">
                <span className="font-bold">
                  {licenseStatus.status_reason_code ? `[${licenseStatus.status_reason_code}] ` : 'Status Notice: '}
                </span>
                {licenseStatus.status_reason_message}
              </div>
            )}
            {licenseStatus?.provisional && licenseStatus?.provisional_expires_at && (
              <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-900">
                <span className="font-bold">7-Day Provisional Review Active:</span> Valid immediately for uninterrupted use.
                If no administrator action or concurrent-seat conflict occurs by{' '}
                <span className="font-mono font-semibold">{licenseStatus.provisional_expires_at}</span>,
                it auto-clears automatically.
              </div>
            )}
            {licenseStatus?.document_id && (
              <p className="mt-3 break-all text-xs text-slate-500">
                Signed document ID: <span className="font-mono">{licenseStatus.document_id}</span>
              </p>
            )}
            {licenseStatus?.serial_number && (
              <p className="mt-1 break-all text-xs text-slate-500">
                License serial number: <span className="font-mono">{licenseStatus.serial_number}</span>
              </p>
            )}
            {licenseStatus?.document_id && (
              <p className="mt-1 text-xs text-slate-500">
                Signed snapshot issued: {licenseStatus.issued_at || 'Unknown'}
              </p>
            )}
            {certificateData && licenseStatus && (
              <section className="mt-5 space-y-3" aria-label="License certificate">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h4 className="text-sm font-bold text-slate-900">Branded license certificate</h4>
                    <p className="mt-0.5 text-xs text-slate-500">A print-ready customer copy of the verified signed license snapshot.</p>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      onClick={() => printReceiptElement({
                        elementId: 'license-certificate-print-content',
                        documentTitle: 'PrathamOne EduOS License Certificate',
                        paperSize: 'A4',
                      })}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                      aria-label="Print license certificate"
                    >
                      <Printer className="h-3.5 w-3.5" />
                      Print
                    </button>
                    <button
                      type="button"
                      onClick={handleDownloadCertificate}
                      disabled={isCertificateBusy}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-primary-700 px-3 py-2 text-xs font-semibold text-white hover:bg-primary-800 disabled:cursor-wait disabled:opacity-60"
                    >
                      <Download className="h-3.5 w-3.5" />
                      {isCertificateBusy ? 'Preparing…' : 'Download PDF'}
                    </button>
                    <button
                      type="button"
                      onClick={handleShareCertificate}
                      disabled={isCertificateBusy}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:cursor-wait disabled:opacity-60"
                    >
                      <Share2 className="h-3.5 w-3.5" />
                      Share PDF
                    </button>
                  </div>
                </div>

                <div
                  id="license-certificate-print-content"
                  data-testid="license-certificate"
                  data-paper-size="A4"
                  data-print-overflow="visible"
                  className="relative mx-auto max-w-[780px] overflow-hidden rounded-xl border border-slate-200 bg-white text-slate-900 shadow-xl"
                >
                  <header className="relative z-10 flex flex-wrap items-center justify-between gap-4 border-b-[4px] border-[#e16b1d] bg-[#002255] px-6 py-5 text-white sm:px-7">
                    <div data-testid="certificate-branding-row" className="min-w-0 shrink-0">
                      <img
                        src="/artwork/25112026/widelogofinal/batch_g55.svg"
                        alt="PrathamOne EduOS logo"
                        className="print-wide-logo h-11 w-auto object-contain"
                        style={{ height: '44px', width: 'auto' }}
                      />
                    </div>
                    <div data-testid="certificate-title-row" className="text-right">
                      <div className="inline-block rounded-full border border-slate-400/60 bg-white/10 px-4 py-1 text-[10px] font-bold uppercase tracking-[0.12em] text-white">
                        {(certificateData.edition || 'Edition not recorded').toUpperCase()}
                      </div>
                      <p className="mt-2 text-[10px] font-medium tracking-wide text-slate-300">
                        Customer Copy · Issued by PrathamOne EduOS
                      </p>
                    </div>
                  </header>

                  <div className="relative px-6 py-6 sm:px-7 space-y-5">
                    <div aria-hidden="true" className="pointer-events-none absolute inset-0 flex items-center justify-center overflow-hidden">
                      <img
                        src="/artwork/25112026/widelogofinal/batch_g52-2-2-2_icon.svg"
                        alt=""
                        className="h-auto w-[340px] opacity-[0.06]"
                      />
                    </div>

                    <div className="relative z-10 space-y-5">
                      <div className="flex items-center gap-2.5">
                        <span className="h-[2px] w-7 bg-[#f97316]" />
                        <span className="text-[10px] font-bold uppercase tracking-[0.18em] text-[#f97316]">
                          Software License Certificate
                        </span>
                      </div>

                      <div className="flex flex-wrap items-start justify-between gap-4">
                        <div className="min-w-0 flex-1">
                          <p className="text-[10px] font-semibold uppercase tracking-[0.14em] text-slate-500">
                            Licensed To
                          </p>
                          <h5 className="mt-0.5 break-words text-2xl font-extrabold leading-tight tracking-tight text-[#0a214a] sm:text-[28px]">
                            {certificateInstitutionName}
                          </h5>
                          {certificateInstitutionAddress && (
                            <p className="mt-1 break-words text-xs text-slate-500">{certificateInstitutionAddress}</p>
                          )}
                        </div>
                        <div
                          className={`flex min-w-[215px] items-center gap-3 rounded-lg border px-4 py-3 ${
                            certificateStatus.startsWith('ACTIVE')
                              ? 'border-emerald-200 bg-emerald-50/90 text-emerald-800'
                              : certificateStatus.includes('GRACE') || certificateStatus === 'PENDING RENEWAL'
                                ? 'border-amber-200 bg-amber-50/90 text-amber-800'
                                : 'border-rose-200 bg-rose-50/90 text-rose-800'
                          }`}
                        >
                          <span
                            className={`grid h-7 w-7 shrink-0 place-items-center rounded-full text-white ${
                              certificateStatus.startsWith('ACTIVE')
                                ? 'bg-emerald-600'
                                : certificateStatus.includes('GRACE') || certificateStatus === 'PENDING RENEWAL'
                                  ? 'bg-amber-600'
                                  : 'bg-rose-600'
                            }`}
                          >
                            <CertificateStatusIcon className="h-4 w-4" />
                          </span>
                          <div className="min-w-0">
                            <p className="text-sm font-extrabold uppercase leading-tight tracking-wide">
                              {certificateStatus}
                            </p>
                            <p className="mt-0.5 text-[10px] text-slate-600">
                              {certificateStatus.startsWith('ACTIVE')
                                ? `Status as of ${formatLicenseCertificateDateTime(certificateData.generatedAt || null)}`
                                : describeLicenseCertificateStatus(certificateStatus)}
                            </p>
                          </div>
                        </div>
                      </div>

                      <div className="grid gap-3 sm:grid-cols-3">
                        <div className="rounded border border-slate-200 border-l-[3.5px] border-l-[#0a214a] bg-slate-50/70 py-2.5 pl-3.5 pr-3">
                          <p className="text-[9px] font-semibold uppercase tracking-wider text-slate-500">Product Edition</p>
                          <p className="mt-1 break-words text-sm font-bold text-[#0a214a]">
                            {certificateData.edition || 'Not recorded'}
                          </p>
                        </div>
                        <div className="rounded border border-slate-200 border-l-[3.5px] border-l-[#0a214a] bg-slate-50/70 py-2.5 pl-3.5 pr-3">
                          <p className="text-[9px] font-semibold uppercase tracking-wider text-slate-500">License Model</p>
                          <p className="mt-1 break-words text-sm font-bold capitalize text-[#0a214a]">
                            {licenseStatus.license_model?.replace(/[_-]/g, ' ') || 'Not recorded'}
                          </p>
                        </div>
                        <div className="rounded border border-slate-200 border-l-[3.5px] border-l-[#f97316] bg-slate-50/70 py-2.5 pl-3.5 pr-3">
                          <p className="text-[9px] font-semibold uppercase tracking-wider text-slate-500">Valid Through</p>
                          <p className="mt-1 break-words text-sm font-bold text-[#0a214a]">
                            {formatLicenseCertificateValidThrough(licenseStatus.expires_at, licenseStatus.license_model)}
                          </p>
                        </div>
                      </div>

                      <section className="space-y-2">
                        <div className="flex items-center gap-2">
                          <h6 className="text-[10px] font-extrabold uppercase tracking-[0.16em] text-[#0a214a]">
                            Entitlements
                          </h6>
                          <span className="h-px flex-1 bg-slate-200" />
                        </div>
                        <div className="grid grid-cols-2 divide-x divide-y divide-slate-200 rounded border border-slate-200 bg-white sm:grid-cols-4 sm:divide-y-0">
                          {certificateEntitlements?.groups.map(({ label, value }) => {
                            const isFallback = value === 'Not recorded in signed snapshot' || value === 'Not recorded'
                            return (
                              <div key={label} className="min-w-0 px-3.5 py-2.5">
                                <p className="text-[9px] font-medium uppercase tracking-wide text-slate-500">{label}</p>
                                <p
                                  className={`mt-1 break-words text-xs ${
                                    isFallback ? 'font-medium text-slate-400' : 'font-bold text-[#0a214a]'
                                  }`}
                                >
                                  {isFallback ? 'Not recorded' : value}
                                </p>
                              </div>
                            )
                          })}
                        </div>
                        {certificateEntitlements?.groups.some(
                          ({ value }) => value === 'Not recorded in signed snapshot' || value === 'Not recorded',
                        ) && (
                          <p className="text-[10px] text-slate-500">
                            Entitlement scope is not stated in the signed snapshot. Refer to the signed license artifact for the authoritative terms.
                          </p>
                        )}
                        {certificateEntitlements?.other.length ? (
                          <p className="break-words text-[10px] leading-relaxed text-slate-600">
                            <span className="font-bold text-[#0a214a]">Other signed entitlements: </span>
                            {certificateEntitlements.other.map(({ key, value }) => `${key}: ${value}`).join(' · ')}
                          </p>
                        ) : null}
                      </section>

                      <section className="space-y-2.5">
                        <div className="flex items-center gap-2">
                          <span className="text-[10px] font-extrabold uppercase tracking-[0.15em] text-[#0a214a]">
                            License Record &amp; Verification
                          </span>
                          <span className="h-px flex-1 bg-slate-200" />
                        </div>
                        <div className="grid items-start gap-4 sm:grid-cols-[minmax(0,1fr)_175px]">
                          <dl className="divide-y divide-slate-200 text-xs">
                            {[
                              { label: 'License Serial', value: licenseStatus.serial_number || 'Not recorded', mono: true },
                              { label: 'License ID', value: licenseStatus.license_id || 'Not recorded', mono: false },
                              { label: 'Registered Email ID', value: certificateData.registeredEmail || 'Not recorded', mono: false },
                              { label: 'Signed Document Ref.', value: licenseStatus.document_id, mono: true },
                              { label: 'Certificate Generated', value: formatLicenseCertificateDateTime(certificateData.generatedAt || null), mono: false },
                              ...(licenseStatus.issued_at
                                ? [{ label: 'License Issued', value: formatLicenseCertificateDate(licenseStatus.issued_at), mono: false }]
                                : []),
                            ].map(({ label, value, mono }) => (
                              <div key={label} className="grid grid-cols-[165px_minmax(0,1fr)] items-center py-2">
                                <dt className="flex items-center gap-2 text-[10px] font-medium uppercase tracking-wide text-slate-500">
                                  <span className="h-1.5 w-1.5 shrink-0 rounded-full bg-[#e16b1d]" />
                                  <span>{label}</span>
                                </dt>
                                <dd className={`min-w-0 break-all font-medium text-slate-800 ${mono ? 'font-mono text-[11px]' : ''}`}>
                                  {value}
                                </dd>
                              </div>
                            ))}
                          </dl>

                          <div className="flex flex-col items-center rounded-md border border-slate-200 bg-white p-3 text-center">
                            {certificateQrDataUrl ? (
                              <img
                                src={certificateQrDataUrl}
                                alt={`Secure verification for license document ${licenseStatus.document_id}`}
                                className="h-24 w-24 rounded border border-slate-100 bg-white p-1"
                              />
                            ) : (
                              <p className="py-4 text-[10px] leading-relaxed text-slate-500">
                                {certificateQrError || (verificationUrl ? 'Preparing secure QR…' : 'Authority verification URL is not available.')}
                              </p>
                            )}
                            <p className="mt-2 text-[10px] font-bold text-[#0a214a]">Scan to verify this license</p>
                            {verificationUrl && (
                              <p className="mt-0.5 max-w-full break-all text-[9px] text-slate-500">
                                {certificateVerificationHost}
                              </p>
                            )}
                          </div>
                        </div>
                      </section>

                      <div className="rounded border border-slate-200 border-l-[3.5px] border-l-[#c58a18] bg-slate-50/70 py-2.5 pl-3.5 pr-4">
                        <p className="text-[10px] font-bold uppercase tracking-wide text-[#0a214a]">Document Note</p>
                        <p className="mt-0.5 text-[11px] leading-relaxed text-slate-600">
                          This branded summary is provided for customer reference and is not a replacement for the signed license artifact. License validity is determined by the verified signed snapshot and licensing authority.
                        </p>
                      </div>

                      <div className="grid items-center gap-4 border-t border-slate-200 pt-4 sm:grid-cols-[1fr_auto_1fr]">
                        <div className="space-y-1.5 justify-self-start">
                          <div
                            data-testid="certificate-issuer-badge"
                            className="inline-flex items-center gap-2 rounded border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-xs font-semibold text-emerald-800"
                          >
                            <ShieldCheck className="h-4 w-4 shrink-0 text-emerald-700" />
                            <span>Authorized License Issuer</span>
                          </div>
                          <p className="text-[10px] text-slate-500">For PrathamOne EduOS · Powered by SmritiSys</p>
                        </div>

                        <div className="flex justify-center">
                          <img
                            src="/artwork/25112026/widelogofinal/batch_g52-2-2-2_icon.svg"
                            alt=""
                            aria-hidden="true"
                            className="h-auto w-11 brightness-0"
                          />
                        </div>

                        <div
                          data-testid="certificate-signatory-group"
                          className="flex min-w-0 items-center justify-end gap-3 text-right sm:justify-self-end"
                        >
                          <div className="min-w-0">
                            <p className="text-[9px] font-semibold uppercase tracking-[0.14em] text-slate-500">
                              Authorized Signatory
                            </p>
                            <p className="mt-0.5 text-base font-extrabold text-[#0a214a]">Jawahar R. Mallah</p>
                            <p className="text-[10px] text-slate-500">Product Architect · SmritiSys &amp; AITDL Networks</p>
                          </div>
                          <img
                            src="/logo/license-issuer-signature.png"
                            alt="Authorized issuer signature of Jawahar R. Mallah"
                            className="h-12 w-32 shrink-0 object-contain object-left mix-blend-multiply"
                          />
                        </div>
                      </div>
                    </div>
                  </div>

                  <footer className="relative z-10 flex flex-wrap items-center justify-between gap-3 border-t-[3px] border-[#e16b1d] bg-[#002255] px-6 py-3 text-[10px] text-[#cad4e1] sm:px-7">
                    <span className="min-w-0 flex-1 font-medium">www.prathamone.com</span>
                    <div className="flex shrink-0 justify-center">
                      <img
                        src="/artwork/25112026/widelogofinal/batch_g55.svg"
                        alt="PrathamOne EduOS footer logo"
                        className="print-wide-logo h-6 w-auto object-contain"
                        style={{ height: '24px', width: 'auto' }}
                      />
                    </div>
                    <span className="min-w-0 flex-1 text-right font-medium">PrathamOne EduOS · Powered by SmritiSys</span>
                  </footer>
                </div>
              </section>
            )}
            {licenseStatus?.hardware_fingerprint && (
              <div className="mt-3 flex items-center justify-between p-3 rounded-xl border border-indigo-200 bg-indigo-50/50 text-xs">
                <div>
                  <span className="font-semibold text-indigo-900 block">Server Physical Hardware ID (Node-Lock):</span>
                  <span className="font-mono font-bold text-indigo-950">{licenseStatus.hardware_fingerprint}</span>
                </div>
                <button
                  type="button"
                  onClick={() => {
                    navigator.clipboard.writeText(licenseStatus.hardware_fingerprint || '')
                    toast.success('Hardware ID copied to clipboard!')
                  }}
                  className="px-2.5 py-1 bg-white border border-indigo-300 rounded-lg text-indigo-700 font-semibold text-xs hover:bg-indigo-50 shadow-2xs"
                >
                  Copy Hardware ID
                </button>
              </div>
            )}
            {['unavailable', 'retry_scheduled'].includes(licenseStatus?.refresh_status || '') && (
              <p className="mt-3 rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">
                The authority could not be reached. This signed snapshot is usable offline for up to {licenseStatus?.offline_validity_days || 7} days, followed by a 7-day grace period before Evaluation Mode.
              </p>
            )}
            {licenseStatus?.refresh_status === 'manual_required' && (
              <p className="mt-3 rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">
                Automatic license refresh is unavailable for this installation. Contact your system administrator or licensing support; do not re-enter your activation credentials.
              </p>
            )}
            {licenseStatus?.error && (
              <p className="mt-3 rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800">
                Signature status: {licenseStatus.error}
              </p>
            )}
            {!hasVerifiedLicense && !isLicenseLoading && !isLicenseStatusError && (
              <div className={`mt-4 rounded-xl border p-4 ${
                licenseStatus?.mode === 'trial'
                  ? 'border-indigo-200 bg-indigo-50/70 text-indigo-950'
                  : licenseStatus?.trial_expired
                    ? 'border-rose-200 bg-rose-50 text-rose-950'
                    : 'border-emerald-200 bg-emerald-50/70 text-emerald-950'
              }`}>
                <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                  <div>
                    <h4 className="flex items-center gap-2 text-sm font-bold">
                      <Clock className="h-4 w-4 shrink-0" />
                      {licenseStatus?.mode === 'trial'
                        ? `30-Day Machine Trial Active (${licenseStatus.trial_days_remaining ?? 30} days remaining)`
                        : licenseStatus?.trial_expired
                          ? '30-Day Unique-Machine Trial Expired'
                          : '30-Day Free Unique-Machine Trial'}
                    </h4>
                    <p className="mt-1 text-xs leading-relaxed opacity-90">
                      {licenseStatus?.mode === 'trial'
                        ? `Bound to this host hardware (${licenseStatus.trial_limits?.max_students ?? 100} students · ${licenseStatus.trial_limits?.max_staff ?? 25} staff · ${licenseStatus.trial_limits?.seats ?? 10} seats). Automatically reverts to read-only Evaluation Mode on expiry without deleting data.`
                        : licenseStatus?.trial_expired
                          ? 'This computer has finished its 30-day free trial. Entered records and reports stay readable; activate a commercial license below or use Training Mode.'
                          : `Use full Live features on this computer without a commercial license for 30 days (up to ${licenseStatus?.trial_limits?.max_students ?? 100} students & ${licenseStatus?.trial_limits?.max_staff ?? 25} staff), then auto-reverts to read-only Evaluation Mode.`}
                    </p>
                  </div>
                  {licenseStatus?.mode !== 'trial' && !licenseStatus?.trial_expired && (
                    <button
                      type="button"
                      onClick={() => startTrialMutation.mutate()}
                      disabled={!isEditMode || startTrialMutation.isPending}
                      title={!isEditMode ? 'Enable Edit Mode first' : 'Activate 30-day free trial on this computer'}
                      className="inline-flex shrink-0 items-center justify-center gap-2 rounded-lg bg-emerald-600 px-4 py-2 text-xs font-bold text-white hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-50"
                    >
                      <ShieldCheck className="h-4 w-4" />
                      {startTrialMutation.isPending ? 'Activating Trial…' : 'Start 30-Day Free Trial'}
                    </button>
                  )}
                </div>
              </div>
            )}
            {hasVerifiedLicense && (
              <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50 p-4">
                <p className="text-sm font-bold text-amber-950">Release this installation</p>
                <p className="mt-1 text-xs text-amber-900">
                  Deactivation requires an internet connection. It releases this device binding; your issued license and history remain unchanged.
                </p>
                <button
                  type="button"
                  onClick={() => {
                    if (window.confirm('Deactivate this installation and release its device binding? This requires internet access.')) {
                      deactivateLicenseMutation.mutate()
                    }
                  }}
                  disabled={!isEditMode || deactivateLicenseMutation.isPending || isTrainingMode}
                  className="mt-3 inline-flex items-center gap-2 rounded-lg border border-amber-300 bg-white px-3 py-2 text-sm font-semibold text-amber-950 hover:bg-amber-100 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  <ShieldOff className="h-4 w-4" />
                  {deactivateLicenseMutation.isPending ? 'Deactivating…' : 'Deactivate this device'}
                </button>
              </div>
            )}

            {hasVerifiedLicense ? (
              <>
                <div className="mt-6 rounded-xl border border-emerald-200 bg-emerald-50 p-4">
                  <h4 className="text-sm font-bold text-emerald-950">License registration complete</h4>
                  <p className="mt-1 text-sm text-emerald-900">
                    This signed license is already linked to this institution and installation. You do not need to register again or re-enter the serial number or activation key.
                  </p>
                  <p className="mt-2 text-sm text-emerald-900">
                    Registered license email: <span className="font-semibold">{licenseStatus?.registered_email || 'Not available'}</span>
                  </p>
                </div>
                <div className="mt-4 rounded-xl border border-slate-200 p-4">
                  <h5 className="text-sm font-bold text-slate-800">Change registered license email</h5>
                  <p className="mt-1 text-xs text-slate-600">
                    Verify a code sent to the current address, then verify a second code sent to the new address. Edit Mode is required.
                  </p>
                  <div className="mt-3 grid gap-2 sm:grid-cols-2">
                    <input
                      type="email"
                      maxLength={254}
                      value={licenseEmail}
                      onChange={(event) => setLicenseEmail(event.target.value)}
                      disabled={!isEditMode}
                      aria-label="Current registered license email"
                      placeholder="Current registered email"
                      className="rounded-lg border border-slate-300 px-3 py-2 text-sm disabled:bg-slate-50"
                    />
                    <input
                      type="email"
                      maxLength={254}
                      value={targetEmail}
                      onChange={(event) => setTargetEmail(event.target.value)}
                      disabled={!isEditMode}
                      aria-label="New registered license email"
                      placeholder="New registered email"
                      className="rounded-lg border border-slate-300 px-3 py-2 text-sm disabled:bg-slate-50"
                    />
                  </div>
                  {emailChallengeId && emailPurpose === 'email_change' && (
                    <p className="mt-2 text-xs text-slate-600">
                      {emailChangeTargetStep ? 'Enter the code sent to the new email address.' : 'Enter the code sent to the current email address.'}
                    </p>
                  )}
                  <div className="mt-2 flex flex-col gap-2 sm:flex-row">
                    {emailChallengeId && emailPurpose === 'email_change' ? (
                      <>
                        <input
                          inputMode="numeric"
                          autoComplete="one-time-code"
                          maxLength={8}
                          value={emailCode}
                          onChange={(event) => setEmailCode(event.target.value.replace(/\D/g, '').slice(0, 8))}
                          disabled={!isEditMode}
                          aria-label="Email change verification code"
                          placeholder="8-digit email code"
                          className="min-w-0 flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm disabled:bg-slate-50"
                        />
                        <button
                          type="button"
                          onClick={() => verifyEmailCodeMutation.mutate()}
                          disabled={!isEditMode || emailCode.length !== 8 || verifyEmailCodeMutation.isPending}
                          className="rounded-lg border border-slate-300 px-3 py-2 text-sm font-semibold text-slate-700 disabled:cursor-not-allowed disabled:opacity-50"
                        >
                          {verifyEmailCodeMutation.isPending ? 'Verifying…' : 'Verify code'}
                        </button>
                      </>
                    ) : (
                      <button
                        type="button"
                        onClick={() => requestEmailCodeMutation.mutate('email_change')}
                        disabled={!isEditMode || !licenseStatus?.serial_number ||
                          !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(licenseEmail.trim()) ||
                          !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(targetEmail.trim()) ||
                          requestEmailCodeMutation.isPending}
                        className="rounded-lg border border-slate-300 px-3 py-2 text-sm font-semibold text-slate-700 disabled:cursor-not-allowed disabled:opacity-50"
                      >
                        {requestEmailCodeMutation.isPending ? 'Sending…' : 'Start email change'}
                      </button>
                    )}
                  </div>
                </div>
              </>
            ) : isLicenseLoading ? (
              <p role="status" className="mt-6 rounded-xl border border-slate-200 bg-slate-50 p-4 text-sm text-slate-600">
                Checking the current license before showing activation options…
              </p>
            ) : isLicenseStatusError ? (
              <div role="alert" className="mt-6 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-900">
                <p>Could not verify the current license status. Activation and registration are hidden until the status check succeeds.</p>
                <button
                  type="button"
                  onClick={() => refetchLicenseStatus()}
                  className="mt-3 rounded-lg border border-rose-300 bg-white px-3 py-2 text-sm font-semibold"
                >
                  Retry license status check
                </button>
              </div>
            ) : hasRegisteredLicenseEmail ? (
              <div className="mt-6 rounded-xl border border-slate-200 p-4">
                <h4 className="text-sm font-bold text-slate-800">Activate this existing license</h4>
                <p className="mt-1 text-xs text-slate-600">
                  This installation was previously linked to a registered license. Verify the account email to reactivate it; registration details and serial or activation keys are not needed.
                </p>
                <div className="mt-3 flex flex-col gap-2 sm:flex-row">
                  <input
                    type="email"
                    maxLength={254}
                    value={licenseEmail}
                    onChange={(event) => setLicenseEmail(event.target.value)}
                    disabled={!isEditMode}
                    aria-label="Registered license email"
                    placeholder="Registered license email"
                    className="min-w-0 flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm disabled:bg-slate-50"
                  />
                  <button
                    type="button"
                    onClick={() => requestEmailCodeMutation.mutate('activation')}
                    disabled={!isEditMode || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(licenseEmail.trim()) || requestEmailCodeMutation.isPending}
                    className="rounded-lg border border-slate-300 px-3 py-2 text-sm font-semibold text-slate-700 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {requestEmailCodeMutation.isPending ? 'Sending…' : 'Send verification code'}
                  </button>
                </div>
                {emailChallengeId && emailPurpose === 'activation' && (
                  <div className="mt-3 space-y-3">
                    <div className="flex flex-col gap-2 sm:flex-row">
                      <input
                        inputMode="numeric"
                        autoComplete="one-time-code"
                        maxLength={8}
                        value={emailCode}
                        onChange={(event) => setEmailCode(event.target.value.replace(/\D/g, '').slice(0, 8))}
                        disabled={!isEditMode}
                        aria-label="Email verification code"
                        placeholder="8-digit email code"
                        className="min-w-0 flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm disabled:bg-slate-50"
                      />
                      <button
                        type="button"
                        onClick={() => verifyEmailCodeMutation.mutate()}
                        disabled={!isEditMode || emailCode.length !== 8 || verifyEmailCodeMutation.isPending}
                        className="rounded-lg border border-slate-300 px-3 py-2 text-sm font-semibold text-slate-700 disabled:cursor-not-allowed disabled:opacity-50"
                      >
                        {verifyEmailCodeMutation.isPending ? 'Verifying…' : 'Verify code'}
                      </button>
                    </div>
                    {emailLicenseChoices.length > 0 && (
                      <>
                        <LicenseChoiceCards
                          licenses={emailLicenseChoices}
                          selectedLicenseId={selectedEmailLicenseId}
                          onSelect={setSelectedEmailLicenseId}
                          disabled={!isEditMode}
                          legend="Choose the license that matches your records"
                          radioName="email-license-code"
                        />
                        <button
                          type="button"
                          onClick={() => activateLicenseMutation.mutate()}
                          disabled={!isEditMode || !canActivateEmail || activateLicenseMutation.isPending}
                          className="rounded-lg bg-primary-600 px-4 py-2 text-sm font-bold text-white disabled:cursor-not-allowed disabled:opacity-50"
                        >
                          {activateLicenseMutation.isPending ? 'Activating…' : 'Activate this installation'}
                        </button>
                      </>
                    )}
                  </div>
                )}
              </div>
            ) : (
              <div className="mt-6 border-t border-slate-100 pt-5">
              <h4 className="text-sm font-bold text-slate-800">Customer registration details</h4>
              <p className="mt-1 text-xs text-slate-500">
                These details are registered with the license authority. Values are prefilled from this institution profile and your account; correct them here if needed.
              </p>
              <div className="mt-3 grid gap-3 sm:grid-cols-2">
                <input aria-label="Institution name" required maxLength={200} value={registration.institution_name} onChange={(event) => updateRegistration('institution_name', event.target.value)} placeholder="Institution name" className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                <input aria-label="Contact name" required maxLength={120} value={registration.contact_name} onChange={(event) => updateRegistration('contact_name', event.target.value)} placeholder="Contact name" className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                <input aria-label="Contact email" required type="email" maxLength={254} value={registration.contact_email} onChange={(event) => updateRegistration('contact_email', event.target.value)} placeholder="Contact email" className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                <input aria-label="Phone number" required maxLength={50} value={registration.phone || ''} onChange={(event) => updateRegistration('phone', event.target.value)} placeholder="Phone number" className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                <input aria-label="Address (optional)" maxLength={300} value={registration.address || ''} onChange={(event) => updateRegistration('address', event.target.value)} placeholder="Address (optional)" className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                <input aria-label="City (optional)" maxLength={120} value={registration.city || ''} onChange={(event) => updateRegistration('city', event.target.value)} placeholder="City (optional)" className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                <input aria-label="State (optional)" maxLength={120} value={registration.state || ''} onChange={(event) => updateRegistration('state', event.target.value)} placeholder="State (optional)" className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                <input aria-label="Postal code (optional)" maxLength={30} value={registration.pincode || ''} onChange={(event) => updateRegistration('pincode', event.target.value)} placeholder="Postal code (optional)" className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                <input aria-label="Tax ID (optional)" maxLength={80} value={registration.tax_id || ''} onChange={(event) => updateRegistration('tax_id', event.target.value)} placeholder="Tax ID (optional)" className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
                <input aria-label="Website (optional)" maxLength={200} value={registration.website || ''} onChange={(event) => updateRegistration('website', event.target.value)} placeholder="Website (optional)" className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
              </div>
              <label className="mt-3 flex items-start gap-2 text-xs text-slate-600">
                <input type="checkbox" checked={registrationConfirmed} onChange={(event) => setRegistrationConfirmed(event.target.checked)} className="mt-0.5" />
                I confirm the institution, contact name, email, and phone are correct.
              </label>
              <div className="mt-5 rounded-xl border border-slate-200 bg-slate-50 p-4">
                <h5 className="flex items-center gap-2 text-sm font-bold text-slate-800">
                  <Mail className="h-4 w-4" />
                  Activate with registered email
                </h5>
                <p className="mt-1 text-xs text-slate-600">
                  Request a one-time code to activate an existing license on this installation without re-entering the serial or activation key.
                </p>
                <div className="mt-3 flex flex-col gap-2 sm:flex-row">
                  <input
                    type="email"
                    maxLength={254}
                    value={licenseEmail}
                    onChange={(event) => setLicenseEmail(event.target.value)}
                    aria-label="Registered license email"
                    placeholder="Registered license email"
                    className="min-w-0 flex-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                  />
                  <button
                    type="button"
                    onClick={() => requestEmailCodeMutation.mutate('activation')}
                    disabled={!isEditMode || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(licenseEmail.trim()) || requestEmailCodeMutation.isPending}
                    className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {requestEmailCodeMutation.isPending ? 'Sending…' : 'Send code'}
                  </button>
                </div>
                {emailChallengeId && emailPurpose === 'activation' && (
                  <div className="mt-3 space-y-3">
                    <div className="flex flex-col gap-2 sm:flex-row">
                      <input
                        inputMode="numeric"
                        autoComplete="one-time-code"
                        maxLength={8}
                        value={emailCode}
                        onChange={(event) => setEmailCode(event.target.value.replace(/\D/g, '').slice(0, 8))}
                        aria-label="Email verification code"
                        placeholder="8-digit email code"
                        className="min-w-0 flex-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                      />
                      <button
                        type="button"
                        onClick={() => verifyEmailCodeMutation.mutate()}
                        disabled={!isEditMode || emailCode.length !== 8 || verifyEmailCodeMutation.isPending}
                        className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-semibold text-slate-700 disabled:cursor-not-allowed disabled:opacity-50"
                      >
                        {verifyEmailCodeMutation.isPending ? 'Verifying…' : 'Verify code'}
                      </button>
                    </div>
                    {emailLicenseChoices.length > 0 && (
                      <LicenseChoiceCards
                        licenses={emailLicenseChoices}
                        selectedLicenseId={selectedEmailLicenseId}
                        onSelect={setSelectedEmailLicenseId}
                        disabled={!isEditMode}
                        legend="Choose the license that matches your records"
                        radioName="email-license-registration"
                      />
                    )}
                  </div>
                )}
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                <input
                  id="license-serial-number"
                  type="text"
                  autoComplete="off"
                  value={serialNumber}
                  onChange={(event) => setSerialNumber(event.target.value)}
                  placeholder="9-digit numeric serial"
                  aria-label="License serial number"
                  className="min-w-0 rounded-lg border border-slate-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
                />
                <input
                  id="license-activation-key"
                  type="password"
                  autoComplete="off"
                  value={activationKey}
                  onChange={(event) => setActivationKey(event.target.value)}
                  placeholder="16-character alphanumeric key"
                  aria-label="License activation key"
                  className="min-w-0 rounded-lg border border-slate-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
                />
              </div>
              <div className="mt-3 flex flex-col gap-3 sm:flex-row">
                <button
                  type="button"
                  onClick={() => activateLicenseMutation.mutate()}
                  disabled={!isEditMode || !(canActivateCode || canActivateLegacy || canActivateEmail) || activateLicenseMutation.isPending}
                  title={!isEditMode ? 'Enable Edit Mode before activating' : undefined}
                  className="inline-flex items-center justify-center gap-2 rounded-lg bg-primary-600 px-4 py-2 text-sm font-bold text-white hover:bg-primary-700 disabled:cursor-not-allowed disabled:bg-slate-300"
                >
                  {activateLicenseMutation.isPending ? <RefreshCw className="h-4 w-4 animate-spin" /> : <KeyRound className="h-4 w-4" />}
                  {isEditMode
                    ? (licenseStatus?.document_id ? 'Refresh signed license' : 'Activate license')
                    : 'Enable Edit Mode'}
                </button>
                <button
                  type="button"
                  onClick={() => createOfflineRequestMutation.mutate()}
                  disabled={!isEditMode || !serialNumber.trim() || !isRegistrationComplete || !registrationConfirmed || createOfflineRequestMutation.isPending}
                  className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  <Download className="h-4 w-4" />
                  Download offline request
                </button>
              </div>
              <label htmlFor="license-legacy-key" className="mb-1 mt-4 block text-xs font-semibold text-slate-700">
                Legacy license key (previously issued keys)
              </label>
              <div className="flex flex-col gap-3 sm:flex-row">
                <input
                  id="license-legacy-key"
                  type="password"
                  autoComplete="off"
                  value={legacyLicenseKey}
                  onChange={(event) => setLegacyLicenseKey(event.target.value)}
                  placeholder="Enter a legacy license key"
                  className="min-w-0 flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
                />
                <label className="relative overflow-hidden inline-flex cursor-pointer items-center justify-center gap-2 rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50">
                  <Upload className="h-4 w-4" />
                  Import offline response
                  <input
                    type="file"
                    accept="application/json,.json"
                    className="sr-only"
                    onChange={handleOfflineArtifactFile}
                    disabled={!isEditMode || importOfflineArtifactMutation.isPending}
                  />
                </label>
              </div>
              <p className="mt-2 text-xs text-slate-500">
                Registration details are taken from this institution profile and your signed-in account. Online activation requires internet access. For offline activation, download the request file, use it with the activation key on the licensing website from an internet-connected device, then import the signed response here. Both flows require Institution Admin or SysAdmin access and explicit Edit Mode.
              </p>
              </div>
            )}

            {!hasVerifiedLicense && (
              <CustomerLicenseReactivation
                institutionId={institutionId}
                hasExistingDocumentId={hasVerifiedLicense}
                variant="card"
              />
            )}

            {/* Plan & Module Entitlement Matrix */}
            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4" data-testid="plan-module-matrix">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h3 className="text-sm font-bold text-slate-900">Plan &amp; Module Entitlements</h3>
                  <p className="mt-0.5 text-xs text-slate-600">
                    Active edition: <span className="font-semibold text-slate-800">{licenseStatus?.edition || (isTrainingMode ? 'Training Sandbox' : 'Evaluation / Trial')}</span>
                    {' · '}Starter upgrades receive <span className="font-semibold text-emerald-700">100% pro-rata credit</span> toward Professional Institute.
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <Link
                    to="/install"
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
                  >
                    <span>Campus Wi-Fi &amp; Device Setup</span>
                    <ArrowUpRight className="h-3.5 w-3.5" />
                  </Link>
                  <a
                    href="https://wa.me/919323023007?text=Hi%20PrathamOne%20Team%2C%20I%20would%20like%20to%20upgrade%20our%20PrathamOne%20EduOS%20license%20to%20Professional%20Institute."
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
                  >
                    <span>Upgrade Plan (Save 34% on Pro)</span>
                    <ArrowUpRight className="h-3.5 w-3.5" />
                  </a>
                </div>
              </div>

              <div className="mt-3 grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
                {COMMERCIAL_PLAN_MODULE_PACKS.map((pack) => {
                  const unlockedCount = pack.moduleKeys.filter((k) =>
                    isLicenseModuleEnabled(licenseStatus, k, isTrainingMode)
                  ).length
                  const isPackActive = unlockedCount === pack.moduleKeys.length
                  const isPartial = unlockedCount > 0 && unlockedCount < pack.moduleKeys.length
                  return (
                    <div
                      key={pack.id}
                      className={`rounded-lg border p-3 text-xs ${
                        isPackActive
                          ? 'border-emerald-200 bg-white'
                          : isPartial
                          ? 'border-amber-200 bg-amber-50/40'
                          : 'border-amber-200 bg-amber-50/60'
                      }`}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <span className="font-bold text-slate-900">{pack.name}</span>
                        {isPackActive ? (
                          <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-semibold text-emerald-800">
                            <CheckCircle2 className="h-3 w-3" /> Active
                          </span>
                        ) : (
                          <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-semibold text-amber-800">
                            <Lock className="h-3 w-3" /> {isPartial ? 'Partial' : pack.addonPrice}
                          </span>
                        )}
                      </div>
                      <p className="mt-1 text-[11px] leading-relaxed text-slate-600">{pack.summary}</p>
                    </div>
                  )
                })}
              </div>
            </div>
          </>
        )}
      </section>
    </div>
  )
}

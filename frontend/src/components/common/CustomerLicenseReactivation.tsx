/**
 * @file        CustomerLicenseReactivation.tsx
 * @project     PrathamOne Academy Coaching Institute Management System
 * @module      frontend.components.common
 *
 * @author      Jawahar R. Mallah
 * @organization Smritisys & AITDL Networks
 * @client      Prashant Academy Coaching Institute
 * @copyright   Copyright (c) 2026 PrathamOne EduOS
 * @license     Proprietary
 *
 * @version     1.0.0
 * @created     2026-11-30
 * @updated     2026-11-30
 *
 * @description Shared customer-account (email & password) license reactivation workflow and device-history cards.
 */

import { useEffect, useState, type FormEvent } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { KeyRound, RefreshCw, UserCheck } from 'lucide-react'
import toast from 'react-hot-toast'
import { licenseApi, type LicenseActivationOption } from '../../api/endpoints'

function formatActivationHistoryDate(value: string | null | undefined) {
  if (!value) return 'date not recorded'
  const timestamp = Date.parse(value)
  return Number.isNaN(timestamp) ? value : new Intl.DateTimeFormat(undefined, { dateStyle: 'medium' }).format(timestamp)
}

export function LicenseChoiceCards({
  licenses,
  selectedLicenseId,
  onSelect,
  disabled,
  legend,
  radioName,
}: {
  licenses: LicenseActivationOption[]
  selectedLicenseId: number | null
  onSelect: (licenseId: number | null) => void
  disabled: boolean
  legend: string
  radioName: string
}) {
  return (
    <fieldset className="space-y-2">
      <legend className="mb-2 text-xs font-semibold text-slate-700">{legend}</legend>
      <div className="space-y-2">
        {licenses.map((license) => {
          const selected = selectedLicenseId === license.license_id
          const activeCount = license.activation_count ?? license.active_activation_count ?? 0
          const activationHistory = license.activation_history
          return (
            <label
              key={license.license_id}
              className={`block cursor-pointer rounded-xl border p-3 transition ${
                selected
                  ? 'border-primary-500 bg-primary-50 ring-1 ring-primary-200'
                  : 'border-slate-200 bg-white hover:border-slate-300'
              } ${disabled ? 'cursor-not-allowed opacity-70' : ''}`}
            >
              <span className="flex items-start gap-3">
                <input
                  type="radio"
                  name={radioName}
                  value={license.license_id}
                  checked={selected}
                  onChange={() => onSelect(license.license_id)}
                  disabled={disabled}
                  className="mt-1 accent-primary-600"
                />
                <span className="min-w-0 flex-1">
                  <span className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
                    <strong className="text-sm text-slate-900">
                      {license.product_name || 'PrathamOne EduOS'}
                      {license.edition ? ` · ${license.edition}` : ''}
                    </strong>
                    <span className="text-xs font-semibold text-slate-700">
                      {activeCount} of {license.seats} devices active
                    </span>
                  </span>
                  <span className="mt-1 block text-xs text-slate-600">
                    Serial: {license.serial_number || `License ${license.license_id}`}
                    {license.license_model ? ` · ${license.license_model.replace(/[_-]/g, ' ')}` : ''}
                  </span>
                  <span className="mt-1 block text-xs text-slate-600">
                    {license.status ? `Status: ${license.status.toLowerCase()}` : 'Status: active'}
                    {' · '}
                    {license.expires_at
                      ? `Valid through ${formatActivationHistoryDate(license.expires_at)}`
                      : 'No expiry date'}
                  </span>
                  {Boolean(license.transfer_cooldown_active) && (
                    <span className="mt-1 block text-xs font-semibold text-amber-800">
                      Transfer cooldown through {formatActivationHistoryDate(license.transfer_available_at)}.
                    </span>
                  )}
                  <span className="mt-2 block border-t border-slate-200 pt-2">
                    <span className="block text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                      Device history
                    </span>
                    {activationHistory === undefined ? (
                      <span className="mt-1 block text-xs text-slate-600">
                        Release history is unavailable; a previous device release cannot be confirmed here.
                      </span>
                    ) : activationHistory.length === 0 ? (
                      <span className="mt-1 block text-xs text-slate-600">
                        No device activation history recorded.
                      </span>
                    ) : (
                      <span className="mt-1 block space-y-1">
                        {activationHistory.map((activation) => (
                          <span key={activation.activation_id} className="block text-xs text-slate-700">
                            <strong>{activation.device_label}</strong>
                            {' · '}
                            {activation.status === 'active'
                              ? `Active${activation.last_seen_at ? ` · last seen ${formatActivationHistoryDate(activation.last_seen_at)}` : ''}`
                              : activation.status === 'released'
                                ? `${activation.release_source === 'customer' ? 'Released by customer' : 'Released by support'} · ${formatActivationHistoryDate(activation.deactivated_at)}`
                                : `Deactivated; release reason not recorded · ${formatActivationHistoryDate(activation.deactivated_at)}`}
                          </span>
                        ))}
                      </span>
                    )}
                  </span>
                </span>
              </span>
            </label>
          )
        })}
      </div>
    </fieldset>
  )
}

export interface CustomerLicenseReactivationProps {
  institutionId?: number
  hasExistingDocumentId?: boolean
  variant?: 'card' | 'embedded'
  onActivated?: () => void
  onError?: (message: string | null) => void
  radioName?: string
}

export default function CustomerLicenseReactivation({
  institutionId,
  hasExistingDocumentId = false,
  variant = 'card',
  onActivated,
  onError,
  radioName = 'customer-reactivation-license',
}: CustomerLicenseReactivationProps) {
  const queryClient = useQueryClient()
  const [customerEmail, setCustomerEmail] = useState('')
  const [customerPassword, setCustomerPassword] = useState('')
  const [customerSessionToken, setCustomerSessionToken] = useState<string | null>(null)
  const [customerLicenses, setCustomerLicenses] = useState<LicenseActivationOption[]>([])
  const [selectedCustomerLicenseId, setSelectedCustomerLicenseId] = useState<number | null>(null)
  const [reactivationRequestId, setReactivationRequestId] = useState<string | null>(null)
  const [reactivationStatus, setReactivationStatus] = useState<
    'idle' | 'pending' | 'approved' | 'rejected' | 'expired' | 'activating'
  >('idle')
  const [reactivationPhone, setReactivationPhone] = useState<string | null>(null)
  const [reactivationMessage, setReactivationMessage] = useState<string | null>(null)
  const [surrenderConfirmed, setSurrenderConfirmed] = useState(false)
  const [surrenderReason, setSurrenderReason] = useState('')
  const [surrenderedActivationId, setSurrenderedActivationId] = useState<number | null>(null)

  useEffect(() => {
    setCustomerEmail('')
    setCustomerPassword('')
    setCustomerSessionToken(null)
    setCustomerLicenses([])
    setSelectedCustomerLicenseId(null)
    setReactivationRequestId(null)
    setReactivationStatus('idle')
    setReactivationPhone(null)
    setReactivationMessage(null)
    setSurrenderConfirmed(false)
    setSurrenderReason('')
    setSurrenderedActivationId(null)
  }, [institutionId])

  const activateReactivationMutation = useMutation({
    onMutate: () => {
      if (reactivationRequestId) setReactivationStatus('activating')
    },
    mutationFn: (overridePayload: { reactivation_request_id: string }) =>
      licenseApi.activate(
        { reactivation_request_id: overridePayload.reactivation_request_id },
        institutionId,
      ),
    onSuccess: (res) => {
      setReactivationRequestId(null)
      setReactivationStatus('idle')
      onError?.(null)
      queryClient.invalidateQueries({ queryKey: ['license-status', institutionId] })
      queryClient.invalidateQueries({ queryKey: ['license-status'] })
      const baseMsg = hasExistingDocumentId
        ? 'Signed license snapshot refreshed.'
        : 'Signed license verified and activated.'
      const remark = res.data?.approval_remark || reactivationMessage
      toast.success(remark ? `${baseMsg} (${remark})` : baseMsg, { duration: 6000 })
      onActivated?.()
    },
    onError: (error: any) => {
      if (reactivationRequestId) setReactivationStatus('idle')
      const detail = error.response?.data?.detail || error.message || ''
      const msg =
        typeof detail === 'string' && detail.includes('License authority URL is not configured')
          ? 'License authority URL is not configured on the server. Configure LICENSE_AUTHORITY_URL in server .env, or use the Offline Activation workflow for air-gapped sites.'
          : `License activation or refresh failed: ${detail}`
      onError?.(msg)
      toast.error(msg)
    },
  })

  const loadCustomerLicensesMutation = useMutation({
    mutationFn: (token?: string) =>
      licenseApi.getCustomerReactivations(token || customerSessionToken || undefined, institutionId),
    onSuccess: (res) => {
      const list = res.data.licenses || []
      setCustomerLicenses(list)
      setSurrenderConfirmed(false)
      setSurrenderReason('')
      setSurrenderedActivationId(null)
      if (list.length === 1) {
        setSelectedCustomerLicenseId(list[0].license_id)
      } else {
        setSelectedCustomerLicenseId(null)
      }
      if (list.length === 0) {
        const emptyMsg = 'No eligible licenses found for this customer account.'
        onError?.(emptyMsg)
        toast.error(emptyMsg)
      } else {
        onError?.(null)
        toast.success(`Loaded ${list.length} eligible license(s).`)
      }
    },
    onError: (error: any) => {
      const msg = `Could not load eligible licenses: ${error.response?.data?.detail || error.message}`
      onError?.(msg)
      toast.error(msg)
    },
  })

  const customerLoginMutation = useMutation({
    mutationFn: () => licenseApi.customerLogin(customerEmail.trim(), customerPassword, institutionId),
    onSuccess: (res) => {
      setCustomerSessionToken(res.data.session_token)
      setCustomerPassword('')
      onError?.(null)
      toast.success('Signed in to PrathamOne customer account.')
      loadCustomerLicensesMutation.mutate(res.data.session_token)
    },
    onError: (error: any) => {
      const msg = `Customer account login failed: ${error.response?.data?.detail || error.message}`
      onError?.(msg)
      toast.error(msg)
    },
  })

  const requestReactivationMutation = useMutation({
    mutationFn: () => {
      if (!selectedCustomerLicenseId) {
        throw new Error('Please select an eligible license to reactivate.')
      }
      return licenseApi.requestCustomerReactivation(
        selectedCustomerLicenseId,
        customerSessionToken || undefined,
        institutionId,
        surrenderConfirmed,
        surrenderReason.trim(),
        surrenderConfirmed ? surrenderedActivationId || undefined : undefined,
      )
    },
    onSuccess: (res) => {
      const { id, status, registered_phone, message, decision_reason } = res.data
      const remark = decision_reason || message || null
      setReactivationRequestId(id)
      setReactivationPhone(registered_phone || null)
      setReactivationMessage(remark)

      if (status === 'approved') {
        setReactivationStatus('approved')
        onError?.(null)
        toast.success(
          remark
            ? `Reactivation approved (${remark}). Activating installation...`
            : 'Reactivation request approved! Activating installation...',
        )
        activateReactivationMutation.mutate({ reactivation_request_id: id })
      } else if (status === 'pending') {
        setReactivationStatus('pending')
        onError?.(null)
        toast.success('Reactivation request submitted and pending verification.')
      } else if (status === 'rejected') {
        setReactivationStatus('rejected')
        const rejectMsg = message || 'The reactivation request was rejected.'
        onError?.(rejectMsg)
        toast.error(rejectMsg)
      } else if (status === 'expired') {
        setReactivationStatus('expired')
        const expiredMsg = 'The reactivation request has expired.'
        onError?.(expiredMsg)
        toast.error(expiredMsg)
      }
    },
    onError: (error: any) => {
      const msg = `Reactivation request failed: ${error.response?.data?.detail || error.message}`
      onError?.(msg)
      toast.error(msg)
    },
  })

  useEffect(() => {
    if (!reactivationRequestId || reactivationStatus !== 'pending') return

    let cancelled = false
    const pollInterval = setInterval(async () => {
      try {
        const res = await licenseApi.pollCustomerReactivation(
          reactivationRequestId,
          customerSessionToken || undefined,
          institutionId,
        )
        if (cancelled) return
        const { status, registered_phone, message, decision_reason } = res.data
        const remark = decision_reason || message || null
        if (registered_phone) setReactivationPhone(registered_phone)
        if (remark) setReactivationMessage(remark)

        if (status === 'approved') {
          setReactivationStatus('approved')
          clearInterval(pollInterval)
          onError?.(null)
          toast.success(
            remark
              ? `Reactivation approved (${remark}). Activating license...`
              : 'Reactivation request approved! Activating license...',
          )
          activateReactivationMutation.mutate({ reactivation_request_id: reactivationRequestId })
        } else if (status === 'rejected') {
          setReactivationStatus('rejected')
          clearInterval(pollInterval)
          const rejectMsg = message || 'Reactivation request was rejected by support.'
          onError?.(rejectMsg)
          toast.error(rejectMsg)
        } else if (status === 'expired') {
          setReactivationStatus('expired')
          clearInterval(pollInterval)
          const expiredMsg = 'Reactivation request has expired. Please submit a new request.'
          onError?.(expiredMsg)
          toast.error(expiredMsg)
        }
      } catch (err: any) {
        console.warn('Polling reactivation status warning:', err)
      }
    }, 3000)

    return () => {
      cancelled = true
      clearInterval(pollInterval)
    }
  }, [reactivationRequestId, reactivationStatus, customerSessionToken, institutionId])

  const selectedCustomerLicense = customerLicenses.find(
    (license) => license.license_id === selectedCustomerLicenseId,
  )
  const hasSelectedLicenseHistory = Array.isArray(selectedCustomerLicense?.activation_history)
  const verifiedReleasedActivations =
    selectedCustomerLicense?.activation_history?.filter(
      (activation) => activation.status === 'released' && activation.release_source !== null,
    ) || []

  const handleLoginSubmit = (e: FormEvent) => {
    e.preventDefault()
    if (!customerEmail.trim() || !customerPassword || customerLoginMutation.isPending) return
    onError?.(null)
    customerLoginMutation.mutate()
  }

  const wrapperClassName =
    variant === 'card'
      ? 'mt-6 rounded-xl border border-indigo-200 bg-indigo-50/40 p-5 space-y-4'
      : 'space-y-4'

  return (
    <div className={wrapperClassName}>
      <div className="flex items-start justify-between gap-4">
        <div>
          <h4 className="text-sm font-bold text-slate-900 flex items-center gap-2">
            <UserCheck className="h-4 w-4 text-primary-600" />
            Reactivate with PrathamOne Customer Account
          </h4>
          <p className="mt-1 text-xs text-slate-600">
            Sign in with your existing account email and password to select and reactivate your eligible license on this installation. No activation keys or OTP required.
          </p>
        </div>
        {customerSessionToken && (
          <span className="inline-flex shrink-0 items-center gap-1.5 rounded-full bg-emerald-100 px-2.5 py-1 text-xs font-semibold text-emerald-800">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-600" />
            Account Authenticated
          </span>
        )}
      </div>

      {!customerSessionToken ? (
        <form onSubmit={handleLoginSubmit} className="space-y-3">
          <div className={variant === 'embedded' ? 'space-y-3' : 'grid gap-3 sm:grid-cols-2'}>
            <div>
              {variant === 'embedded' && (
                <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-1.5">
                  Customer Account Email
                </label>
              )}
              <input
                type="email"
                maxLength={254}
                value={customerEmail}
                onChange={(e) => setCustomerEmail(e.target.value)}
                disabled={customerLoginMutation.isPending}
                aria-label="Customer account email"
                placeholder="Account Email (e.g. customer@example.com)"
                className={
                  variant === 'embedded'
                    ? 'w-full px-3.5 py-2.5 text-sm border border-slate-300 rounded-xl focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 bg-white text-slate-900 placeholder:text-slate-400 shadow-sm disabled:bg-slate-100'
                    : 'w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm disabled:bg-slate-100'
                }
              />
            </div>
            <div>
              {variant === 'embedded' && (
                <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-1.5">
                  Customer Account Password
                </label>
              )}
              <input
                type="password"
                maxLength={256}
                value={customerPassword}
                onChange={(e) => setCustomerPassword(e.target.value)}
                disabled={customerLoginMutation.isPending}
                aria-label="Customer account password"
                placeholder="Account Password"
                className={
                  variant === 'embedded'
                    ? 'w-full px-3.5 py-2.5 text-sm border border-slate-300 rounded-xl focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 bg-white text-slate-900 placeholder:text-slate-400 shadow-sm disabled:bg-slate-100'
                    : 'w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm disabled:bg-slate-100'
                }
              />
            </div>
          </div>
          <button
            type="submit"
            disabled={!customerEmail.trim() || !customerPassword || customerLoginMutation.isPending}
            className={
              variant === 'embedded'
                ? 'inline-flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-bold text-white shadow-md shadow-indigo-600/20 hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50 transition-all'
                : 'inline-flex items-center gap-2 rounded-lg bg-primary-600 px-4 py-2 text-sm font-bold text-white hover:bg-primary-700 disabled:cursor-not-allowed disabled:opacity-50'
            }
          >
            {customerLoginMutation.isPending ? <RefreshCw className="h-4 w-4 animate-spin" /> : <UserCheck className="h-4 w-4" />}
            {customerLoginMutation.isPending ? 'Signing in…' : 'Sign In with Account'}
          </button>
        </form>
      ) : (
        <div className="space-y-4">
          <div>
            {customerLicenses.length > 0 ? (
              <LicenseChoiceCards
                licenses={customerLicenses}
                selectedLicenseId={selectedCustomerLicenseId}
                onSelect={(licenseId) => {
                  setSelectedCustomerLicenseId(licenseId)
                  setSurrenderConfirmed(false)
                  setSurrenderReason('')
                  setSurrenderedActivationId(null)
                }}
                disabled={reactivationStatus === 'pending' || activateReactivationMutation.isPending}
                legend="Choose the license that matches your records"
                radioName={radioName}
              />
            ) : (
              <p className="text-xs text-slate-500 italic">
                {loadCustomerLicensesMutation.isPending ? 'Loading eligible licenses…' : 'No eligible licenses found for this account.'}
              </p>
            )}
          </div>
          {verifiedReleasedActivations.length > 0 ? (
            <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-950">
              <label className="flex items-start gap-2">
                <input
                  type="checkbox"
                  checked={surrenderConfirmed}
                  onChange={(event) => {
                    setSurrenderConfirmed(event.target.checked)
                    if (!event.target.checked) {
                      setSurrenderReason('')
                      setSurrenderedActivationId(null)
                    }
                  }}
                  className="mt-0.5"
                  disabled={!selectedCustomerLicense || reactivationStatus === 'pending' || activateReactivationMutation.isPending}
                />
                <span>
                  <strong>Ask support to review a previously released device for this license.</strong>
                  <span className="mt-0.5 block text-amber-800">
                    This records your claim; it does not bypass seat limits or the transfer cooldown.
                  </span>
                </span>
              </label>
              {surrenderConfirmed && (
                <div className="mt-3 space-y-2">
                  <label className="block font-semibold text-amber-950">
                    Which released device?
                    <select
                      value={surrenderedActivationId || ''}
                      onChange={(event) =>
                        setSurrenderedActivationId(event.target.value ? Number(event.target.value) : null)
                      }
                      disabled={reactivationStatus === 'pending' || activateReactivationMutation.isPending}
                      className="mt-1 block w-full rounded-lg border border-amber-300 bg-white px-3 py-2 text-sm font-normal text-slate-900"
                    >
                      <option value="">Select a released device</option>
                      {verifiedReleasedActivations.map((activation) => (
                        <option key={activation.activation_id} value={activation.activation_id}>
                          {activation.device_label} · {formatActivationHistoryDate(activation.deactivated_at)}
                        </option>
                      ))}
                    </select>
                  </label>
                  <input
                    type="text"
                    value={surrenderReason}
                    onChange={(event) => setSurrenderReason(event.target.value)}
                    maxLength={300}
                    placeholder="Brief reason for this device release"
                    aria-label="Surrender reason"
                    className="block w-full rounded-lg border border-amber-300 bg-white px-3 py-2 text-sm text-slate-900"
                    disabled={reactivationStatus === 'pending' || activateReactivationMutation.isPending}
                  />
                </div>
              )}
            </div>
          ) : (
            selectedCustomerLicense && (
              <p className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700">
                {hasSelectedLicenseHistory
                  ? 'No verified device-release event is recorded for this license. You can still submit a standard request; support will review it if required.'
                  : 'Device-release history is unavailable for this license. You can still submit a standard request; support will review it if required.'}
              </p>
            )
          )}

          {reactivationStatus === 'pending' ? (
            <div className="rounded-xl border border-amber-300 bg-amber-50 p-4 text-amber-950 space-y-2">
              <div className="flex items-center gap-2 font-bold text-sm">
                <RefreshCw className="h-4 w-4 animate-spin text-amber-600" />
                Reactivation Request Pending Verification
              </div>
              <p className="text-xs text-amber-900 leading-relaxed">
                Support will call your registered phone{' '}
                {reactivationPhone ? <strong className="font-mono">{reactivationPhone}</strong> : 'on file'} to verify this device transfer.
                This application is automatically polling for approval and will complete activation once verified.
              </p>
              {reactivationMessage && (
                <p className="text-xs font-mono text-amber-800 bg-amber-100/60 p-2 rounded">
                  {reactivationMessage}
                </p>
              )}
              <button
                type="button"
                onClick={() => {
                  if (reactivationRequestId) {
                    licenseApi
                      .pollCustomerReactivation(reactivationRequestId, customerSessionToken || undefined, institutionId)
                      .then((res) => {
                        if (res.data.status === 'approved') {
                          setReactivationStatus('approved')
                          activateReactivationMutation.mutate({ reactivation_request_id: reactivationRequestId })
                        } else {
                          toast('Status is still pending verification.')
                        }
                      })
                  }
                }}
                className="text-xs font-semibold text-amber-900 underline hover:text-amber-950"
              >
                Check status now
              </button>
            </div>
          ) : reactivationStatus === 'rejected' ? (
            <div className="rounded-xl border border-rose-300 bg-rose-50 p-4 text-rose-950 text-xs">
              <strong>Request Rejected:</strong> {reactivationMessage || 'The reactivation request was rejected by support.'} Please contact support for assistance.
            </div>
          ) : reactivationStatus === 'expired' ? (
            <div className="rounded-xl border border-rose-300 bg-rose-50 p-4 text-rose-950 text-xs">
              <strong>Request Expired:</strong> The reactivation request has timed out. Please select your license and submit again.
            </div>
          ) : (
            <div className="flex flex-wrap items-center gap-3">
              <button
                type="button"
                onClick={() => requestReactivationMutation.mutate()}
                disabled={
                  !selectedCustomerLicenseId ||
                  (surrenderConfirmed && (!surrenderedActivationId || surrenderReason.trim().length < 10)) ||
                  requestReactivationMutation.isPending ||
                  activateReactivationMutation.isPending
                }
                className="inline-flex items-center gap-2 rounded-lg bg-primary-600 px-4 py-2 text-sm font-bold text-white hover:bg-primary-700 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {requestReactivationMutation.isPending || activateReactivationMutation.isPending ? (
                  <>
                    <RefreshCw className="h-4 w-4 animate-spin" />
                    Processing Reactivation…
                  </>
                ) : (
                  <>
                    <KeyRound className="h-4 w-4" />
                    Reactivate Selected License
                  </>
                )}
              </button>
              <button
                type="button"
                onClick={() => {
                  setCustomerSessionToken(null)
                  setCustomerLicenses([])
                  setSelectedCustomerLicenseId(null)
                  setReactivationStatus('idle')
                  setReactivationRequestId(null)
                  onError?.(null)
                }}
                className="text-xs text-slate-500 hover:text-slate-700 underline"
              >
                Sign out of customer account
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

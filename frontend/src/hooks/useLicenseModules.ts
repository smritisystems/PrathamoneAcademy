/**
 * @file        useLicenseModules.ts
 * @project     PrathamOne Academy Coaching Institute Management System
 * @module      frontend.hooks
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
 * @description Shared hook consuming cached /license/status entitlements to guard cross-module UI queries cleanly.
 */

import { useCallback } from 'react'
import { useQuery } from '@tanstack/react-query'
import { licenseApi } from '../api/endpoints'
import { useAuthStore } from '../store/authStore'
import { useEnvironmentStore } from '../store/environmentStore'
import { isLicenseModuleEnabled } from '../config/modules'
import type { LicenseStatusResponse } from '../types'

export function useLicenseModules() {
  const token = useAuthStore((s) => s.token)
  const selectedInstitutionId = useAuthStore((s) => s.selectedInstitutionId)
  const { dataEnvironment } = useEnvironmentStore()
  const isTrainingMode = dataEnvironment === 'TRAINING'

  const { data: licenseStatus } = useQuery<LicenseStatusResponse>({
    queryKey: ['license-status', selectedInstitutionId],
    queryFn: () => licenseApi.getStatus(selectedInstitutionId ?? undefined).then((res) => res.data),
    enabled: !!token && !isTrainingMode,
    staleTime: 60_000,
    retry: false,
  })

  const isModuleEnabled = useCallback(
    (licenseModuleKey: string | null | undefined) =>
      isLicenseModuleEnabled(licenseStatus, licenseModuleKey, isTrainingMode),
    [licenseStatus, isTrainingMode]
  )

  return {
    licenseStatus,
    isTrainingMode,
    activeModules: licenseStatus?.active_modules ?? ['all'],
    lockedModules: licenseStatus?.locked_modules ?? [],
    isModuleEnabled,
  }
}

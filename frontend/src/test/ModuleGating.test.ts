/**
 * @file        ModuleGating.test.ts
 * @project     PrathamOne Academy Coaching Institute Management System
 * @module      frontend.test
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
 * @description Unit tests for module-wise license visibility, path mapping, and HTTP 423 MODULE_LOCKED taxonomy.
 */

import { describe, expect, it } from 'vitest'
import { classifyError, USER_ERROR_SPECS } from '../utils/errorTaxonomy'
import { getPathLicenseModuleKey, isLicenseModuleEnabled } from '../config/modules'
import type { LicenseStatusResponse } from '../types'

describe('Module-wise license gating and 423 classification', () => {
  it('classifies HTTP 423 module entitlement errors as MODULE_LOCKED instead of DATA_LOAD_FAILURE', () => {
    const category = classifyError({
      response: {
        status: 423,
        data: { detail: 'The payroll module is not included in this license.' },
      },
    })
    expect(category).toBe('MODULE_LOCKED')
    expect(USER_ERROR_SPECS[category].primaryAction).toBe('open_licensing')
  })

  it('keeps standard 4xx data failures under DATA_LOAD_FAILURE', () => {
    const category = classifyError({
      response: {
        status: 400,
        data: { detail: 'Invalid student identifier' },
      },
    })
    expect(category).toBe('DATA_LOAD_FAILURE')
  })

  it('maps routes accurately and enforces locked_modules / active_modules except in Training Mode', () => {
    expect(getPathLicenseModuleKey('/teacher-payroll')).toBe('payroll')
    expect(getPathLicenseModuleKey('/reports/intelligence')).toBe('premium_analytics')
    expect(getPathLicenseModuleKey('/license-activation')).toBe('core')

    const starterStatus = {
      mode: 'active',
      active_modules: ['core', 'dashboard', 'students', 'billing'],
      locked_modules: ['payroll', 'eduboard', 'study_materials'],
    } as unknown as LicenseStatusResponse

    expect(isLicenseModuleEnabled(starterStatus, 'core', false)).toBe(true)
    expect(isLicenseModuleEnabled(starterStatus, 'billing', false)).toBe(true)
    expect(isLicenseModuleEnabled(starterStatus, 'payroll', false)).toBe(false)
    expect(isLicenseModuleEnabled(starterStatus, 'eduboard', false)).toBe(false)
    expect(isLicenseModuleEnabled(starterStatus, 'payroll', true)).toBe(true)
  })
})

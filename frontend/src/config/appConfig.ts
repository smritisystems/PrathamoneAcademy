/**
 * @file        appConfig.ts
 * @project     PrathamOne Academy Coaching Institute Management System
 * @module      frontend.config
 *
 * @author      Jawahar R. Mallah
 * @organization Smritisys & AITDL Networks
 * @client      Prashant Academy Coaching Institute
 * @copyright   Copyright (c) 2026 PrathamOne EduOS
 * @license     Proprietary
 *
 * @version     1.2.0
 * @created     2026-11-04
 * @updated     2026-11-29
 *
 * @description Centralized application metadata, edition branding, tenant defaults, and version configuration.
 */

import { BRANDING_CONFIG, useLiveSystemHealth, useLiveVersionDisplay } from './branding'

export const APP_CONFIG = {
  productName: BRANDING_CONFIG.productName,
  edition: BRANDING_CONFIG.edition,
  version: BRANDING_CONFIG.version,
  versionDisplay: `v${BRANDING_CONFIG.version}`,
  website: BRANDING_CONFIG.support.websiteDisplay,
  websiteUrl: BRANDING_CONFIG.support.website,
  defaultTenantName: BRANDING_CONFIG.defaultAcademyName,
  defaultTenantCode: BRANDING_CONFIG.defaultAcademyCode,
  defaultBranchName: BRANDING_CONFIG.defaultBranchName,
  defaultBranchCode: BRANDING_CONFIG.defaultBranchCode,
  parentOrganization: BRANDING_CONFIG.parentOrganization,
  products: BRANDING_CONFIG.products,
  salesSupport: BRANDING_CONFIG.salesSupport,
} as const

export { BRANDING_CONFIG, useLiveSystemHealth, useLiveVersionDisplay }

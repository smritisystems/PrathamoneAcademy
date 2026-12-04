/**
 * @file        endpoints.ts
 * @project     PrathamOne Academy Coaching Institute Management System
 * @module      frontend.api
 *
 * @author      Jawahar R. Mallah
 * @organization Smritisys & AITDL Networks
 * @client      Prashant Academy Coaching Institute
 * @copyright   Copyright (c) 2026 PrathamOne EduOS
 * @license     Proprietary
 *
 * @version     1.0.0
 * @created     2026-11-03
 * @updated     2026-12-04
 *
 * @description Centralized API client functions mapping all backend endpoints for academic, fees, and students.
 */

import apiClient from './client'
import type {
  CatalogueOverviewResponse,
  ChatRoomItem, ChatMessageItem, SendChatMessagePayload, CreateChatRoomPayload, MentionableEntityItem,
  DirectChatUserItem,
  PaymentPermissions,
  Institution, InstitutionBranch, AcademicYear, Board, Standard, Division,
  Student, FeeCategory, FeeStructure, FeeAssignment, FeeInvoice, FeeInvoiceCreatePayload,
  FeeInstallment, Payment, Receipt, DashboardStats, OutstandingDrilldownResponse, DashboardAnalyticsData,
  DashboardCollectionTrendsResponse,
  FeeCollectionRow, OutstandingRow, PaginatedResponse, User,
  FeeRegisterPreviewResponse, FeeRegisterImportExecutionResponse, FeeRegisterImportLog,
  StudentPortalDashboard, StudentAdminProfile, TimetableSlot, StudyMaterialItem, StudyMaterialStats,
  LibraryScopeEntry, LibraryBookmark, LibraryAnnotation, LibraryCollection, LibraryPolicies,
  LibraryAnalyticsSummary, LibraryEngagementResponse, LibraryReadingProgress,
  StudentDocumentItem, TestResultItem, UpcomingTestItem,
  FeeOverviewData, FeeRegisterEntry, PaymentReceiptListItem, PaymentTransactionItem,
  FormerStudentRecoveryResponse, BatchMonthlyMatrixResponse, MonthCollectionMatrixResponse,
  FeeDimensionAnalyticsResponse, StudentMonthlyPivotResponse,
  AcademicOverviewResponse, BatchRosterResponse,
  SupportedEntity, ImportPreviewResponse, ImportExecuteResult, ImportHistoryItem,
  ImportHistoryDetail, ExportFilterParams,
  UserManagementStats, UserListItem, UserListResponse, UserProfileWorkspaceData,
  UserCreatePayload, UserUpdatePayload,
  AcademicSubject, CanonicalSubject, SubjectLegacyMapping, SubjectMappingItem, SubjectDuplicateCheckResult, AcademicTimetableEntry, TimetableMatrixResponse, TimetableDocketResponse, EnrollmentRecord, EnrollmentStats,
  UnassignedStudent, BatchCapacityReportRow, AcademicDistributionReportRow, FacultyLoadReportRow,
  StaffMember, StaffProfileDetail, TeacherAssignmentItem, StaffAttendanceItem,
  StaffDailyAttendanceResponse, StaffLeaveItem, StaffDocumentTemplate, StaffDocumentRenderResponse,
  SysAdminOverview, SecurityAuditLogItem, SecurityAuditLogsResponse, UniversalEditPayload, SystemSettings,
  InstituteProfile, LookupItem, LookupsResponse, SettingAuditLogItem, AllSettingsState,
  DeviceBindingSettings, UserDeviceItem, RegisterDevicePayload, SecurityIncidentsResponse,
  NoticeBoardItem,
  MessageTemplateItem, CommunicationLogItem, CommunicationLogsResponse,
  ShareDocumentPayload, ShareDocumentResponse, RecipientItem, SendMessagePayload, ChannelDiagnostics, AutomationRules, FeeReminderQueueItem, AutomationTriggerStatus, StudentIdCardData, ScanCheckinResult,
  ExamMarksSheet, ExamAnalyticsData, StudentReportCardData,
  StudentExitPayload, StudentReactivatePayload, StudentLifecycleHistoryResponse,
  WithdrawalReportItem, WithdrawalAnalyticsResponse,
  SystemReleaseCurrent, SystemReleaseListItem, SystemReleaseDetail,
  PendingChangesResponse, ReleaseAuditLogItem,
  SystemUpdateCheckResponse, SystemUpdateStatusResponse,
  PaymentWorkflowConfig, RefundRecord, PaymentAuditLog,
  PaymentGatewayConfig, OnlineOrderResponse, OnlinePaymentVerifyPayload, OnlinePaymentVerifyResult,
  NavigationConfigResponse, NavigationSuggestion, RecentVisitItem, NavigationPolicy, NavigationPreference,
  TeacherDashboardData, StaffDashboardData, StaffLifecyclePayload, EmployeeActivityHistoryItem,
  CodexConfig, CodexMappingProfile, CodexMappingVersion, CodexScopeAssignment, CodexAuditLogItem, CodexConfigResponse,
  LeadItem, LeadFollowUpItem, LeadDemoClassItem, LeadDossierResponse, LeadKanbanResponse, LeadMetricsSummary,
  FollowUpQueueItem, FollowUpQueueResponse, DemoClassQueueItem, DemoClassQueueResponse,
  LeadSourceSummaryItem, LeadSourcesResponse, CampaignSummaryItem, CampaignsResponse,
  CrmReportsAnalytics, CrmConfigSettings,
  HomeworkAssignmentItem, CheckingRegisterStudent, StudentPortalHomeworkItem,
  AcademicActivityRegisterItem, TeacherHomeworkDashboard, DailyHomeworkRegisterReport,
  HomeworkSettingsConfig, HomeworkFileUploadResponse, HomeworkRecipientPreviewStudent,
  StudentAssignmentOverride, HomeworkAttachment, StudentHomeworkDashboard,
  HomeworkNotificationItem, BatchHomeworkReport, InstituteHomeworkAnalytics,
  PlanningItem, PlanningPayload, PlanningHistoryItem,
  ReportKPIItem, ReportInsightItem, ReportIntelligencePayload, CalculationDefinitionItem,
  HousekeepingOverview, HousekeepingBackupItem, HousekeepingPolicy,
  HousekeepingCreateBackupResponse, HousekeepingVerifyResponse, HousekeepingPruneResponse,
  HousekeepingDrillResponse, HousekeepingRestoreResponse, HousekeepingVacuumResponse,
  HousekeepingReconciliationResult, HousekeepingHistoryEvent,
  HousekeepingIntegrityReport, HousekeepingIntegrityRepairResponse,
  HousekeepingStorageTelemetry, HousekeepingCleanOrphansResponse,
  HousekeepingLogCleanupPreview, HousekeepingLogCleanupExecuteResponse,
  HousekeepingAlertsSummary, HousekeepingAlertNotifyResponse,
  BackupDestination, DestinationTestResult, BackupDispatchResult,
  BranchDigestItem,
  BranchDigestIngestPayload,
  BranchRollupResponse,
  BranchRollupSyncConfig,
  BranchRollupSyncConfigPayload,
  HelpCategory, HelpArticleSummary, HelpArticleDetail, HelpArticleRevision,
  HelpSearchResponse, ContextualHelpResolution, HelpProductAndVersionResponse,
  HelpSystemInfoResponse, HelpLanAccessResponse, SupportRequestItem,
  EduBoardContextResponse, EduBoardSettingsConfig, EduBoardSummaryItem,
  EduBoardDetailItem, EduBoardRevisionItem, EduBoardReportsSummary, EduBoardPageItem,
  EduBoardPreferencesResponse, EduBoardDisplayPrefsValues,
  EduBoardPopoutMode, EduBoardPopoutLaunchResponse, EduBoardPopoutResolveResponse,
  EduBoardBackgroundStyle,
  LicenseActivationResponse, LicenseStatusResponse,
} from '../types'
import type { FormCatalogItem, RenderedFormPayload, FormAuditLogItem } from '../types/forms'

// ─── Auth ─────────────────────────────────────────────────────────────────────

export const authApi = {
  login: (
    username: string,
    password: string,
    deviceMeta?: {
      fingerprint?: string
      name?: string
      type?: string
      browser?: string
      os?: string
      consent?: boolean
    }
  ) => {
    const form = new FormData()
    form.append('username', username)
    form.append('password', password)
    const customHeaders: Record<string, string> = { 'Content-Type': 'multipart/form-data' }
    if (deviceMeta?.fingerprint) customHeaders['x-device-fingerprint'] = deviceMeta.fingerprint
    if (deviceMeta?.name) customHeaders['x-device-name'] = deviceMeta.name
    if (deviceMeta?.type) customHeaders['x-device-type'] = deviceMeta.type
    if (deviceMeta?.browser) customHeaders['x-device-browser'] = deviceMeta.browser
    if (deviceMeta?.os) customHeaders['x-device-os'] = deviceMeta.os
    if (deviceMeta?.consent) customHeaders['x-device-consent'] = 'true'

    return apiClient.post<{
      access_token: string
      token_type: string
      user: User
    }>('/auth/login', form, {
      headers: customHeaders,
    })
  },
  logout: () => apiClient.post<{ message: string }>('/auth/logout'),
  getMe: () => apiClient.get<User>('/auth/me'),
  changePassword: (current_password: string, new_password: string) =>
    apiClient.post<{ message: string }>('/auth/change-password', {
      current_password,
      new_password,
    }),
}

// ─── Dashboard ────────────────────────────────────────────────────────────────

export const dashboardApi = {
  getStats: (params?: {
    academic_year_id?: number | string
    institution_id?: number | string
    board_id?: number | string
    standard_id?: number | string
    division_id?: number | string
    status?: string
    include_all_statuses?: boolean
  }) => apiClient.get<DashboardStats>('/dashboard/stats', { params }),
  getCollectionTrends: (params?: {
    granularity?: 'month' | 'year' | 'day'
    month?: string
    academic_year_id?: number | string
    institution_id?: number | string
    board_id?: number | string
    standard_id?: number | string
    division_id?: number | string
  }) => apiClient.get<DashboardCollectionTrendsResponse>('/dashboard/collection-trends', { params }),
  getOutstandingDrilldown: (params?: {
    academic_year_id?: number | string
    institution_id?: number | string
    board_id?: number | string
    standard_id?: number | string
    division_id?: number | string
    status?: string
    aging_bucket?: string
    is_overdue?: boolean
    search?: string
    limit?: number
    offset?: number
  }) => apiClient.get<OutstandingDrilldownResponse>('/dashboard/outstanding-drilldown', { params }),
  getReconciliation: (params?: {
    academic_year_id?: number | string
    institution_id?: number | string
  }) => apiClient.get<any[]>('/dashboard/reconciliation', { params }),
  getAnalytics: (params?: {
    academic_year_id?: number | string
    institution_id?: number | string
    board_id?: number | string
    standard_id?: number | string
    division_id?: number | string
  }) => apiClient.get<DashboardAnalyticsData>('/dashboard/analytics', { params }),
}

// ─── Institutions ─────────────────────────────────────────────────────────────

export const institutionsApi = {
  list: () => apiClient.get<Institution[]>('/institutions/'),
  getPublicBranding: (params?: { institution_id?: number; branch_id?: number }) =>
    apiClient.get<Institution>('/institutions/public/branding', { params }),
  get: (id: number | string) => apiClient.get<Institution>(`/institutions/${id}`),
  create: (data: Partial<Institution>) => apiClient.post<Institution>('/institutions/', data),
  update: (id: number | string, data: Partial<Institution>) =>
    apiClient.put<Institution>(`/institutions/${id}`, data),
  listBranches: (institutionId: number | string, includeInactive = false) =>
    apiClient.get<InstitutionBranch[]>(`/institutions/${institutionId}/branches`, {
      params: includeInactive ? { include_inactive: true } : undefined,
    }),
  createBranch: (institutionId: number | string, data: Partial<InstitutionBranch>) =>
    apiClient.post<InstitutionBranch>(`/institutions/${institutionId}/branches`, data),
  updateBranch: (institutionId: number | string, branchId: number | string, data: Partial<InstitutionBranch>) =>
    apiClient.put<InstitutionBranch>(`/institutions/${institutionId}/branches/${branchId}`, data),
  deactivateBranch: (institutionId: number | string, branchId: number | string) =>
    apiClient.delete<{ status: string; id: number; is_active: boolean }>(
      `/institutions/${institutionId}/branches/${branchId}`
    ),
  getBranchRollup: (institutionId: number | string) =>
    apiClient.get<BranchRollupResponse>(`/institutions/${institutionId}/branch-rollup`),
  syncLocalBranchDigest: (institutionId: number | string) =>
    apiClient.post<{ status: string; snapshot: BranchDigestItem }>(
      `/institutions/${institutionId}/branch-rollup/sync-local`
    ),
  ingestBranchDigest: (institutionId: number | string, data: BranchDigestIngestPayload) =>
    apiClient.post<{ status: string; snapshot: BranchDigestItem }>(
      `/institutions/${institutionId}/branch-rollup/ingest`,
      data
    ),
  getBranchRollupConfig: (institutionId: number | string) =>
    apiClient.get<BranchRollupSyncConfig>(`/institutions/${institutionId}/branch-rollup/config`),
  updateBranchRollupConfig: (institutionId: number | string, data: BranchRollupSyncConfigPayload) =>
    apiClient.put<BranchRollupSyncConfig>(`/institutions/${institutionId}/branch-rollup/config`, data),
  pushBranchDigestToHub: (institutionId: number | string) =>
    apiClient.post<{ status: string; pushed_at: string; branch_code: string; hub_status_code: number }>(
      `/institutions/${institutionId}/branch-rollup/push-hub`
    ),
}

// ─── Academic Years ───────────────────────────────────────────────────────────

export const academicYearsApi = {
  list: (institution_id?: number | string) =>
    apiClient.get<AcademicYear[]>('/academic-years/', { params: { institution_id } }),
  get: (id: number | string) => apiClient.get<AcademicYear>(`/academic-years/${id}`),
  create: (data: Partial<AcademicYear> & { institution_id: number | string }) =>
    apiClient.post<AcademicYear>('/academic-years/', data),
}

// ─── Boards ───────────────────────────────────────────────────────────────────

export const boardsApi = {
  list: (institution_id?: number | string) =>
    apiClient.get<Board[]>('/boards/', { params: { institution_id } }),
  get: (id: number | string) => apiClient.get<Board>(`/boards/${id}`),
  create: (data: { institution_id: number | string; name: string; code: string; description?: string }) =>
    apiClient.post<Board>('/boards/', data),
  update: (id: number | string, data: Partial<Board>) =>
    apiClient.put<Board>(`/boards/${id}`, data),
  toggleStatus: (id: number | string) =>
    apiClient.put<{ id: number; is_active: boolean; message: string }>(`/boards/${id}/toggle-status`),
  delete: (id: number | string) =>
    apiClient.delete<{ message: string; id: number }>(`/boards/${id}`),
}

// ─── Standards ────────────────────────────────────────────────────────────────

export const standardsApi = {
  list: (params?: { institution_id?: number | string; board_id?: number | string } | number | string, board_id?: number | string) => {
    const queryParams = typeof params === 'object' && params !== null
      ? params
      : { institution_id: params, board_id }
    return apiClient.get<Standard[]>('/standards/', { params: queryParams })
  },
  get: (id: number | string) => apiClient.get<Standard>(`/standards/${id}`),
  create: (data: Partial<Standard> & { institution_id: number | string; level?: number; order_number?: number; name: string }) =>
    apiClient.post<Standard>('/standards/', data),
  update: (id: number | string, data: Partial<Standard>) =>
    apiClient.put<Standard>(`/standards/${id}`, data),
  delete: (id: number | string) =>
    apiClient.delete<{ message: string; id: number }>(`/standards/${id}`),
  getOverview: (params?: { institution_id?: number | string; academic_year_id?: number | string }) =>
    apiClient.get<AcademicOverviewResponse>('/standards/academic-overview', { params }),
  getSettings: () =>
    apiClient.get<{
      defaultBatchCapacity: number
      enforceCapacityStrict: boolean
      preventTimetableConflicts: boolean
      academicYearName: string
      autoRollNumberFormat: string
    }>('/standards/academic-settings'),
  updateSettings: (data: {
    defaultBatchCapacity: number
    enforceCapacityStrict: boolean
    preventTimetableConflicts: boolean
    academicYearName: string
    autoRollNumberFormat: string
  }) =>
    apiClient.put<{
      settings: {
        defaultBatchCapacity: number
        enforceCapacityStrict: boolean
        preventTimetableConflicts: boolean
        academicYearName: string
        autoRollNumberFormat: string
      }
      message: string
    }>('/standards/academic-settings', data),
}

// ─── Subjects ─────────────────────────────────────────────────────────────────

export const subjectsApi = {
  list: (params?: { standard_id?: number | string; search?: string }) =>
    apiClient.get<AcademicSubject[]>('/subjects/', { params }),
  get: (id: number | string) => apiClient.get<AcademicSubject>(`/subjects/${id}`),
  create: (data: {
    standard_id: number | string
    name: string
    code?: string
    max_marks?: number
    passing_marks?: number
    is_core?: boolean
    category?: string
    aliases?: string
  }) =>
    apiClient.post<AcademicSubject>('/subjects/', data),
  update: (id: number | string, data: Partial<AcademicSubject>) =>
    apiClient.put<AcademicSubject>(`/subjects/${id}`, data),
  delete: (id: number | string) =>
    apiClient.delete<{ message: string; id: number }>(`/subjects/${id}`),

  // Canonical Subject Master
  listCanonical: (params?: { category?: string; search?: string; include_inactive?: boolean }) =>
    apiClient.get<CanonicalSubject[]>('/subjects/canonical', { params }),
  getCanonical: (id: number | string) =>
    apiClient.get<CanonicalSubject>(`/subjects/canonical/${id}`),
  createCanonical: (
    data: { name: string; code: string; category?: string; description?: string; aliases?: string },
    params?: { force?: boolean }
  ) => apiClient.post<{ id: number; name: string; code: string; category: string; message: string }>('/subjects/canonical', data, { params }),
  updateCanonical: (id: number | string, data: Partial<CanonicalSubject>) =>
    apiClient.put<{ id: number; message: string }>(`/subjects/canonical/${id}`, data),
  deleteCanonical: (id: number | string) =>
    apiClient.delete<{ id: number; message: string }>(`/subjects/canonical/${id}`),

  // Applicability Mappings
  listMappings: (params?: {
    canonical_subject_id?: number | string
    standard_id?: number | string
    board_id?: number | string
    academic_year_id?: number | string
    search?: string
  }) => apiClient.get<SubjectMappingItem[]>('/subjects/mappings', { params }),
  createMapping: (data: {
    canonical_subject_id: number
    standard_id: number
    board_id?: number | null
    academic_year_id?: number | null
    curriculum_code?: string
    display_name?: string
    max_marks?: number
    pass_marks?: number
    is_optional?: boolean
    display_order?: number
  }) => apiClient.post<{ id: number; message: string; canonical_name: string; standard_name: string }>('/subjects/mappings', data),
  updateMapping: (id: number | string, data: Partial<SubjectMappingItem>) =>
    apiClient.put<{ id: number; message: string }>(`/subjects/mappings/${id}`, data),
  deleteMapping: (id: number | string) =>
    apiClient.delete<{ id: number; message: string }>(`/subjects/mappings/${id}`),

  // Live duplicate detection
  checkDuplicate: (name: string) =>
    apiClient.get<SubjectDuplicateCheckResult>('/subjects/duplicate-check', { params: { name } }),

  // Resolution and Legacy mappings
  resolve: (identifier: string | number, params?: { standard_id?: number | string; id_type?: 'legacy' | 'canonical' | 'auto' }) =>
    apiClient.get<any>(`/subjects/resolve/${identifier}`, { params }),
  listLegacyMappings: () =>
    apiClient.get<SubjectLegacyMapping[]>('/subjects/legacy-mappings'),
}

// ─── Timetable ────────────────────────────────────────────────────────────────

export const timetableApi = {
  list: (params?: {
    division_id?: number | string
    standard_id?: number | string
    board_id?: number | string
    day_of_week?: string
    room_number?: string
    teacher_id?: number | string
  }) => apiClient.get<AcademicTimetableEntry[]>('/timetable/', { params }),
  getRooms: () => apiClient.get<string[]>('/timetable/rooms'),
  getMatrix: (params?: {
    division_id?: number | string
    standard_id?: number | string
    teacher_id?: number | string
    room_number?: string
  }) => apiClient.get<TimetableMatrixResponse>('/timetable/matrix', { params }),
  getExportDocket: (params?: {
    division_id?: number | string
    teacher_id?: number | string
  }) => apiClient.get<TimetableDocketResponse>('/timetable/export/docket', { params }),
  batchGenerateSlots: (data: {
    division_id: number | string
    subject_id: number | string
    teacher_id?: number | string
    room_number?: string
    period_duration_mins?: number
    start_time?: string
    number_of_periods?: number
    break_after_period?: number
    break_duration_mins?: number
    days?: string[]
  }) => apiClient.post<{ message: string; created_count: number }>('/timetable/batch-generate-slots', data),
  checkConflict: (data: {
    day_of_week: string
    start_time: string
    end_time: string
    room_number?: string
    division_id?: number | string
    teacher_id?: number | string
    exclude_entry_id?: number | string
  }) => apiClient.post<{ has_conflict: boolean; conflict_type?: string; details?: string; message?: string }>('/timetable/check-conflict', data),
  create: (data: {
    division_id: number | string
    subject_id: number | string
    day_of_week: string
    start_time: string
    end_time: string
    room_number: string
    teacher_id?: number | string
  }) => apiClient.post<AcademicTimetableEntry>('/timetable/', data),
  update: (id: number | string, data: Partial<AcademicTimetableEntry>) =>
    apiClient.put<AcademicTimetableEntry>(`/timetable/${id}`, data),
  delete: (id: number | string) =>
    apiClient.delete<{ message: string; id: number }>(`/timetable/${id}`),
}

// ─── Enrollments ──────────────────────────────────────────────────────────────

export const enrollmentsApi = {
  getStats: (academic_year_id?: number | string) =>
    apiClient.get<EnrollmentStats>('/enrollments/stats', { params: { academic_year_id } }),
  list: (params?: {
    academic_year_id?: number | string
    board_id?: number | string
    standard_id?: number | string
    division_id?: number | string
    status?: string
    search?: string
    page?: number
    limit?: number
  }) => apiClient.get<{ items: EnrollmentRecord[]; total: number; page: number; limit: number; pages: number }>('/enrollments/', { params }),
  getUnassigned: (params?: { academic_year_id?: number | string; search?: string }) =>
    apiClient.get<UnassignedStudent[]>('/enrollments/unassigned', { params }),
  create: (data: {
    student_id: number | string
    standard_id: number | string
    academic_year_id?: number | string
    division_id?: number | string
    roll_number?: string
    remarks?: string
  }) => apiClient.post<{ id: number; message: string }>('/enrollments/', data),
  transfer: (data: {
    enrollment_id: number | string
    new_division_id: number | string
    transfer_reason?: string
    new_roll_number?: string
  }) => apiClient.post<{ message: string; old_enrollment_id: number; new_enrollment_id: number }>('/enrollments/transfer', data),
  update: (id: number | string, data: { roll_number?: string; division_id?: number; status?: string; remarks?: string }) =>
    apiClient.put<{ message: string; id: number }>(`/enrollments/${id}`, data),
  delete: (id: number | string) =>
    apiClient.delete<{ message: string; id: number }>(`/enrollments/${id}`),
}

// ─── Academic Reports ─────────────────────────────────────────────────────────

export const academicReportsApi = {
  getBatchCapacity: (params?: { board_id?: number | string; standard_id?: number | string }) =>
    apiClient.get<BatchCapacityReportRow[]>('/reports/academic/batch-capacity', { params }),
  getDistribution: () =>
    apiClient.get<AcademicDistributionReportRow[]>('/reports/academic/distribution'),
  getFacultyLoad: () =>
    apiClient.get<FacultyLoadReportRow[]>('/reports/academic/faculty-load'),
  exportReport: (report_type: 'batch-capacity' | 'distribution' | 'faculty-load', params?: { board_id?: number | string; standard_id?: number | string }) =>
    apiClient.get('/reports/academic/export', {
      params: { report_type, ...params },
      responseType: 'blob',
    }),
}

// ─── Divisions ────────────────────────────────────────────────────────────────

export const divisionsApi = {
  list: (params?: { standard_id?: number | string; board_id?: number | string; status?: string; search?: string } | number | string, board_id?: number | string) => {
    const queryParams = typeof params === 'object' && params !== null
      ? params
      : { standard_id: params, board_id }
    return apiClient.get<Division[]>('/divisions/', { params: queryParams })
  },
  get: (id: number | string) => apiClient.get<Division>(`/divisions/${id}`),
  create: (data: { standard_id: number | string; board_id?: number | string; name: string; code?: string; capacity?: number; room_number?: string; schedule_timing?: string; status?: string; class_teacher_id?: number }) =>
    apiClient.post<Division>('/divisions/', data),
  update: (id: number | string, data: Partial<Division>) =>
    apiClient.put<Division>(`/divisions/${id}`, data),
  archive: (id: number | string) =>
    apiClient.put<{ id: number; status: string; message: string }>(`/divisions/${id}/archive`),
  getRoster: (id: number | string, params?: { status?: string; include_inactive?: boolean }) =>
    apiClient.get<BatchRosterResponse>(`/divisions/${id}/roster`, { params }),
  checkConflict: (data: { room_number?: string; teacher_id?: number; day_of_week?: string; start_time: string; end_time: string; exclude_division_id?: number }) =>
    apiClient.post<{ has_conflict: boolean; conflict_type?: string; details?: string }>('/divisions/check-conflict', data),
}

// ─── Students ─────────────────────────────────────────────────────────────────

export const studentsApi = {
  list: (params?: {
    institution_id?: number | string
    standard_id?: number | string
    division_id?: number | string
    academic_year_id?: number | string
    status?: string
    include_inactive?: boolean
    search?: string
    page?: number
    page_size?: number
  }) => apiClient.get<PaginatedResponse<Student>>('/students/', { params }),
  get: (id: number | string) => apiClient.get<Student>(`/students/${id}`),
  create: (data: Record<string, unknown>) => apiClient.post<Student>('/students/', data),
  update: (id: number | string, data: Record<string, unknown>) =>
    apiClient.put(`/students/${id}`, data),
  updateFullProfile: (id: number | string, data: Record<string, unknown>) =>
    apiClient.put(`/students/${id}/profile`, data),
  enroll: (
    id: number | string,
    data: {
      academic_year_id: number | string
      standard_id: number | string
      division_id?: number | string
      roll_number?: string
      enrollment_date: string
    }
  ) => apiClient.post(`/students/${id}/enroll`, data),
  exit: (id: number | string, data: StudentExitPayload) =>
    apiClient.post(`/students/${id}/exit`, data),
  reactivate: (id: number | string, data: StudentReactivatePayload) =>
    apiClient.post(`/students/${id}/reactivate`, data),
  lifecycleHistory: (id: number | string) =>
    apiClient.get<StudentLifecycleHistoryResponse>(`/students/${id}/lifecycle-history`),
  getProfile: (id: number | string) =>
    apiClient.get<StudentAdminProfile>(`/students/${id}/profile`),
  downloadStatementPdf: (id: number | string) =>
    apiClient.get<Blob>(`/students/${id}/statement-pdf`, { responseType: 'blob' }),
  addDocument: (
    id: number | string,
    data: { title: string; document_type: string; file_url: string; status?: string }
  ) => apiClient.post<StudentDocumentItem>(`/students/${id}/documents`, data),
  deleteDocument: (studentId: number | string, docId: number | string) =>
    apiClient.delete(`/students/${studentId}/documents/${docId}`),
  getIdCard: (studentId: number | string) =>
    apiClient.get<StudentIdCardData>(`/students/${studentId}/id-card`),
  getBatchIdCards: (params?: { standard_id?: number | string; division_id?: number | string }) =>
    apiClient.get<{ count: number; cards: StudentIdCardData[] }>('/students/batch/id-cards', { params }),
}

// ─── Fee Categories ───────────────────────────────────────────────────────────

export const feeCategoriesApi = {
  list: (institution_id?: number | string) =>
    apiClient.get<FeeCategory[]>('/fees/categories', { params: { institution_id } }),
  create: (data: { institution_id?: number | string; name: string; fee_type?: string; description?: string }) =>
    apiClient.post<FeeCategory>('/fees/categories', data),
}

// ─── Fee Structures ───────────────────────────────────────────────────────────

export const feeStructuresApi = {
  list: (params?: { academic_year_id?: number | string; standard_id?: number | string; institution_id?: number | string }) =>
    apiClient.get<FeeStructure[]>('/fees/structures', { params }),
  create: (data: Record<string, unknown>) => apiClient.post<FeeStructure>('/fees/structures', data),
  update: (id: number | string, data: Record<string, unknown>) => apiClient.put<FeeStructure>(`/fees/structures/${id}`, data),
}

// ─── Discounts ────────────────────────────────────────────────────────────────

export const discountsApi = {
  list: (institution_id?: number | string) =>
    apiClient.get('/fees/discounts', { params: { institution_id } }),
  create: (data: Record<string, unknown>) => apiClient.post('/fees/discounts', data),
}

// ─── Fee Assignments ──────────────────────────────────────────────────────────

export const feeAssignmentsApi = {
  list: (params?: { student_id?: number | string; academic_year_id?: number | string }) =>
    apiClient.get<FeeAssignment[]>('/fees/assignments', { params }),
  create: (data: Record<string, unknown>) => apiClient.post('/fees/assignments', data),
}

// ─── Invoices ─────────────────────────────────────────────────────────────────

export const invoicesApi = {
  list: (params?: { student_id?: number | string; academic_year_id?: number | string; status?: string }) =>
    apiClient.get<FeeInvoice[]>('/fees/invoices', { params }),
  get: (id: number | string) => apiClient.get<FeeInvoice>(`/fees/invoices/${id}`),
  create: (data: FeeInvoiceCreatePayload) => apiClient.post<FeeInvoice>('/fees/invoices', data),
}

// ─── Installments ─────────────────────────────────────────────────────────────

export const installmentsApi = {
  list: (params?: { invoice_id?: number | string; student_id?: number | string; status?: string }) =>
    apiClient.get<FeeInstallment[]>('/fees/installments', { params }),
}

// ─── Fees Unified ─────────────────────────────────────────────────────────────

export const feesApi = {
  getOverview: (params?: {
    academic_year_id?: number | string
    institution_id?: number | string
    board_id?: number | string
    standard_id?: number | string
    division_id?: number | string
  }) => apiClient.get<FeeOverviewData>('/fees/overview', { params }),

  getRegister: (params?: {
    academic_year_id?: number | string
    board_id?: number | string
    standard_id?: number | string
    division_id?: number | string
    status?: string
    student_status?: string
    search?: string
  }) => apiClient.get<FeeRegisterEntry[]>('/fees/register', { params }),

  getBatchMonthlyMatrix: (params?: {
    academic_year_id?: number | string
    division_id?: number | string
    standard_id?: number | string
    board_id?: number | string
  }) => apiClient.get<BatchMonthlyMatrixResponse>('/fees/batch-monthly-matrix', { params }),

  getMonthCollectionMatrix: (params?: {
    academic_year_id?: number | string
    month_key?: string
    division_id?: number | string
    standard_id?: number | string
    board_id?: number | string
  }) => apiClient.get<MonthCollectionMatrixResponse>('/fees/month-collection-matrix', { params }),

  getDimensionAnalytics: (params?: {
    academic_year_id?: number | string
    board_id?: number | string
    standard_id?: number | string
    division_id?: number | string
  }) => apiClient.get<FeeDimensionAnalyticsResponse>('/fees/dimension-analytics', { params }),

  getStudentMonthlyPivot: (params?: {
    academic_year_id?: number | string
    board_id?: string
    standard_id?: string
    division_id?: string
    payment_status?: string
    student_status?: string
    payment_method?: string
    search?: string
    start_date?: string
    end_date?: string
  }) => apiClient.get<StudentMonthlyPivotResponse>('/fees/student-monthly-pivot', { params }),

  saveStudentCollectionRemark: (data: {
    student_id: number
    invoice_id?: number
    academic_year_id?: number
    remark: string
    priority?: string
    follow_up_status?: string
    follow_up_date?: string
  }) => apiClient.post<{
    status: string
    message: string
    student_id: number
    priority: string
    follow_up_status: string
    remark: string
  }>('/fees/student-collection-remark', data),

  getFormerStudentsRecovery: (params?: {
    academic_year_id?: number | string
    board_id?: number | string
    standard_id?: number | string
    min_outstanding?: number
    search?: string
  }) => apiClient.get<FormerStudentRecoveryResponse>('/fees/former-students-recovery', { params }),

  getStudentFeeDetails: (studentId: number | string) =>
    apiClient.get(`/fees/students/${studentId}/fee-details`),

  adjustStudentFees: (
    studentId: number | string,
    data: {
      custom_amount?: number
      concession_amount?: number
      fee_structure_id?: number
      remarks?: string
      reason: string
    }
  ) => apiClient.post(`/fees/students/${studentId}/adjust-fees`, data),

  deleteInvoice: (invoiceId: number | string) =>
    apiClient.delete<{ success: boolean; message: string; invoice_id: number }>(`/fees/invoices/${invoiceId}`),

  cancelInvoice: (invoiceId: number | string, reason: string) =>
    apiClient.post<{ success: boolean; message: string; invoice_id: number; status: string }>(`/fees/invoices/${invoiceId}/cancel`, { reason }),
}

// ─── Fee Concessions & Scholarships ──────────────────────────────────────────

export interface ConcessionType {
  id: number
  institution_id: number
  code: string
  name: string
  category: string
  benefit_type?: string
  description?: string
  funding_source: string
  calculation_type: 'percentage' | 'fixed_amount' | 'full_waiver'
  default_value: number
  max_discount_amount?: number
  is_stackable: boolean
  requires_documents: boolean
  eligibility_rules?: string
  is_active: boolean
  applications_count?: number
  created_at?: string
}

export interface ConcessionTypePayload {
  code: string
  name: string
  category: string
  benefit_type?: string
  description?: string
  funding_source?: string
  calculation_type?: 'percentage' | 'fixed_amount' | 'full_waiver'
  default_value?: number
  max_discount_amount?: number | null
  is_stackable?: boolean
  requires_documents?: boolean
  eligibility_rules?: string
  is_active?: boolean
}

export interface ConcessionApplication {
  id: number
  application_number: string
  student_id: number
  student_name: string
  admission_number: string
  standard?: string
  concession_type_id: number
  concession_name: string
  category: string
  benefit_type?: string
  waiver_scope?: string | null
  fee_category_id?: number | null
  requested_amount: number
  requested_percentage?: number
  approved_amount: number
  applied_amount: number
  reversed_amount?: number
  funding_source: string
  sponsor_name?: string
  sponsor_sanctioned_amount?: number
  sponsor_received_amount: number
  sponsor_settlement_status?: string
  status: 'draft' | 'submitted' | 'under_verification' | 'pending_approval' | 'approved' | 'partially_applied' | 'applied' | 'rejected' | 'withdrawn' | 'cancelled' | 'expired' | 'reversed'
  applicant_type: string
  invoice_id?: number
  invoice_number?: string
  valid_until?: string | null
  approval_remarks?: string
  rejection_reason?: string
  withdrawal_reason?: string
  cancellation_reason?: string | null
  supporting_document_url?: string
  created_at?: string
  approved_at?: string
}

export interface ConcessionAnalytics {
  academic_year_id: number
  academic_year_name?: string
  total_applications?: number
  total_concessions_awarded: number
  total_concessions_applied: number
  total_requested_amount?: number
  pending_applications_count?: number
  approved_applications_count?: number
  rejected_applications_count?: number
  total_beneficiary_students?: number
  external_sponsors?: {
    total_sanctioned: number
    total_received: number
    pending_receivable: number
  }
  governance?: import('../types').FinancialGovernanceSummary
  by_category?: Record<string, { count: number; awarded: number }>
  by_status?: Record<string, number>
}

export interface ConcessionEligibilityResult {
  eligible: boolean
  student_id: number
  concession_type_id: number
  concession_name: string
  category: string
  summary: string
  criteria: Array<{
    name: string
    required: string
    observed: string
    passed: boolean
  }>
}

export const concessionsApi = {
  getTypes: (params?: { category?: string; is_active?: boolean }) =>
    apiClient.get<ConcessionType[]>('/fees/concessions/types', { params }),

  createType: (data: ConcessionTypePayload) =>
    apiClient.post<{ message: string; id: number; code: string }>('/fees/concessions/types', data),

  updateType: (id: number, data: Partial<ConcessionTypePayload>) =>
    apiClient.put<{ message: string; id: number }>(`/fees/concessions/types/${id}`, data),

  toggleTypeStatus: (id: number) =>
    apiClient.patch<{ message: string; id: number; is_active: boolean }>(`/fees/concessions/types/${id}/toggle-status`),

  deleteType: (id: number) =>
    apiClient.delete<{ message: string }>(`/fees/concessions/types/${id}`),

  getApplications: (params?: {
    student_id?: number
    status?: string
    concession_type_id?: number
    academic_year_id?: number
    funding_source?: string
    benefit_type?: string
    standard_id?: number
    division_id?: number
    search?: string
    limit?: number
    offset?: number
  }) => apiClient.get<ConcessionApplication[]>('/fees/concessions/applications', { params }),

  getApplicationDetail: (id: number) =>
    apiClient.get<ConcessionApplication & { eligibility_evaluation?: ConcessionEligibilityResult; allocations?: any[] }>(`/fees/concessions/applications/${id}`),

  createApplication: (data: {
    student_id: number
    concession_type_id: number
    academic_year_id?: number
    fee_category_id?: number
    requested_amount?: number
    requested_percentage?: number
    applicant_type?: string
    sponsor_name?: string
    sponsor_reference?: string
    sponsor_sanctioned_amount?: number
    supporting_document_url?: string
    valid_until?: string
    idempotency_key?: string
    remarks?: string
  }) => apiClient.post<{ message: string; id: number; application_number: string; status: string; benefit_type?: string }>('/fees/concessions/applications', data),

  createBulkApplications: (data: {
    student_ids: number[]
    concession_type_id: number
    academic_year_id?: number
    fee_category_id?: number
    requested_amount?: number
    requested_percentage?: number
    applicant_type?: string
    sponsor_name?: string
    sponsor_reference?: string
    valid_until?: string
    remarks?: string
    auto_approve?: boolean
    auto_apply?: boolean
  }) => apiClient.post<{
    message: string
    successful_count: number
    failed_count: number
    applications: Array<{ student_id: number; application_id: number; application_number: string; amount: number; status: string }>
    errors: Array<{ student_id: number; error: string }>
  }>('/fees/concessions/applications/bulk', data),

  evaluateEligibility: (studentId: number, typeId: number, academicYearId?: number) =>
    apiClient.get<ConcessionEligibilityResult>(`/fees/concessions/evaluate/${studentId}/${typeId}`, {
      params: academicYearId ? { academic_year_id: academicYearId } : undefined,
    }),

  verifyApplication: (id: number, data: { notes: string; supporting_document_url?: string }) =>
    apiClient.post<{ message: string; status: string }>(`/fees/concessions/applications/${id}/verify`, data),

  approveApplication: (id: number, data: { approved_amount?: number; remarks?: string; auto_apply?: boolean }) =>
    apiClient.post<{ message: string; status: string; approved_amount: number; applied_amount: number }>(`/fees/concessions/applications/${id}/approve`, data),

  rejectApplication: (id: number, data: { rejection_reason: string }) =>
    apiClient.post<{ message: string; status: string }>(`/fees/concessions/applications/${id}/reject`, data),

  applyApplication: (id: number, data?: { allocation_amount?: number; invoice_item_id?: number }) =>
    apiClient.post<{ message: string; allocation_id: number; transaction_ref?: string; allocated_amount: number; credit_adjustment_amount: number }>(`/fees/concessions/applications/${id}/apply`, data),

  withdrawApplication: (id: number, data: { withdrawal_reason: string }) =>
    apiClient.post<{ message: string; status: string; reversed_amount?: number }>(`/fees/concessions/applications/${id}/withdraw`, data),

  reverseApplication: (id: number, data: { reversal_reason: string }) =>
    apiClient.post<{ message: string; status: string; reversed_amount: number }>(`/fees/concessions/applications/${id}/reverse`, data),

  cancelApplication: (id: number, data: { cancellation_reason: string }) =>
    apiClient.post<{ message: string; status: string; reversed_amount: number }>(`/fees/concessions/applications/${id}/cancel`, data),

  expireStaleApplications: (institutionId?: number) =>
    apiClient.post<{ message: string; expired_count: number }>('/fees/concessions/expire-stale', null, {
      params: institutionId ? { institution_id: institutionId } : undefined,
    }),

  recordSponsorSettlement: (id: number, data: {
    amount: number
    received_date?: string
    payment_method?: string
    reference_number?: string
    remarks?: string
  }) => apiClient.post<{ message: string; id: number; settlement_ref: string; amount: number; received_date: string; status: string }>(
    `/fees/concessions/applications/${id}/sponsor-settlement`,
    data
  ),

  getAnalytics: (academicYearId?: number) =>
    apiClient.get<ConcessionAnalytics>('/fees/concessions/analytics', {
      params: academicYearId ? { academic_year_id: academicYearId } : undefined,
    }),

  getGovernanceSummary: (params?: {
    academic_year_id?: number | string
    standard_id?: number | string
    division_id?: number | string
    student_id?: number | string
    start_date?: string
    end_date?: string
    funding_source?: string
    benefit_type?: string
    status?: string
    search?: string
    include_breakdowns?: boolean
  }) => apiClient.get<import('../types').FinancialGovernanceSummary>('/fees/concessions/governance-summary', { params }),

  getReconciliation: (params?: {
    academic_year_id?: number | string
    standard_id?: number | string
    division_id?: number | string
  }) => apiClient.get<import('../types').ReconciliationAuditResponse>('/fees/concessions/reconciliation', { params }),

  traceTransaction: (entityType: 'application' | 'allocation' | 'invoice' | 'student', entityId: number) =>
    apiClient.get<import('../types').TransactionTraceResponse>(`/fees/concessions/trace/${entityType}/${entityId}`),
}

// ─── Payments ─────────────────────────────────────────────────────────────────

export const paymentsApi = {
  list: (params?: {
    student_id?: number | string
    academic_year_id?: number | string
    board_id?: number | string
    standard_id?: number | string
    division_id?: number | string
    status?: string
    search?: string
  }) => apiClient.get<PaymentTransactionItem[]>('/payments/', { params }),
  get: (id: number | string) => apiClient.get<Payment>(`/payments/${id}`),
  create: (data: {
    student_id: number | string
    academic_year_id: number | string
    amount: number
    payment_date: string
    payment_method: string
    transaction_reference?: string
    bank_name?: string
    cheque_number?: string
    cheque_date?: string
    notes?: string
    action?: 'draft' | 'submit' | 'post'
    idempotency_key?: string
    allocations: { invoice_id: number | string; installment_id?: number | string; amount: number }[]
  }) =>
    apiClient.post<{
      payment_id: number
      receipt_number?: string
      amount: number
      payment_method?: string
      payment_date?: string
      status: string
      requires_approval?: boolean
      message: string
    }>('/payments/', data),
  update: (id: number | string, data: {
    amount?: number
    payment_date?: string
    payment_method?: string
    transaction_reference?: string
    bank_name?: string
    cheque_number?: string
    cheque_date?: string
    notes?: string
    edit_reason: string
    allocations?: { invoice_id: number | string; installment_id?: number | string; amount: number }[]
  }) => apiClient.put<{ message: string; payment_id: number; status: string; receipt_number?: string; is_superseded?: boolean }>(`/payments/${id}`, data),
  submit: (id: number | string) =>
    apiClient.post<{ message: string; status: string; payment_id: number }>(`/payments/${id}/submit`),
  approve: (id: number | string, data?: { remarks?: string }) =>
    apiClient.post<{ message: string; status: string; payment_id: number }>(`/payments/${id}/approve`, data || {}),
  deleteDraft: (id: number | string) =>
    apiClient.delete<{ success: boolean; message: string; payment_id: number }>(`/payments/${id}`),
  cancelPayment: (id: number | string, reason: string) =>
    apiClient.post<{ success: boolean; message: string; payment_id: number; status: string }>(`/payments/${id}/cancel`, { reason }),
  postPayment: (id: number | string) =>
    apiClient.post<{ message: string; status: string; receipt_number: string; payment_id: number }>(`/payments/${id}/post`),
  reverse: (id: number | string, reason: string) =>
    apiClient.post(`/payments/${id}/reverse`, { reason }),
  getReceipt: (receiptNumber: string) =>
    apiClient.get<Receipt>(`/payments/receipts/${receiptNumber}`),
  listReceipts: (params?: {
    academic_year_id?: number | string
    board_id?: number | string
    standard_id?: number | string
    division_id?: number | string
    search?: string
  }) => apiClient.get<PaymentReceiptListItem[]>('/payments/receipts-list', { params }),
  reprintReceipt: (receiptNumber: string, reason?: string) =>
    apiClient.post<{ receipt_number: string; reprint_count: number; message: string; is_duplicate: boolean }>(`/payments/receipts/${receiptNumber}/reprint`, { reason }),
  downloadReceiptPdf: (
    receiptNumber: string,
    params?: {
      print_logo?: boolean
      print_tagline?: boolean
      print_software_branding?: boolean
      print_sovereign_trim?: boolean
      print_verification_seal?: boolean
      paper_size?: 'A5' | 'A4'
    }
  ) =>
    apiClient.get(`/payments/receipts/${receiptNumber}/pdf`, { params, responseType: 'blob' }),
  exportBulkReceiptsZip: (
    receiptNumbers: string[],
    options?: {
      print_logo?: boolean
      print_tagline?: boolean
      print_software_branding?: boolean
      print_sovereign_trim?: boolean
      print_verification_seal?: boolean
    }
  ) =>
    apiClient.post('/payments/receipts/bulk-pdf-zip', { receipt_numbers: receiptNumbers, ...options }, { responseType: 'blob' }),
  requestRefund: (paymentId: number | string, data: {
    amount: number
    invoice_id?: number
    reason: string
    refund_method?: string
    reference_number?: string
    reference_note?: string
    notes?: string
    process_now?: boolean
    requires_approval?: boolean
    idempotency_key?: string
  }) => apiClient.post<{ message: string; refund_id: number; reference_number?: string; amount?: number; status: string }>(`/payments/${paymentId}/refunds`, data),
  listRefunds: (params?: { student_id?: number | string; status?: string; limit?: number }) =>
    apiClient.get<RefundRecord[]>('/payments/refunds/', { params }),
  approveRefund: (refundId: number | string, data?: { notes?: string }) =>
    apiClient.post<{ message: string; refund_id: number; status: string }>(`/payments/refunds/${refundId}/approve`, data || {}),
  rejectRefund: (refundId: number | string, data: { reason: string }) =>
    apiClient.post<{ message: string; refund_id: number; status: string }>(`/payments/refunds/${refundId}/reject`, data),
  processRefund: (refundId: number | string, data?: { notes?: string }) =>
    apiClient.post<{ message: string; refund_id: number; status: string }>(`/payments/refunds/${refundId}/process`, data || {}),
  getAuditTrail: (paymentId: number | string) =>
    apiClient.get<PaymentAuditLog[]>(`/payments/${paymentId}/audit-trail`),
  getWorkflowConfig: () =>
    apiClient.get<PaymentWorkflowConfig>('/payments/workflow/config'),
  updateWorkflowConfig: (data: Partial<PaymentWorkflowConfig>) =>
    apiClient.put<{ message: string; config: PaymentWorkflowConfig }>('/payments/workflow/config', data),
  getMyPermissions: () =>
    apiClient.get<PaymentPermissions>('/payments/my-permissions'),
  getEditPostedStatus: (role_name?: string) =>
    apiClient.get<{ role_name: string; role_id: number; has_edit_posted_permission: boolean; permission_id?: number }>('/sysadmin/permissions/edit-posted-status', { params: { role_name } }),
  toggleEditPosted: (data: { role_name?: string; granted: boolean; reason: string }) =>
    apiClient.post<{ success: boolean; role_name: string; edit_posted_granted: boolean; action: string; message: string }>('/sysadmin/permissions/toggle-edit-posted', data),
  getOnlineConfig: () =>
    apiClient.get<PaymentGatewayConfig>('/payments/online/config'),
  updateOnlineConfig: (data: Partial<PaymentGatewayConfig>) =>
    apiClient.put<{ status: string; message: string; config: PaymentGatewayConfig }>('/payments/online/config', data),
  createOnlineOrder: (data: { invoice_id: number | string; amount: number; installment_id?: number }) =>
    apiClient.post<OnlineOrderResponse>('/payments/online/create-order', data),
  verifyOnlinePayment: (data: OnlinePaymentVerifyPayload) =>
    apiClient.post<OnlinePaymentVerifyResult>('/payments/online/verify', data),
}

// ─── Reports ──────────────────────────────────────────────────────────────────

export const reportsApi = {
  feeCollection: (params?: {
    academic_year_id?: number | string
    institution_id?: number | string
    status?: string
    include_inactive?: boolean
  }) => apiClient.get<FeeCollectionRow[]>('/reports/fee-collection', { params }),
  outstanding: (params?: {
    academic_year_id?: number | string
    institution_id?: number | string
    status?: string
    include_inactive?: boolean
  }) => apiClient.get<OutstandingRow[]>('/reports/outstanding', { params }),
  exportFeeCollection: (params?: {
    format?: string
    academic_year_id?: number | string
    institution_id?: number | string
    status?: string
    include_inactive?: boolean
  }) =>
    apiClient.get('/reports/fee-collection/export', {
      params,
      responseType: 'blob',
    }),
  paymentsSummary: (params?: { academic_year_id?: number | string }) =>
    apiClient.get('/reports/payments-summary', { params }),
  withdrawals: (params?: {
    academic_year_id?: number | string
    standard_id?: number | string
    division_id?: number | string
    paid_status?: string
    reason?: string
  }) =>
    apiClient.get<WithdrawalReportItem[]>('/reports/withdrawals', { params }),
  withdrawalAnalytics: (params?: {
    academic_year_id?: number | string
  }) =>
    apiClient.get<WithdrawalAnalyticsResponse>('/reports/withdrawal-analytics', { params }),
  exportWithdrawals: (params?: {
    academic_year_id?: number | string
    standard_id?: number | string
    division_id?: number | string
    paid_status?: string
    reason?: string
  }) =>
    apiClient.get('/reports/withdrawals/export', {
      params,
      responseType: 'blob',
    }),
  studentMasterDirectory: (params?: {
    academic_year_id?: number | string
    board_id?: number | string
    standard_id?: number | string
    division_id?: number | string
    status?: string
    search?: string
  }) => apiClient.get<any[]>('/reports/students/master-directory', { params }),
  flexibleStudentMatrix: (params?: {
    academic_year_id?: number | string
    board_id?: number | string
    standard_id?: number | string
    division_id?: number | string
    status?: string
    search?: string
  }) => apiClient.get<any[]>('/reports/students/flexible-matrix', { params }),
  attendanceSummary: (params?: {
    academic_year_id?: number | string
    standard_id?: number | string
    division_id?: number | string
    start_date?: string
    end_date?: string
    defaulters_only?: boolean
  }) => apiClient.get<any[]>('/reports/attendance/summary', { params }),
  curriculumMatrix: (params?: {
    board_id?: number | string
    standard_id?: number | string
  }) => apiClient.get<any[]>('/reports/academic/curriculum-matrix', { params }),
  timetableUtilization: (params?: {
    division_id?: number | string
    day_of_week?: string
  }) => apiClient.get<any[]>('/reports/academic/timetable-utilization', { params }),
  timetableExecutionAudit: (params?: {
    division_id?: number | string
    teacher_id?: number | string
    status?: string
    date_from?: string
    date_to?: string
    academic_year_id?: number | string
  }) => apiClient.get<{ summary: any; records: any[] }>('/reports/academic/timetable-execution-audit', { params }),
  examMeritRegister: (params?: {
    exam_id?: number | string
    academic_year_id?: number | string
    standard_id?: number | string
  }) => apiClient.get<any[]>('/reports/examinations/consolidated-merit', { params }),
  feeDefaulters: (params?: {
    academic_year_id?: number | string
    standard_id?: number | string
    division_id?: number | string
    min_days_overdue?: number
  }) => apiClient.get<any[]>('/reports/fees/defaulters', { params }),
  dailyCollection: (params?: {
    date?: string
    start_date?: string
    end_date?: string
    payment_mode?: string
  }) => apiClient.get<any[]>('/reports/fees/daily-collection', { params }),
  systemAuditSummary: (params?: {
    severity?: string
    resource_type?: string
    start_date?: string
    end_date?: string
    limit?: number
  }) => apiClient.get<any[]>('/reports/system/audit-summary', { params }),
  concessionCatalog: () =>
    apiClient.get<import('../types').ConcessionReportItemMeta[]>('/reports/concessions/catalog'),
  concessionReport: (
    reportId: string,
    params?: {
      academic_year_id?: number | string
      institution_id?: number | string
      standard_id?: number | string
      division_id?: number | string
      student_id?: number | string
      start_date?: string
      end_date?: string
      status?: string
      funding_source?: string
      benefit_type?: string
      search?: string
    }
  ) => apiClient.get<import('../types').ConcessionReportResponse>(`/reports/concessions/${reportId}`, { params }),
  exportConcessionReport: (
    reportId: string,
    params?: {
      format?: 'csv' | 'xlsx'
      academic_year_id?: number | string
      institution_id?: number | string
      standard_id?: number | string
      division_id?: number | string
      student_id?: number | string
      start_date?: string
      end_date?: string
      status?: string
      funding_source?: string
      benefit_type?: string
      search?: string
    }
  ) => apiClient.get(`/reports/concessions/${reportId}/export`, { params, responseType: 'blob' }),
  listBookTemplates: (institutionId?: number | string) =>
    apiClient.get<ReportBookTemplateRecord[]>('/reports/books/templates', { params: { institution_id: institutionId } }),
  saveBookTemplate: (name: string, configuration: object, institutionId?: number | string) =>
    apiClient.put<ReportBookTemplateRecord>('/reports/books/templates', { name, configuration }, { params: { institution_id: institutionId } }),
  recordBookGeneration: (snapshot: ReportBookGenerationPayload, institutionId?: number | string) =>
    apiClient.post<{ document_id: string; generated_at: string }>('/reports/books/generations', snapshot, { params: { institution_id: institutionId } }),
  listBookGenerations: (institutionId?: number | string) =>
    apiClient.get<ReportBookGenerationRecord[]>('/reports/books/generations', { params: { institution_id: institutionId } }),
  recordBookEvent: (documentId: string, action: 'DOWNLOAD' | 'PRINT', institutionId?: number | string) =>
    apiClient.post<{ recorded: boolean }>('/reports/books/events', { document_id: documentId, action }, { params: { institution_id: institutionId } }),
}

export interface ReportBookTemplateRecord {
  id: number
  name: string
  configuration: Record<string, unknown>
  created_at: string
  updated_at: string
}

export interface ReportBookGenerationPayload {
  document_id: string
  title: string
  academic_year_id?: number
  academic_year_label?: string
  examination_id?: number
  examination_label?: string
  start_date?: string
  end_date?: string
  standard_id?: number
  standard_label?: string
  division_id?: number
  division_label?: string
  filter_scope?: string
  report_ids: string[]
  report_row_counts: Record<string, number>
  page_size: 'A4' | 'A5' | 'Letter' | 'Custom'
  book_configuration: object
}

export interface ReportBookGenerationRecord {
  document_id: string
  title: string
  snapshot: Omit<ReportBookGenerationPayload, 'document_id' | 'title'>
  generated_at: string
}

// ─── Users ────────────────────────────────────────────────────────────────────

export const usersApi = {
  me: () => apiClient.get<User>('/users/me'),
  getStats: () => apiClient.get<UserManagementStats>('/users/stats'),
  list: (params?: {
    search?: string
    role?: string
    status?: string
    academic_year_id?: number
    standard_id?: number
    division_id?: number
    sort_by?: string
    sort_dir?: 'asc' | 'desc'
    page?: number
    limit?: number
  }) => apiClient.get<UserListResponse>('/users/', { params }),
  getProfile: (id: number | string) =>
    apiClient.get<UserProfileWorkspaceData>(`/users/${id}`),
  create: (data: UserCreatePayload) =>
    apiClient.post<{ id: number; username: string; role: string; message: string }>('/users/', data),
  update: (id: number | string, data: UserUpdatePayload) =>
    apiClient.put<{ message: string; id: number }>(`/users/${id}`, data),
  resetPassword: (id: number | string, data?: { new_password?: string }) =>
    apiClient.post<{ success: boolean; message: string; temporary_password?: string }>(
      `/users/${id}/reset-password`,
      data || {}
    ),
  toggleStatus: (id: number | string) =>
    apiClient.post<{ id: number; is_active: boolean; message: string }>(`/users/${id}/toggle-status`),
  resendInvitation: (id: number | string) =>
    apiClient.post<{ success: boolean; message: string; invitation_sent_at: string }>(`/users/${id}/resend-invitation`),
  delete: (id: number | string, permanent = false) =>
    apiClient.delete<{ message: string }>(`/users/${id}`, { params: { permanent } }),
}

// ─── Attendance ───────────────────────────────────────────────────────────────

export const attendanceApi = {
  get: (params?: { student_id?: number | string; division_id?: number | string; date_from?: string; date_to?: string }) =>
    apiClient.get('/attendance/', { params }),
  markBulk: (data: {
    date: string
    entries: { student_id: number | string; enrollment_id?: number | string; status: string; remarks?: string }[]
  }) => apiClient.post('/attendance/bulk', data),
  scanCheckin: (data: { identifier: string; date?: string; status?: string; remarks?: string }) =>
    apiClient.post<ScanCheckinResult>('/attendance/scan-checkin', data),
}

// ─── Named Function Aliases for Page Compatibility ───────────────────────────

export const getStudent = (id: number | string) => studentsApi.get(id).then(r => r.data)
export const createStudent = (data: Record<string, unknown>) => studentsApi.create(data).then(r => r.data)
export const updateStudent = (id: number | string, data: Record<string, unknown>) => studentsApi.update(id, data).then(r => r.data)

export const getStandards = (institution_id?: number | string, board_id?: number | string) =>
  standardsApi.list({ institution_id, board_id }).then(r => r.data)
export const createStandard = (data: any) => standardsApi.create(data).then(r => r.data)

export const getDivisions = (standard_id?: number | string, board_id?: number | string) =>
  divisionsApi.list({ standard_id, board_id }).then(r => r.data)
export const createDivision = (data: any) => divisionsApi.create(data).then(r => r.data)

export const getFeeCategories = (institution_id?: number | string) => feeCategoriesApi.list(institution_id).then(r => r.data)
export const createFeeCategory = (data: any) => feeCategoriesApi.create(data).then(r => r.data)

export const getFeeStructures = (params?: any) => feeStructuresApi.list(params).then(r => r.data)
export const createFeeStructure = (data: any) => feeStructuresApi.create(data).then(r => r.data)

export const getStudentInvoices = (studentId: number | string) => invoicesApi.list({ student_id: studentId }).then(r => r.data)

export const createPayment = async (data: any) => {
  const payload = {
    student_id: Number(data.student_id),
    academic_year_id: Number(data.academic_year_id || 1),
    amount: Number(data.amount),
    payment_date: data.payment_date || new Date().toISOString().split('T')[0],
    payment_method: data.payment_method || 'cash',
    transaction_reference: data.transaction_reference,
    notes: data.notes,
    allocations: (data.allocations || []).map((a: any) => ({
      invoice_id: Number(a.invoice_id || data.invoice_id),
      installment_id: a.installment_id ? Number(a.installment_id) : undefined,
      amount: Number(a.amount),
    })),
  }
  const res = await paymentsApi.create(payload)
  return res.data
}

export const getPaymentReceipt = async (receiptNumberOrPaymentId: string | number) => {
  if (typeof receiptNumberOrPaymentId === 'string' && receiptNumberOrPaymentId.startsWith('RCP-')) {
    const res = await paymentsApi.getReceipt(receiptNumberOrPaymentId)
    return res.data
  }
  try {
    const payRes = await paymentsApi.get(receiptNumberOrPaymentId)
    if (payRes.data.receipt_number) {
      const recRes = await paymentsApi.getReceipt(payRes.data.receipt_number)
      return recRes.data
    }
    return payRes.data as any
  } catch {
    const res = await paymentsApi.getReceipt(String(receiptNumberOrPaymentId))
    return res.data
  }
}

// ─── Examinations ─────────────────────────────────────────────────────────────

export const examinationsApi = {
  list: (params?: { academic_year_id?: number | string; standard_id?: number | string }) =>
    apiClient.get<any[]>('/examinations/', { params }),
  create: (data: { academic_year_id: number | string; standard_id: number | string; name: string; exam_type?: string; max_marks?: number; passing_marks?: number }) =>
    apiClient.post('/examinations/', data),
  getMarks: (examId: number | string) =>
    apiClient.get<ExamMarksSheet>(`/examinations/${examId}/marks`),
  saveMarks: (examId: number | string, data: { entries: Array<{ student_id: number; subject_id: number; marks_obtained?: number | null; grade?: string | null; remarks?: string | null; is_absent?: boolean }> }) =>
    apiClient.post<{ status: string; saved_count: number }>(`/examinations/${examId}/marks`, data),
  getAnalytics: (examId: number | string) =>
    apiClient.get<ExamAnalyticsData>(`/examinations/${examId}/analytics`),
  getReportCard: (examId: number | string, studentId: number | string, scale?: string) =>
    apiClient.get<StudentReportCardData>(`/examinations/${examId}/report-card/${studentId}`, { params: scale ? { scale } : undefined }),
  downloadReportCardPdf: (examId: number | string, studentId: number | string, scale?: string) =>
    apiClient.get<Blob>(`/examinations/${examId}/report-card/${studentId}/pdf`, {
      params: scale ? { scale } : undefined,
      responseType: 'blob',
    }),
  getBatchReportCards: (examId: number | string, params?: { division_id?: number | string; scale?: string }) =>
    apiClient.get<any>(`/examinations/${examId}/report-cards-batch`, { params }),
  getCumulativeReport: (studentId: number | string, params?: { academic_year_id?: number | string; scale?: string }) =>
    apiClient.get<any>(`/examinations/cumulative/student/${studentId}`, { params }),
  getPolicies: () =>
    apiClient.get<{ active_policies: any; available_scales: any[] }>('/examinations/settings/policies'),
  savePolicies: (data: { default_grading_scale: string; default_passing_threshold: number; grace_marks_policy: string; rank_tie_breaker: string }) =>
    apiClient.post<{ status: string; message: string }>('/examinations/settings/policies', data),
}

// ─── Fee Register Import ──────────────────────────────────────────────────────

export const feeRegisterImportApi = {
  getPreview: (filePath?: string) =>
    apiClient.get<FeeRegisterPreviewResponse>('/import/fee-register/preview', {
      params: filePath ? { file_path: filePath } : undefined,
    }),
  previewUpload: (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    return apiClient.post<FeeRegisterPreviewResponse>('/import/fee-register/preview-upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  execute: (data: { replace_demo_data?: boolean; file_path?: string }) =>
    apiClient.post<FeeRegisterImportExecutionResponse>('/import/fee-register/execute', data),
  getStatus: () =>
    apiClient.get<{
      already_imported: boolean
      default_file_hash: string
      total_imports: number
      history: FeeRegisterImportLog[]
    }>('/import/fee-register/status'),
}

// ─── Student Portal ───────────────────────────────────────────────────────────

export const studentPortalApi = {
  getDashboard: (student_id?: number | string) =>
    apiClient.get<StudentPortalDashboard>('/student-portal/dashboard', {
      params: student_id ? { student_id } : undefined,
    }),
  getClasses: (student_id?: number | string) =>
    apiClient.get<{
      student_id: number
      enrollments: any[]
      subjects: any[]
    }>('/student-portal/classes', {
      params: student_id ? { student_id } : undefined,
    }),
  getTimetable: (student_id?: number | string) =>
    apiClient.get<{
      student_id: number
      division_id: number | null
      batch_name: string
      timetable: TimetableSlot[]
      grouped_by_day: Record<string, TimetableSlot[]>
    }>('/student-portal/timetable', {
      params: student_id ? { student_id } : undefined,
    }),
  getAttendance: (params?: { student_id?: number | string; month?: number; year?: number }) =>
    apiClient.get<{
      summary: {
        total_days: number
        present_days: number
        absent_days: number
        late_days: number
        excused_days?: number
        attendance_percentage: number
        monthly_present?: number
        monthly_absent?: number
        monthly_late?: number
        monthly_excused?: number
        monthly_working_days?: number
        monthly_percentage?: number
      }
      month?: number
      year?: number
      month_name?: string
      calendar_days?: Array<{
        day: number
        date: string
        day_name: string
        is_weekend: boolean
        status: string
        remarks: string
      }>
      absentee_log?: Array<{
        id: number
        date: string
        status: string
        remarks: string
        parent_acknowledged?: boolean
      }>
      records: { id: number; date: string; status: string; remarks: string }[]
    }>('/student-portal/attendance', { params }),
  getHomework: (params?: { student_id?: number | string; status?: string }) =>
    apiClient.get<{ student_id: number; total: number; items: StudentPortalHomeworkItem[] }>('/student-portal/homework', { params }),
  submitHomework: (
    recordId: number | string,
    data: { submission_text?: string; submission_file_url?: string; submission_files?: any[] },
    student_id?: number | string
  ) =>
    apiClient.post<{
      success: boolean
      message: string
      record_id: number
      submission_status: string
      submission_version: number
      submitted_at?: string
    }>(`/student-portal/homework/${recordId}/submit`, data, {
      params: student_id ? { student_id } : undefined,
    }),
  getReportCards: (student_id?: number | string, scale?: string) =>
    apiClient.get<{
      student_id: number
      total_report_cards: number
      report_cards: StudentReportCardData[]
    }>('/student-portal/report-cards', { params: { student_id, scale } }),
  getReportCard: (exam_id: number | string, student_id?: number | string, scale?: string) =>
    apiClient.get<StudentReportCardData>(`/student-portal/report-cards/${exam_id}`, {
      params: { student_id, scale },
    }),
  payFeesOnline: (
    payload: {
      invoice_id: number
      amount: number
      payment_method?: string
      transaction_reference?: string
      notes?: string
    },
    student_id?: number | string
  ) =>
    apiClient.post<{
      success: boolean
      message: string
      payment_id: number
      receipt_number: string
      amount: number
      payment_method: string
      transaction_reference: string
      payment_date: string
      invoice_id: number
      invoice_number: string
      invoice_status: string
      remaining_outstanding: number
    }>('/student-portal/fees/pay-online', payload, {
      params: student_id ? { student_id } : undefined,
    }),
  getReceiptVoucher: (receiptIdentifier: string | number, student_id?: number | string) =>
    apiClient.get<{ voucher: any }>(`/student-portal/fees/receipts/${receiptIdentifier}/voucher`, {
      params: student_id ? { student_id } : undefined,
    }),
  getTests: (student_id?: number | string) =>
    apiClient.get<{
      student_id: number
      upcoming_tests: UpcomingTestItem[]
      results: TestResultItem[]
    }>('/student-portal/tests', {
      params: student_id ? { student_id } : undefined,
    }),
  getFees: (student_id?: number | string) =>
    apiClient.get<{
      student_id: number
      summary: {
        total_fees: number
        paid_amount: number
        outstanding_balance: number
        status: string
        collection_percentage: number
      }
      invoices: any[]
      payments: any[]
    }>('/student-portal/fees', {
      params: student_id ? { student_id } : undefined,
    }),
  getStudyMaterials: (params?: { student_id?: number | string; subject_id?: number | string; resource_kind?: string; search?: string }) =>
    apiClient.get<{
      student_id: number
      materials: StudyMaterialItem[]
    }>('/student-portal/study-materials', { params }),
  getProfile: (student_id?: number | string) =>
    apiClient.get<{
      student: any
      guardians: any[]
      documents: StudentDocumentItem[]
      enrollments: any[]
    }>('/student-portal/profile', {
      params: student_id ? { student_id } : undefined,
    }),
  updateProfile: (data: Record<string, any>, student_id?: number | string) =>
    apiClient.put<{ message: string; student: any }>('/student-portal/profile', data, {
      params: student_id ? { student_id } : undefined,
    }),
}

// ─── Study Materials & Academic Syllabi ───────────────────────────────────────

export const studyMaterialsApi = {
  list: (params?: {
    standard_id?: number
    subject_id?: number
    division_id?: number
    file_type?: string
    search?: string
    skip?: number
    limit?: number
  }) =>
    apiClient.get<{
      items: StudyMaterialItem[]
      total: number
      skip: number
      limit: number
    }>('/study-materials', { params }),

  getStats: () => apiClient.get<StudyMaterialStats>('/study-materials/stats'),

  create: (data: {
    standard_id: number
    subject_id: number
    division_id?: number | null
    title: string
    description?: string
    file_type: string
    file_url: string
    file_size_bytes?: number
  }) => apiClient.post<{ success: boolean; message: string; id: number; title: string }>('/study-materials', data),

  update: (
    id: number,
    data: {
      standard_id?: number
      subject_id?: number
      division_id?: number | null
      title?: string
      description?: string
      file_type?: string
      file_url?: string
      file_size_bytes?: number
    }
  ) => apiClient.put<{ success: boolean; message: string; id: number; title: string }>(`/study-materials/${id}`, data),

  delete: (id: number) =>
    apiClient.delete<{ success: boolean; message: string; id: number }>(`/study-materials/${id}`),
}

// ─── Unified Digital Library API (/api/v1/library) ────────────────────────────

export const libraryApi = {
  listItems: (params?: {
    standard_id?: number
    subject_id?: number
    canonical_subject_id?: number
    division_id?: number
    resource_kind?: string
    exam_track?: string
    chapter_tag?: string
    status?: string
    search?: string
    skip?: number
    limit?: number
  }) =>
    apiClient.get<{
      items: StudyMaterialItem[]
      total: number
      skip: number
      limit: number
    }>('/library/items', { params }),

  getItemDetail: (id: number) =>
    apiClient.get<{
      item: StudyMaterialItem
      bookmarks: LibraryBookmark[]
      annotations: LibraryAnnotation[]
    }>(`/library/items/${id}`),

  uploadItem: (formData: FormData) =>
    apiClient.post<{ success: boolean; item: StudyMaterialItem }>('/library/items/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),

  createLinkItem: (data: {
    standard_id?: number | null
    subject_id?: number | null
    canonical_subject_id?: number | null
    division_id?: number | null
    title: string
    description?: string
    file_type?: string
    resource_kind?: string
    file_url: string
    chapter_tag?: string
    exam_track?: string
    allow_download?: boolean
    scopes?: LibraryScopeEntry[]
  }) => apiClient.post<{ success: boolean; item: StudyMaterialItem }>('/library/items', data),

  updateItem: (id: number, data: Record<string, any>) =>
    apiClient.put<{ success: boolean; item: StudyMaterialItem }>(`/library/items/${id}`, data),

  updateScopes: (id: number, scopes: LibraryScopeEntry[]) =>
    apiClient.put<{ success: boolean; material_id: number; scope_count: number }>(`/library/items/${id}/scopes`, scopes),

  deleteItem: (id: number) =>
    apiClient.delete<{ success: boolean; id: number; message: string }>(`/library/items/${id}`),

  fetchStreamBlob: (id: number, download: boolean = false) =>
    apiClient.get<Blob>(`/library/items/${id}/stream`, {
      params: download ? { download: true } : undefined,
      responseType: 'blob',
    }),

  upsertProgress: (
    id: number,
    data: {
      last_page?: number
      last_position_seconds?: number
      completion_pct?: number
      delta_time_seconds?: number
      is_completed?: boolean
    },
  ) => apiClient.post<{ success: boolean; progress: LibraryReadingProgress }>(`/library/items/${id}/progress`, data),

  createBookmark: (id: number, data: { page_number?: number; timestamp_seconds?: number; label: string }) =>
    apiClient.post<{ success: boolean; bookmark: LibraryBookmark }>(`/library/items/${id}/bookmarks`, data),

  deleteBookmark: (itemId: number, bookmarkId: number) =>
    apiClient.delete<{ success: boolean }>(`/library/items/${itemId}/bookmarks/${bookmarkId}`),

  createAnnotation: (
    id: number,
    data: { page_number?: number; timestamp_seconds?: number; color?: string; note_text: string; is_shared_with_class?: boolean },
  ) => apiClient.post<{ success: boolean; annotation: LibraryAnnotation }>(`/library/items/${id}/annotations`, data),

  deleteAnnotation: (itemId: number, annotationId: number) =>
    apiClient.delete<{ success: boolean }>(`/library/items/${itemId}/annotations/${annotationId}`),

  listCollections: (params?: { standard_id?: number; subject_id?: number; collection_type?: string }) =>
    apiClient.get<{ collections: LibraryCollection[] }>('/library/collections', { params }),

  createCollection: (data: {
    title: string
    description?: string
    collection_type?: string
    standard_id?: number | null
    division_id?: number | null
    subject_id?: number | null
    canonical_subject_id?: number | null
    exam_track?: string
  }) => apiClient.post<{ success: boolean; id: number; title: string }>('/library/collections', data),

  addCollectionItem: (collectionId: number, data: { material_id: number; sequence_order?: number; is_required?: boolean; notes?: string }) =>
    apiClient.post<{ success: boolean }>(`/library/collections/${collectionId}/items`, data),

  removeCollectionItem: (collectionId: number, materialId: number) =>
    apiClient.delete<{ success: boolean }>(`/library/collections/${collectionId}/items/${materialId}`),

  getAnalyticsSummary: () => apiClient.get<LibraryAnalyticsSummary>('/library/analytics/summary'),

  getItemEngagement: (id: number) => apiClient.get<LibraryEngagementResponse>(`/library/items/${id}/engagement`),

  getPolicies: () => apiClient.get<{ policies: LibraryPolicies }>('/library/policies'),

  updatePolicies: (data: Partial<LibraryPolicies>) =>
    apiClient.put<{ success: boolean; policies: LibraryPolicies }>('/library/policies', data),

  assignReadingHomework: (
    itemId: number,
    data: { standard_id: number; subject_id?: number | null; division_id?: number | null; title?: string; instructions?: string; due_date?: string; estimated_duration_minutes?: number },
  ) => apiClient.post<{ success: boolean; assignment_id: number; assignment_code: string; title: string }>(`/library/items/${itemId}/assign-homework`, data),

  publishFromEduBoard: (boardId: number, params?: { title?: string; chapter_tag?: string }) =>
    apiClient.post<{ success: boolean; material_id: number; title: string }>(`/library/from-eduboard/${boardId}`, null, { params }),
}

// ─── Import & Export ──────────────────────────────────────────────────────────

export const importExportApi = {
  getEntities: () => apiClient.get<SupportedEntity[]>('/import-export/entities'),
  downloadTemplate: (entity_type: string, file_format: 'xlsx' | 'csv' = 'xlsx') =>
    apiClient.get('/import-export/template', {
      params: { entity_type, file_format },
      responseType: 'blob',
    }),
  previewFile: (file: File, entity_type: string, mode: string = 'create_only', academic_year_id?: number) => {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('entity_type', entity_type)
    formData.append('mode', mode)
    if (academic_year_id) formData.append('academic_year_id', String(academic_year_id))
    return apiClient.post<ImportPreviewResponse>('/import-export/preview-file', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  previewGrid: (data: {
    entity_type: string
    headers?: string[]
    raw_rows?: any[][]
    raw_text?: string
    column_mapping?: Record<string, string>
    mode?: string
    academic_year_id?: number
  }) => apiClient.post<ImportPreviewResponse>('/import-export/preview-grid', data),
  execute: (data: {
    entity_type: string
    validated_rows: any[]
    mode?: string
    source_type?: string
    file_name?: string
    academic_year_id?: number
  }) => apiClient.post<ImportExecuteResult>('/import-export/execute', data),
  exportData: (params: ExportFilterParams) =>
    apiClient.get('/import-export/export', {
      params,
      responseType: 'blob',
    }),
  getHistory: (params?: { entity_type?: string; limit?: number; offset?: number }) =>
    apiClient.get<{
      items: ImportHistoryItem[]
      total: number
      limit: number
      offset: number
    }>('/import-export/history', { params }),
  getHistoryDetail: (id: number | string) =>
    apiClient.get<ImportHistoryDetail>(`/import-export/history/${id}`),
}

// ─── Print Forms & KYC ─────────────────────────────────────────────────────────

export const formsApi = {
  getCatalogue: (params?: { entity?: string; category?: string }) =>
    apiClient.get<{
      total: number
      forms: FormCatalogItem[]
    }>('/forms/catalogue', { params }),

  renderForm: (
    formId: string,
    params?: { record_id?: number | string; mode?: 'prefilled' | 'blank'; sections?: string }
  ) => apiClient.get<RenderedFormPayload>(`/forms/render/${formId}`, { params }),

  bulkRender: (payload: {
    form_id: string
    mode?: string
    record_ids?: number[]
    division_id?: number
    standard_id?: number
    sections?: string[]
  }) =>
    apiClient.post<{
      form_id: string
      title: string
      mode: string
      total_records: number
      forms: RenderedFormPayload[]
    }>('/forms/bulk-render', payload),

  getAuditLogs: (params?: { limit?: number }) =>
    apiClient.get<{
      total: number
      audit_logs: FormAuditLogItem[]
    }>('/forms/audit-logs', { params }),
}






// ─── Staff & Faculty Management ──────────────────────────────────────────────

export const staffApi = {
  list: (params?: {
    search?: string
    staff_type?: string
    department?: string
    employment_type?: string
    status?: string
    page?: number
    limit?: number
  }) =>
    apiClient.get<{
      items: StaffMember[]
      total: number
      page: number
      limit: number
      pages: number
    }>('/staff/', { params }),

  get: (userId: number | string) =>
    apiClient.get<StaffProfileDetail>(`/staff/${userId}`),

  create: (data: any) =>
    apiClient.post<{ success: boolean; message: string; user_id: number; employee_id: string; username?: string; temporary_password?: string }>(
      '/staff/',
      data
    ),

  update: (userId: number | string, data: any) =>
    apiClient.put<{ success: boolean; message: string }>(`/staff/${userId}`, data),

  assignmentsList: (params?: {
    teacher_id?: number
    division_id?: number
    standard_id?: number
    subject_id?: number
    academic_year_id?: number
  }) => apiClient.get<TeacherAssignmentItem[]>('/staff/assignments/list', { params }),

  createAssignment: (data: {
    teacher_user_id: number
    academic_year_id: number
    board_id: number
    standard_id: number
    division_id: number
    subject_id: number
    weekly_hours?: number
    is_class_teacher?: boolean
    notes?: string
  }) => apiClient.post<{ success: boolean; message: string; id: number }>('/staff/assignments/create', data),

  deleteAssignment: (assignmentId: number) =>
    apiClient.delete<{ success: boolean; message: string }>(`/staff/assignments/${assignmentId}`),

  dailyAttendance: (params?: { attendance_date?: string; staff_type?: string }) =>
    apiClient.get<StaffDailyAttendanceResponse>('/staff/attendance/daily', { params }),

  markAttendance: (data: {
    date: string
    records: Array<{
      user_id: number
      status: string
      check_in_time?: string
      check_out_time?: string
      hours_worked?: number
      remarks?: string
    }>
  }) => apiClient.post<{ success: boolean; message: string }>('/staff/attendance/mark', data),

  leavesList: (params?: { status?: string; user_id?: number }) =>
    apiClient.get<StaffLeaveItem[]>('/staff/leaves/list', { params }),

  applyLeave: (data: {
    leave_type: string
    start_date: string
    end_date: string
    days_count?: number
    reason: string
  }) => apiClient.post<{ success: boolean; message: string; id: number }>('/staff/leaves/apply', data),

  actionLeave: (leaveId: number, data: { action: 'approve' | 'reject'; action_remarks?: string }) =>
    apiClient.post<{ success: boolean; message: string }>(`/staff/leaves/${leaveId}/action`, data),

  dashboardStats: () =>
    apiClient.get<Record<string, any>>('/staff/dashboard/stats'),

  documentCatalogue: (params?: { category?: string }) =>
    apiClient.get<StaffDocumentTemplate[]>('/staff/documents-forms/catalogue', { params }),

  renderDocument: (formId: string, params: { user_id: number | string; period_month?: string }) =>
    apiClient.get<StaffDocumentRenderResponse>(`/staff/documents-forms/render/${formId}`, { params }),

  getTeacherDashboard: (academic_year_id?: number | string) =>
    apiClient.get<TeacherDashboardData>('/staff/teachers/dashboard', { params: { academic_year_id } }),

  getStaffDashboard: () =>
    apiClient.get<StaffDashboardData>('/staff/non-teaching/dashboard'),

  updateLifecycle: (userId: number | string, data: StaffLifecyclePayload) =>
    apiClient.post<{ status: string; action: string; user_id: number; old_status: string; new_status: string; effective_date: string; is_active: boolean }>(
      `/staff/${userId}/lifecycle`,
      data
    ),

  getActivityHistory: (userId: number | string, limit?: number) =>
    apiClient.get<EmployeeActivityHistoryItem[]>(`/staff/${userId}/activity-history`, { params: { limit } }),

  getBankAccounts: (userId: number | string) =>
    apiClient.get<Array<{
      id: number
      staff_profile_id: number
      account_holder_name: string
      bank_name: string
      account_number: string
      ifsc_code: string
      branch_name?: string
      account_type: string
      is_primary: boolean
      is_verified: boolean
    }>>(`/staff/${userId}/bank-accounts`),

  addBankAccount: (userId: number | string, data: any) =>
    apiClient.post<{ success: boolean; message: string; id: number }>(`/staff/${userId}/bank-accounts`, data),

  setPrimaryBankAccount: (userId: number | string, accountId: number) =>
    apiClient.put<{ success: boolean; message: string }>(`/staff/${userId}/bank-accounts/${accountId}/set-primary`),

  deleteBankAccount: (userId: number | string, accountId: number) =>
    apiClient.delete<{ success: boolean; message: string }>(`/staff/${userId}/bank-accounts/${accountId}`),

  getKeyContacts: (userId: number | string) =>
    apiClient.get<Array<{
      id: number
      staff_profile_id: number
      contact_name: string
      relationship: string
      phone_primary: string
      phone_secondary?: string
      email?: string
      address?: string
      is_primary_emergency: boolean
    }>>(`/staff/${userId}/key-contacts`),

  addKeyContact: (userId: number | string, data: any) =>
    apiClient.post<{ success: boolean; message: string; id: number }>(`/staff/${userId}/key-contacts`, data),

  deleteKeyContact: (userId: number | string, contactId: number) =>
    apiClient.delete<{ success: boolean; message: string }>(`/staff/${userId}/key-contacts/${contactId}`),

  getAddresses: (userId: number | string) =>
    apiClient.get<Array<{
      id: number
      staff_profile_id: number
      address_type: string
      address_line: string
      city: string
      state: string
      pincode: string
      country: string
      is_primary: boolean
      is_active: boolean
    }>>(`/staff/${userId}/addresses`),

  addAddress: (userId: number | string, data: any) =>
    apiClient.post<{ success: boolean; message: string; id: number }>(`/staff/${userId}/addresses`, data),

  setPrimaryAddress: (userId: number | string, addressId: number) =>
    apiClient.put<{ success: boolean; message: string }>(`/staff/${userId}/addresses/${addressId}/set-primary`),

  deleteAddress: (userId: number | string, addressId: number) =>
    apiClient.delete<{ success: boolean; message: string }>(`/staff/${userId}/addresses/${addressId}`),
}

// ─── SysAdmin Superuser Governance ───────────────────────────────────────────

export const sysadminApi = {
  getOverview: () =>
    apiClient.get<SysAdminOverview>('/sysadmin/overview'),

  getSecurityAuditLogs: (params?: {
    user_id?: number
    resource_type?: string
    severity?: string
    is_system_only?: boolean
    search?: string
    from_date?: string
    to_date?: string
    page?: number
    limit?: number
  }) => apiClient.get<SecurityAuditLogsResponse>('/sysadmin/security-audit-logs', { params }),

  executeUniversalEdit: (data: UniversalEditPayload) =>
    apiClient.post<{
      success: boolean
      message: string
      model_name: string
      record_id: number
      updated_fields: string[]
      audit_id: number
    }>('/sysadmin/universal-edit', data),

  getSystemSettings: () =>
    apiClient.get<SystemSettings>('/sysadmin/system-settings'),

  updateSystemSettings: (data: Partial<SystemSettings>) =>
    apiClient.put<{ success: boolean; message: string; data: Partial<SystemSettings> }>(
      '/sysadmin/system-settings',
      data
    ),
}

export interface LicenseActivationHistoryItem {
  activation_id: number
  device_label: string
  status: 'active' | 'released' | 'deactivated'
  activated_at: string | null
  last_seen_at: string | null
  deactivated_at: string | null
  release_source: 'customer' | 'support' | null
}

export interface LicenseActivationOption {
  license_id: number
  serial_number: string | null
  seats: number
  activation_count: number
  active_activation_count?: number
  product_name?: string | null
  product_code?: string | null
  edition?: string | null
  license_model?: string | null
  status?: string
  expires_at?: string | null
  transfer_available_at?: string | null
  transfer_cooldown_active?: boolean | number
  activation_history?: LicenseActivationHistoryItem[]
}

export const licenseApi = {
  getStatus: (institution_id?: number) =>
    apiClient.get<LicenseStatusResponse>('/license/status', {
      params: institution_id ? { institution_id } : undefined,
    }),
  activate: (
    activation: {
      license_key?: string
      serial_number?: string
      activation_key?: string
      email?: string
      email_challenge_id?: string
      license_id?: number
      registration?: NonNullable<LicenseStatusResponse['registration']>
      reactivation_request_id?: string
    },
    institution_id?: number,
  ) =>
    apiClient.post<LicenseActivationResponse>(
      '/license/activate',
      activation,
      { params: institution_id ? { institution_id } : undefined },
    ),
  customerLogin: (email: string, password: string, institution_id?: number) =>
    apiClient.post<{ ok: boolean; session_token: string; email: string }>(
      '/license/customer/login',
      { email, password },
      { params: institution_id ? { institution_id } : undefined },
    ),
  getCustomerReactivations: (session_token?: string, institution_id?: number) =>
    apiClient.get<{
      ok: boolean
      licenses: LicenseActivationOption[]
    }>('/license/customer/reactivations', {
      params: institution_id ? { institution_id } : undefined,
      headers: session_token ? { 'X-License-Session': session_token } : undefined,
    }),
  requestCustomerReactivation: (
    license_id: number,
    session_token?: string,
    institution_id?: number,
    surrender_confirmed = false,
    surrender_reason?: string,
    surrendered_activation_id?: number,
  ) =>
    apiClient.post<{
      ok: boolean
      id: string
      status: 'approved' | 'pending' | 'rejected' | 'expired'
      registered_phone?: string
      message?: string
      decision_reason?: string | null
      auto_approved?: boolean
      auto_approval_mode?: string | null
    }>(
      '/license/customer/request',
      {
        license_id,
        session_token,
        surrender_confirmed,
        ...(surrender_confirmed && surrender_reason ? { surrender_reason } : {}),
        ...(surrender_confirmed && surrendered_activation_id
          ? { surrendered_activation_id }
          : {}),
      },
      {
        params: institution_id ? { institution_id } : undefined,
        headers: session_token ? { 'X-License-Session': session_token } : undefined,
      },
    ),
  pollCustomerReactivation: (request_id: string, session_token?: string, institution_id?: number) =>
    apiClient.get<{
      ok: boolean
      id: string
      status: 'approved' | 'pending' | 'rejected' | 'expired'
      registered_phone?: string
      message?: string
      decision_reason?: string | null
    }>(`/license/customer/request/${request_id}`, {
      params: institution_id ? { institution_id } : undefined,
      headers: session_token ? { 'X-License-Session': session_token } : undefined,
    }),
  requestEmailCode: (
    request: {
      purpose: 'activation' | 'email_change'
      email: string
      target_email?: string
      serial_number?: string
    },
    institution_id?: number,
  ) =>
    apiClient.post<{ ok: boolean; challenge_id: string; message: string }>(
      '/license/email/request',
      request,
      { params: institution_id ? { institution_id } : undefined },
    ),
  verifyEmailCode: (challenge_id: string, code: string, institution_id?: number) =>
    apiClient.post<{
      ok: boolean
      stage: 'target_email' | 'complete'
      registered_email?: string
      licenses?: LicenseActivationOption[]
      message?: string
    }>(
      '/license/email/verify',
      { challenge_id, code },
      { params: institution_id ? { institution_id } : undefined },
    ),
  deactivate: (institution_id?: number) =>
    apiClient.post<{ ok: boolean; deactivated: boolean }>(
      '/license/deactivate',
      {},
      { params: institution_id ? { institution_id } : undefined },
    ),
  createOfflineRequest: (
    serial_number: string,
    registration: NonNullable<LicenseStatusResponse['registration']>,
    institution_id?: number,
  ) =>
    apiClient.post<Record<string, unknown>>(
      '/license/offline-request',
      { serial_number, registration },
      { params: institution_id ? { institution_id } : undefined },
    ),
  importOfflineArtifact: (artifact: Record<string, unknown>, institution_id?: number) =>
    apiClient.post<LicenseActivationResponse>(
      '/license/offline-import',
      { artifact },
      { params: institution_id ? { institution_id } : undefined },
    ),
  startTrial: (institution_id?: number) =>
    apiClient.post<{
      ok: boolean
      already_started: boolean
      mode: 'trial'
      license_model: string
      edition: string
      started_at: string
      expires_at: string
      days_remaining: number
      limits: { max_students: number; max_staff: number; seats: number }
    }>(
      '/license/trial/start',
      {},
      { params: institution_id ? { institution_id } : undefined },
    ),
}

// ─── Housekeeping & Database Operations API ──────────────────────────────────
export const housekeepingApi = {
  getOverview: (institutionId?: number) =>
    apiClient.get<HousekeepingOverview>('/housekeeping/overview', {
      params: institutionId ? { institution_id: institutionId } : undefined,
    }),

  listBackups: (refresh = false) =>
    apiClient.get<{ backups: HousekeepingBackupItem[] }>('/housekeeping/backups', {
      params: refresh ? { refresh: true } : undefined,
    }),

  createBackup: (data: {
    label?: string
    backup_format?: 'edu' | 'edu_sql' | 'custom' | 'plain_sql'
    notes?: string
    mirror_dir?: string
  }) => apiClient.post<HousekeepingCreateBackupResponse>('/housekeeping/backups', data),

  verifyBackup: (filename: string, source: 'backups' | 'legacy_data' = 'backups') =>
    apiClient.post<HousekeepingVerifyResponse>(
      `/housekeeping/backups/${encodeURIComponent(filename)}/verify`,
      null,
      { params: { source } }
    ),

  downloadBackup: (filename: string, source: 'backups' | 'legacy_data' = 'backups') =>
    apiClient.get<Blob>(`/housekeeping/backups/${encodeURIComponent(filename)}/download`, {
      params: { source },
      responseType: 'blob',
    }),

  uploadBackup: (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    return apiClient.post<HousekeepingVerifyResponse>('/housekeeping/backups/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },

  pruneBackups: (data: { retain_daily: number; retain_weekly: number; retain_monthly: number }) =>
    apiClient.post<HousekeepingPruneResponse>('/housekeeping/backups/prune', data),

  runRestoreDrill: (data: { filename: string; source: 'backups' | 'legacy_data' }) =>
    apiClient.post<HousekeepingDrillResponse>('/housekeeping/restore/drill', data),

  executeLiveRestore: (data: {
    filename: string
    source: 'backups' | 'legacy_data'
    confirmation_phrase: string
    reason: string
  }) => apiClient.post<HousekeepingRestoreResponse>('/housekeeping/restore', data),

  runVacuum: (tables?: string[]) =>
    apiClient.post<HousekeepingVacuumResponse>('/housekeeping/maintenance/vacuum', {
      tables: tables && tables.length > 0 ? tables : undefined,
    }),

  runReconcile: (params?: { institution_id?: number; is_demo?: boolean }) =>
    apiClient.post<HousekeepingReconciliationResult>('/housekeeping/maintenance/reconcile', null, {
      params,
    }),

  getIntegrity: (params?: { frontend_version?: string; frontend_build?: string }) =>
    apiClient.get<HousekeepingIntegrityReport>('/housekeeping/integrity', { params }),

  repairIntegrity: (mode: 'migrate' | 'rebuild_indexes' | 'rebuild_masters' | 'cleanup_locks', institutionId?: number) =>
    apiClient.post<HousekeepingIntegrityRepairResponse>(
      '/housekeeping/integrity/repair',
      { mode },
      { params: institutionId ? { institution_id: institutionId } : undefined }
    ),

  getPolicy: (institutionId?: number) =>
    apiClient.get<HousekeepingPolicy>('/housekeeping/policy', {
      params: institutionId ? { institution_id: institutionId } : undefined,
    }),

  updatePolicy: (data: Partial<HousekeepingPolicy> & { reason?: string }, institutionId?: number) =>
    apiClient.put<HousekeepingPolicy>('/housekeeping/policy', data, {
      params: institutionId ? { institution_id: institutionId } : undefined,
    }),

  getHistory: (limit = 50) =>
    apiClient.get<{ events: HousekeepingHistoryEvent[] }>('/housekeeping/history', {
      params: { limit },
    }),

  getStorage: () =>
    apiClient.get<HousekeepingStorageTelemetry>('/housekeeping/storage'),

  cleanOrphans: () =>
    apiClient.post<HousekeepingCleanOrphansResponse>('/housekeeping/storage/clean-orphans'),

  previewLogCleanup: (params?: { retention_days?: number; categories?: string[] }) =>
    apiClient.get<HousekeepingLogCleanupPreview>('/housekeeping/cleanup/preview', { params }),

  executeLogCleanup: (data: {
    retention_days?: number
    categories?: string[]
    confirm: boolean
  }) => apiClient.post<HousekeepingLogCleanupExecuteResponse>('/housekeeping/cleanup/execute', data),

  downloadLogArchive: (filename: string) =>
    apiClient.get<Blob>(`/housekeeping/cleanup/archives/${encodeURIComponent(filename)}/download`, {
      responseType: 'blob',
    }),

  getAlerts: (institutionId?: number) =>
    apiClient.get<HousekeepingAlertsSummary>('/housekeeping/alerts', {
      params: institutionId ? { institution_id: institutionId } : undefined,
    }),

  dispatchAlertEmail: (data?: { recipient_email?: string }, institutionId?: number) =>
    apiClient.post<HousekeepingAlertNotifyResponse>('/housekeeping/alerts/notify', data || {}, {
      params: institutionId ? { institution_id: institutionId } : undefined,
    }),

  getDestinations: (institutionId?: number) =>
    apiClient.get<{ destinations: BackupDestination[] }>('/housekeeping/destinations', {
      params: institutionId ? { institution_id: institutionId } : undefined,
    }),

  saveDestination: (data: Partial<BackupDestination>, institutionId?: number) =>
    apiClient.post<{ destination: BackupDestination; message: string }>('/housekeeping/destinations', data, {
      params: institutionId ? { institution_id: institutionId } : undefined,
    }),

  deleteDestination: (destId: string, institutionId?: number) =>
    apiClient.delete<{ success: boolean; message: string }>(`/housekeeping/destinations/${encodeURIComponent(destId)}`, {
      params: institutionId ? { institution_id: institutionId } : undefined,
    }),

  testDestination: (data: Partial<BackupDestination>) =>
    apiClient.post<DestinationTestResult>('/housekeeping/destinations/test', data),

  dispatchBackup: (data: { filename?: string; source?: string }, institutionId?: number) =>
    apiClient.post<BackupDispatchResult>('/housekeeping/backups/dispatch', data, {
      params: institutionId ? { institution_id: institutionId } : undefined,
    }),
}

// ─── Institute Settings Workspace & Configuration ───────────────────────────

export const settingsApi = {
  getProfile: () =>
    apiClient.get<InstituteProfile>('/settings/profile'),

  updateProfile: (data: Partial<InstituteProfile>) =>
    apiClient.put<{ status: string; message: string; profile: InstituteProfile }>('/settings/profile', data),

  getAll: () =>
    apiClient.get<AllSettingsState>('/settings/all'),

  updateBatch: (category: string, settings: Record<string, any>, reason?: string) =>
    apiClient.put<{ status: string; message: string }>('/settings/batch', { category, settings, reason }),

  getLookups: (category?: string) =>
    apiClient.get<LookupsResponse>('/settings/lookups', { params: category ? { category } : {} }),

  createLookup: (data: Omit<LookupItem, 'id' | 'is_system'>) =>
    apiClient.post<{ status: string; message: string; item: LookupItem }>('/settings/lookups', data),

  updateLookup: (id: number, data: Partial<LookupItem>) =>
    apiClient.put<{ status: string; message: string; item: LookupItem }>(`/settings/lookups/${id}`, data),

  deleteLookup: (id: number) =>
    apiClient.delete<{ status: string; message: string }>(`/settings/lookups/${id}`),

  getAuditLogs: (params?: { category?: string; limit?: number }) =>
    apiClient.get<SettingAuditLogItem[]>('/settings/audit-logs', { params }),

  resetDefaults: (category: string) =>
    apiClient.post<{ status: string; message: string }>(`/settings/reset-defaults?category=${category}`),
}

// ─── Optional Device-Wise Security Binding ───────────────────────────
export const deviceBindingApi = {
  getSettings: (institution_id?: number) =>
    apiClient.get<{ status: string; settings: DeviceBindingSettings }>('/security/device-binding/settings', {
      params: institution_id ? { institution_id } : {},
    }),

  updateSettings: (data: Partial<DeviceBindingSettings>, institution_id?: number) =>
    apiClient.put<{ status: string; message: string; settings: DeviceBindingSettings }>(
      '/security/device-binding/settings',
      data,
      { params: institution_id ? { institution_id } : {} }
    ),

  safeDisable: (institution_id?: number) =>
    apiClient.post<{ status: string; message: string; settings: DeviceBindingSettings }>(
      '/security/device-binding/disable',
      {},
      { params: institution_id ? { institution_id } : {} }
    ),

  getDevices: (params?: { user_id?: number; status?: string; institution_id?: number }) =>
    apiClient.get<{ status: string; count: number; devices: UserDeviceItem[] }>(
      '/security/device-binding/devices',
      { params }
    ),

  registerDevice: (data: RegisterDevicePayload, institution_id?: number) =>
    apiClient.post<{ status: string; message: string; device: any }>(
      '/security/device-binding/devices',
      data,
      { params: institution_id ? { institution_id } : {} }
    ),

  approveDevice: (deviceId: number, institution_id?: number) =>
    apiClient.put<{ status: string; message: string; device: any }>(
      `/security/device-binding/devices/${deviceId}/approve`,
      {},
      { params: institution_id ? { institution_id } : {} }
    ),

  revokeDevice: (deviceId: number, reason?: string, institution_id?: number) =>
    apiClient.put<{ status: string; message: string; device: any }>(
      `/security/device-binding/devices/${deviceId}/revoke`,
      { reason },
      { params: institution_id ? { institution_id } : {} }
    ),

  deleteDevice: (deviceId: number, institution_id?: number) =>
    apiClient.delete<{ status: string; message: string }>(
      `/security/device-binding/devices/${deviceId}`,
      { params: institution_id ? { institution_id } : {} }
    ),

  setTrust: (deviceId: number, isTrusted: boolean, institutionId?: number) =>
    apiClient.put<{ status: string; message: string; device: any }>(
      `/security/device-binding/devices/${deviceId}/trust`,
      { is_trusted: isTrusted },
      { params: institutionId ? { institution_id: institutionId } : {} }
    ),

  terminateSession: (deviceId: number, institutionId?: number) =>
    apiClient.post<{ status: string; message: string; device: any }>(
      `/security/device-binding/devices/${deviceId}/terminate-session`,
      {},
      { params: institutionId ? { institution_id: institutionId } : {} }
    ),

  terminateUserSessions: (userId: number, institutionId?: number) =>
    apiClient.post<{ status: string; message: string; terminated_count: number }>(
      '/security/device-binding/sessions/terminate-user',
      { user_id: userId },
      { params: institutionId ? { institution_id: institutionId } : {} }
    ),

  getIncidents: (params?: { institution_id?: number; severity?: string; limit?: number }) =>
    apiClient.get<SecurityIncidentsResponse>(
      '/security/device-binding/incidents',
      { params }
    ),
}

// ─── Centralized Communication & Sharing Module ──────────────────────────────

export const communicationApi = {
  getTemplates: (params?: { category?: string; channel?: string }) =>
    apiClient.get<MessageTemplateItem[]>('/communication/templates', { params }),

  createTemplate: (data: Omit<MessageTemplateItem, 'id' | 'is_system' | 'created_at' | 'updated_at'>) =>
    apiClient.post<{ status: string; message: string; template: MessageTemplateItem }>('/communication/templates', data),

  updateTemplate: (id: number, data: Partial<MessageTemplateItem>) =>
    apiClient.put<{ status: string; message: string }>(`/communication/templates/${id}`, data),

  deleteTemplate: (id: number) =>
    apiClient.delete<{ status: string; message: string }>(`/communication/templates/${id}`),

  shareDocument: (data: ShareDocumentPayload) =>
    apiClient.post<ShareDocumentResponse>('/communication/share-document', data),

  getSharedDocument: (token: string, pin?: string) =>
    apiClient.get<any>(`/communication/shared-doc/${token}`, { params: pin ? { pin } : {} }),

  sendMessage: (data: SendMessagePayload) =>
    apiClient.post<{ status: string; message: string; dispatched_count: number; results: any[]; whatsapp_links: any[] }>(
      '/communication/send',
      data
    ),

  searchRecipients: (params: { query?: string; target_type?: string }) =>
    apiClient.get<RecipientItem[]>('/communication/recipients/search', { params }),

  getLogs: (params?: { channel?: string; status?: string; recipient_type?: string; search?: string; page?: number; limit?: number }) =>
    apiClient.get<CommunicationLogsResponse>('/communication/logs', { params }),

  retryLog: (id: number) =>
    apiClient.post<{ status: string; message: string }>(`/communication/logs/${id}/retry`),

  getDiagnostics: () =>
    apiClient.get<ChannelDiagnostics>('/communication/diagnostics'),

  testChannel: (data: { channel: string; destination: string; message?: string }) =>
    apiClient.post<{ status: string; channel: string; destination: string; dispatch_status: string; reference_id?: string }>(
      '/communication/diagnostics/test',
      data
    ),

  getAutomationRules: () =>
    apiClient.get<AutomationRules>('/communication/automation/rules'),

  updateAutomationRules: (data: Partial<AutomationRules>) =>
    apiClient.post<{ status: string; message: string; rules: AutomationRules }>('/communication/automation/rules', data),

  previewFeeReminders: (params?: { min_balance?: number; search?: string }) =>
    apiClient.post<{ count: number; min_balance: number; queue: FeeReminderQueueItem[] }>(
      '/communication/automation/fee-reminders/preview',
      params || {},
      { params }
    ),

  dispatchFeeReminders: (data: { reminders: FeeReminderQueueItem[]; channel?: string }) =>
    apiClient.post<{ status: string; message: string; count: number; results: any[] }>('/communication/automation/fee-reminders/dispatch', data),

  dispatchAttendanceAlert: (data: { student_id: number; date: string; status: string; remarks?: string }) =>
    apiClient.post<{ status: string; message: string; alert: any }>('/communication/automation/attendance-alerts', data),

  getAutomationTriggers: () =>
    apiClient.get<AutomationTriggerStatus>('/communication/automation/triggers'),

  dispatchPaymentReceiptNotification: (paymentId: number, data?: { channel?: string }) =>
    apiClient.post<{ status: string; message: string; receipt: any }>(`/communication/automation/dispatch-payment-receipt/${paymentId}`, data),

  dispatchHomeworkNotification: (homeworkId: number, data?: { channel?: string }) =>
    apiClient.post<{ status: string; message: string; summary: any }>(`/communication/automation/dispatch-homework/${homeworkId}`, data),

  dispatchExamScheduleNotification: (examId: number, data?: { channel?: string }) =>
    apiClient.post<{ status: string; message: string; summary: any }>(`/communication/automation/dispatch-exam-schedule/${examId}`, data),

  getNotices: (params?: { standard_id?: number; division_id?: number; category?: string; search?: string }) =>
    apiClient.get<{ data: NoticeBoardItem[]; total: number }>('/communication/notices', { params }),

  createNotice: (data: {
    title: string
    content: string
    category: string
    standard_id?: number | null
    division_id?: number | null
    is_pinned?: boolean
    publish_date?: string
  }) =>
    apiClient.post<{ status: string; message: string; data: any }>('/communication/notices', data),

  updateNotice: (
    id: number,
    data: {
      title?: string
      content?: string
      category?: string
      standard_id?: number | null
      division_id?: number | null
      is_pinned?: boolean
      publish_date?: string
    }
  ) =>
    apiClient.put<{ status: string; message: string; data: any }>(`/communication/notices/${id}`, data),

  togglePinNotice: (id: number) =>
    apiClient.patch<{ status: string; message: string; is_pinned: boolean }>(`/communication/notices/${id}/pin`),

  deleteNotice: (id: number) =>
    apiClient.delete<{ status: string; message: string }>(`/communication/notices/${id}`),
}

// ─── Release & Change Management ─────────────────────────────────────────────

export const releasesApi = {
  getCurrent: () =>
    apiClient.get<SystemReleaseCurrent>('/releases/current'),

  list: (params?: { status?: string; environment?: string; page?: number; limit?: number }) =>
    apiClient.get<{ total: number; page: number; limit: number; items: SystemReleaseListItem[] }>('/releases/', { params }),

  getPendingChanges: () =>
    apiClient.get<PendingChangesResponse>('/releases/pending-changes'),

  get: (id: number | string) =>
    apiClient.get<SystemReleaseDetail>(`/releases/${id}`),

  generateDraft: (data: {
    version?: string
    title?: string
    environment?: string
    bump_type?: string
    is_critical_security?: boolean
    migration_plan?: string
  }) => apiClient.post<{ message: string; release_id: number; version: string; build_number: string; status: string }>(
    '/releases/generate-draft',
    data
  ),

  update: (id: number | string, data: {
    title?: string
    release_notes_markdown?: string
    release_notes_structured?: any
    migration_plan?: string
    is_critical_security?: boolean
  }) => apiClient.put<{ message: string; release_id: number }>(`/releases/${id}`, data),

  validate: (id: number | string) =>
    apiClient.post<{ release_id: number; version: string; status: string; validation_status: string; checks: any }>(
      `/releases/${id}/validate`
    ),

  promoteRc: (id: number | string) =>
    apiClient.post<{ message: string; status: string; build_number: string }>(`/releases/${id}/promote-rc`),

  approve: (id: number | string) =>
    apiClient.post<{ message: string; status: string; approved_at: string }>(`/releases/${id}/approve`),

  publish: (id: number | string) =>
    apiClient.post<{ message: string; status: string; version: string; build_number: string; published_at: string }>(
      `/releases/${id}/publish`
    ),

  rollback: (id: number | string, data: { reason: string; target_version?: string }) =>
    apiClient.post<{ message: string; status: string; rollback_target_version: string; rollback_reason: string; rolled_back_at: string }>(
      `/releases/${id}/rollback`,
      data
    ),

  getAudit: (id: number | string) =>
    apiClient.get<ReleaseAuditLogItem[]>(`/releases/${id}/audit`),

  checkUpdate: () =>
    apiClient.get<SystemUpdateCheckResponse>('/releases/check-update'),

  getUpdateStatus: () =>
    apiClient.get<SystemUpdateStatusResponse>('/releases/update-status'),

  applyUpdate: (data: { target_version: string; offline_package_path?: string }) =>
    apiClient.post<{ message: string; target_version: string; status: string }>('/releases/apply-update', data),

  resetUpdateStatus: () =>
    apiClient.post<{ message: string }>('/releases/reset-update-status'),
}


// ─── Teacher Payroll ────────────────────────────────────────────────────────

export const teacherPayrollApi = {
  getTeachers: () => apiClient.get<any[]>('/teacher-payroll/teachers'),
  getProfiles: () => apiClient.get<any[]>('/teacher-payroll/profiles'),
  getProfileDetails: (teacherUserId: number | string) =>
    apiClient.get<any>(`/teacher-payroll/profiles/${teacherUserId}`),
  updateProfile: (teacherUserId: number | string, data: any) =>
    apiClient.put<any>(`/teacher-payroll/profiles/${teacherUserId}`, data),
  addMilestone: (profileId: number | string, data: any) =>
    apiClient.post<any>(`/teacher-payroll/profiles/${profileId}/milestones`, data),
  updateMilestone: (milestoneId: number | string, data: any) =>
    apiClient.put<any>(`/teacher-payroll/milestones/${milestoneId}`, data),

  getSessions: (params?: any) => apiClient.get<any>('/teacher-payroll/sessions', { params }),
  createSession: (data: any) => apiClient.post<any>('/teacher-payroll/sessions', data),
  updateSession: (sessionId: number | string, data: any) =>
    apiClient.put<any>(`/teacher-payroll/sessions/${sessionId}`, data),
  bulkApproveSessions: (sessionIds: number[]) =>
    apiClient.post<any>('/teacher-payroll/sessions/bulk-approve', { session_ids: sessionIds }),
  rejectSession: (sessionId: number | string, reason: string) =>
    apiClient.post<any>(`/teacher-payroll/sessions/${sessionId}/reject`, { reason }),
  assignSubstitute: (sessionId: number | string, substituteTeacherId: number, reason?: string) =>
    apiClient.post<any>(`/teacher-payroll/sessions/${sessionId}/substitute`, {
      substitute_teacher_id: substituteTeacherId,
      reason,
    }),

  getMonthlyPayrolls: (params?: any) => apiClient.get<any[]>('/teacher-payroll/monthly', { params }),
  getPayrollDetails: (payrollId: number | string) =>
    apiClient.get<any>(`/teacher-payroll/monthly/${payrollId}`),
  calculatePayroll: (data: { teacher_user_id: number; month: number; year: number; academic_year_id?: number }) =>
    apiClient.post<any>('/teacher-payroll/monthly/calculate', data),
  bulkCalculatePayroll: (data: { month: number; year: number; academic_year_id?: number }) =>
    apiClient.post<any>('/teacher-payroll/monthly/bulk-calculate', data),
  submitPayroll: (payrollId: number | string) =>
    apiClient.post<any>(`/teacher-payroll/monthly/${payrollId}/submit`),
  approvePayroll: (payrollId: number | string) =>
    apiClient.post<any>(`/teacher-payroll/monthly/${payrollId}/approve`),
  finalizePayroll: (payrollId: number | string) =>
    apiClient.post<any>(`/teacher-payroll/monthly/${payrollId}/finalize`),
  adjustPayroll: (payrollId: number | string, data: any) =>
    apiClient.post<any>(`/teacher-payroll/monthly/${payrollId}/adjust`, data),

  getVouchers: (params?: any) => apiClient.get<any[]>('/teacher-payroll/vouchers', { params }),
  recordVoucher: (payrollId: number | string, data: any) =>
    apiClient.post<any>(`/teacher-payroll/monthly/${payrollId}/vouchers`, data),
  reverseVoucher: (voucherId: number | string, reversalReason: string) =>
    apiClient.post<any>(`/teacher-payroll/vouchers/${voucherId}/reverse`, { reversal_reason: reversalReason }),

  getReport: (reportType: string, params?: any) =>
    apiClient.get<any[]>(`/teacher-payroll/reports/${reportType}`, { params }),
  exportReportUrl: (reportType: string, params?: any) => {
    const q = new URLSearchParams()
    if (params) {
      Object.keys(params).forEach((k) => {
        if (params[k] !== undefined && params[k] !== null && params[k] !== '') {
          q.append(k, String(params[k]))
        }
      })
    }
    return `/api/v1/teacher-payroll/reports/${reportType}/export?${q.toString()}`
  }
}


// ─── CodeX Engine ────────────────────────────────────────────────────────────

export const codexApi = {
  getConfig: () => apiClient.get<CodexConfigResponse>('/codex/config'),
  updateConfig: (data: any) =>
    apiClient.put<{ message: string; config: any }>('/codex/config', data),
  getProfiles: () => apiClient.get<CodexMappingProfile[]>('/codex/profiles'),
  createProfile: (data: any) => apiClient.post<{ message: string; id: number }>('/codex/profiles', data),
  updateProfile: (profileId: number | string, data: any) =>
    apiClient.put<{ message: string; version: number }>(`/codex/profiles/${profileId}`, data),
  getProfileVersions: (profileId: number | string) =>
    apiClient.get<CodexMappingVersion[]>(`/codex/profiles/${profileId}/versions`),
  rollbackProfile: (profileId: number | string, targetVersion: number) =>
    apiClient.post<{ message: string }>(`/codex/profiles/${profileId}/rollback/${targetVersion}`),
  getScopes: () => apiClient.get<CodexScopeAssignment[]>('/codex/scopes'),
  saveScope: (data: any) => apiClient.post<{ message: string; id: number }>('/codex/scopes', data),
  deleteScope: (scopeId: number | string) =>
    apiClient.delete<{ message: string }>(`/codex/scopes/${scopeId}`),
  encode: (data: { value: any; profile_id?: number }) =>
    apiClient.post<{ raw_value: any; encoded_value: string; profile_id: number; version: number }>('/codex/encode', data),
  decode: (data: { code: string; profile_id?: number; version?: number; pin?: string; value_type?: 'numeric' | 'phone' }) =>
    apiClient.post<{
      code: string
      decoded_value: number
      decoded_digits?: string
      formatted_value: string
      value_type?: string
      version_used: number
    }>('/codex/decode', data),
  generateQr: (data: { encoded_payload: string; actual_value?: number; duration_seconds?: number; requires_pin?: boolean }) =>
    apiClient.post<{ token: string; encoded_payload: string; expires_at: string; qr_data: string }>('/codex/generate-qr', data),
  getAuditLogs: (params?: { limit?: number; action?: string; search?: string }) =>
    apiClient.get<CodexAuditLogItem[]>('/codex/audit-logs', { params }),
  getUserStatus: (module?: string) =>
    apiClient.get<{ is_enabled: boolean; visibility_mode: string; can_decode: boolean; can_generate_qr: boolean; reason: string }>('/codex/user-status', { params: { module } }),
}

// ─── Lead Management & CRM ───────────────────────────────────────────────────

export const leadsApi = {
  getLeads: (params?: {
    stage?: string
    priority?: string
    source?: string
    assigned_to_id?: number
    standard_id?: number
    academic_year_id?: number
    search?: string
    follow_up_filter?: string
    page?: number
    limit?: number
  }) => apiClient.get<{ items: LeadItem[]; total: number; page: number; limit: number; total_pages: number }>('/leads', { params }),

  getKanban: (params?: { source?: string; assigned_to_id?: number }) =>
    apiClient.get<LeadKanbanResponse>('/leads/kanban', { params }),

  getMetrics: () =>
    apiClient.get<LeadMetricsSummary>('/leads/metrics/summary'),

  getLeadDossier: (id: number | string) =>
    apiClient.get<LeadDossierResponse>(`/leads/${id}`),

  createLead: (data: any) =>
    apiClient.post<LeadItem>('/leads', data),

  updateLead: (id: number | string, data: any) =>
    apiClient.put<LeadItem>(`/leads/${id}`, data),

  updateStage: (id: number | string, data: { stage: string; remarks?: string; lost_reason?: string; lost_notes?: string }) =>
    apiClient.patch<LeadItem>(`/leads/${id}/stage`, data),

  addFollowUp: (id: number | string, data: { follow_up_type: string; outcome?: string; remarks: string; next_follow_up_at?: string | null; update_lead_stage?: string }) =>
    apiClient.post<{ success: boolean; message: string }>(`/leads/${id}/follow-ups`, data),

  scheduleDemo: (id: number | string, data: { standard_id?: number; subject_id?: number; teacher_id?: number; scheduled_at: string; feedback?: string }) =>
    apiClient.post<{ success: boolean; message: string }>(`/leads/${id}/demo-classes`, data),

  scheduleDemoClass: (id: number | string, data: { standard_id?: number; subject_id?: number; teacher_id?: number; scheduled_at: string; feedback?: string }) =>
    apiClient.post<{ success: boolean; message: string }>(`/leads/${id}/demo-classes`, data),

  getFollowUps: (params?: {
    status?: string
    follow_up_type?: string
    counsellor_id?: number
    search?: string
    limit?: number
    offset?: number
  }) => apiClient.get<FollowUpQueueResponse>('/leads/follow-ups', { params }),

  getDemoClasses: (params?: {
    status?: string
    teacher_id?: number
    standard_id?: number
    search?: string
    limit?: number
    offset?: number
  }) => apiClient.get<DemoClassQueueResponse>('/leads/demo-classes', { params }),

  updateDemoClass: (demoId: number | string, data: { status?: string; rating?: number; feedback?: string; scheduled_at?: string }) =>
    apiClient.put<{ success: boolean; message: string; demo: any }>(`/leads/demo-classes/${demoId}`, data),

  getSourcesSummary: () =>
    apiClient.get<LeadSourcesResponse>('/leads/sources/summary'),

  getCampaignsSummary: () =>
    apiClient.get<CampaignsResponse>('/leads/campaigns/summary'),

  getReportsAnalytics: () =>
    apiClient.get<CrmReportsAnalytics>('/leads/reports/analytics'),

  getCrmConfig: () =>
    apiClient.get<CrmConfigSettings>('/leads/settings/config'),

  updateCrmConfig: (data: Partial<CrmConfigSettings>) =>
    apiClient.put<{ success: boolean; message: string; config: CrmConfigSettings }>('/leads/settings/config', data),

  convertToAdmission: (id: number | string, data: {
    fee_structure_id?: number
    concession_type_id?: number
    concession_amount?: number
    concession_percentage?: number
    concession_remarks?: string
    [key: string]: any
  }) =>
    apiClient.post<{
      success: boolean
      message: string
      student_id: number
      admission_number: string
      student_name: string
      invoice_number?: string | null
      concession_application_number?: string | null
    }>(`/leads/${id}/convert`, data),

  logCommunication: (id: number | string, data: { channel: string; content: string; subject?: string; recipient_name?: string; recipient_destination?: string }) =>
    apiClient.post<{ success: boolean; message: string; communication_id: number }>(`/leads/${id}/communications`, data),

  seedDemo: (confirm = true) =>
    apiClient.post<{ success: boolean; message: string; seeded_count: number }>('/leads/seed-demo', null, { params: { confirm } }),

  deleteLead: (id: number | string) =>
    apiClient.delete<{ success: boolean; message: string }>(`/leads/${id}`),
}

export interface TrainingStatusResponse {
  is_enabled: boolean
  reset_policy: string
  inactivity_timeout_minutes: number
  daily_reset_time: string
  dataset_version: string
  demo_profile?: 'mirror_live' | 'baseline' | 'clean_empty'
  institution_id: number
  institution_code: string
  record_counts: {
    leads: number
    students: number
    receipts: number
    follow_ups: number
    live_students?: number
    batches?: number
    fee_structures?: number
  }
  active_sessions_count: number
  active_sessions: Array<{
    id: number
    user_id: number
    started_at: string | null
    last_active_at: string | null
  }>
  last_reset: {
    timestamp: string
    status: string
    version: string
  } | null
}

export const trainingApi = {
  getStatus: () => apiClient.get<TrainingStatusResponse>('/training/status'),
  pingSession: () => apiClient.post<{ status: string; session_id: number; last_active_at: string }>('/training/session/ping'),
  exitSession: () => apiClient.post<{ status: string }>('/training/session/exit'),
  resetEnvironment: (data: {
    force?: boolean
    restore_baseline?: boolean
    dataset_version?: string
    demo_mode?: 'baseline' | 'clean_empty' | 'mirror_live'
  }) =>
    apiClient.post<{
      status: string
      dataset_version: string
      records_cleared: number
      records_seeded: number
      students_cloned?: number
      fallback_to_baseline?: boolean
      duration_ms: number
      timestamp: string
    }>('/training/reset', data),
  seedDataset: () => apiClient.post<{ status: string; details: any }>('/training/seed'),
  getResetLogs: (limit = 50) => apiClient.get<Array<any>>('/training/reset-logs', { params: { limit } }),
  updateConfig: (data: { is_enabled?: boolean; reset_policy?: string; inactivity_timeout_minutes?: number; daily_reset_time?: string }) =>
    apiClient.put<{ status: string; is_enabled: boolean; reset_policy: string; inactivity_timeout_minutes: number; daily_reset_time: string }>('/training/config', data),
}

export const navigationApi = {
  getConfig: (institutionId?: number) =>
    apiClient.get<NavigationConfigResponse>('/navigation/config', {
      params: institutionId ? { institution_id: institutionId } : {},
    }),

  updatePreferences: (
    payload: {
      navigation_mode?: string
      pinned_items?: string[]
      hidden_items?: string[]
      custom_groups?: Array<{ id?: string; name: string; items: string[] }>
      item_order?: string[]
    },
    institutionId?: number
  ) =>
    apiClient.put<NavigationConfigResponse>('/navigation/preferences', payload, {
      params: institutionId ? { institution_id: institutionId } : {},
    }),

  resetPreferences: (institutionId?: number) =>
    apiClient.post<NavigationConfigResponse>('/navigation/reset-preferences', null, {
      params: institutionId ? { institution_id: institutionId } : {},
    }),

  trackActivity: (
    payload: { module_key: string; route_path: string; label?: string },
    institutionId?: number
  ) =>
    apiClient.post<{ status: string; recorded: boolean }>('/navigation/track-activity', payload, {
      params: institutionId ? { institution_id: institutionId } : {},
    }),

  getSuggestions: (institutionId?: number) =>
    apiClient.get<{ suggestions: NavigationSuggestion[] }>('/navigation/suggestions', {
      params: institutionId ? { institution_id: institutionId } : {},
    }),

  dismissSuggestion: (suggestionId: string, institutionId?: number) =>
    apiClient.post<{ status: string; message: string }>(
      '/navigation/dismiss-suggestion',
      { suggestion_id: suggestionId },
      { params: institutionId ? { institution_id: institutionId } : {} }
    ),

  getRecent: (limit = 8, institutionId?: number) =>
    apiClient.get<{ recent_visits: RecentVisitItem[] }>('/navigation/recent', {
      params: { limit, ...(institutionId ? { institution_id: institutionId } : {}) },
    }),

  getAdminPolicy: (institutionId?: number) =>
    apiClient.get<{ policy: NavigationPolicy }>('/navigation/admin/policy', {
      params: institutionId ? { institution_id: institutionId } : {},
    }),

  updateAdminPolicy: (payload: Partial<NavigationPolicy> & { reason?: string }, institutionId?: number) =>
    apiClient.put<{ status: string; message: string; policy: NavigationPolicy }>(
      '/navigation/admin/policy',
      payload,
      { params: institutionId ? { institution_id: institutionId } : {} }
    ),

  resetAllUsers: (institutionId?: number) =>
    apiClient.post<{ status: string; message: string }>('/navigation/admin/reset-all-users', null, {
      params: institutionId ? { institution_id: institutionId } : {},
    }),
}

// ─── Safe Delete & Data Integrity Governance ─────────────────────────────────

export interface DeletionEligibilityReport {
  entity_type: string
  entity_id: number | string
  entity_name: string
  is_eligible: boolean
  block_category?: 'linked_records' | 'transaction_history' | 'configuration_dependency' | 'system_protected' | null
  block_reason?: string | null
  dependent_counts: Record<string, number>
  dependent_details: string[]
  can_deactivate: boolean
  can_archive: boolean
  recommended_action: 'delete' | 'deactivate' | 'archive' | 'reversal'
  reversal_guidance?: string | null
}

export const governanceApi = {
  checkSafeDelete: (entity_type: string, entity_id: number | string) =>
    apiClient.get<DeletionEligibilityReport>('/governance/safe-delete/check', {
      params: { entity_type, entity_id },
    }),

  executeSafeDelete: (entity_type: string, entity_id: number | string, reason?: string) =>
    apiClient.post<{ success: boolean; message: string; entity_type: string; entity_id: number | string }>(
      '/governance/safe-delete/execute',
      { entity_type, entity_id, reason }
    ),

  executeSafeDeactivate: (entity_type: string, entity_id: number | string, reason?: string) =>
    apiClient.post<{ success: boolean; message: string; entity_type: string; entity_id: number | string; is_active: boolean }>(
      '/governance/safe-delete/deactivate',
      { entity_type, entity_id, reason }
    ),

  executeSafeArchive: (entity_type: string, entity_id: number | string, reason?: string) =>
    apiClient.post<{ success: boolean; message: string; entity_type: string; entity_id: number | string; status: string }>(
      '/governance/safe-delete/archive',
      { entity_type, entity_id, reason }
    ),

  getSafeDeleteAuditLogs: (params?: { resource_type?: string; limit?: number }) =>
    apiClient.get<any[]>('/governance/safe-delete/audit-logs', { params }),
}

// ─── Homework & Assignment System (SSOT) ──────────────────────────────────────

export const homeworkApi = {
  getSettings: (params?: { institution_id?: number | string }) =>
    apiClient.get<HomeworkSettingsConfig>('/homework/settings', { params }),

  updateSettings: (payload: Partial<HomeworkSettingsConfig>, params?: { institution_id?: number | string }) =>
    apiClient.put<{ success: boolean; settings: HomeworkSettingsConfig }>('/homework/settings', payload, { params }),

  uploadFile: (
    file: File,
    context: 'assignment_attachment' | 'student_custom_attachment' | 'submission_file' | 'evaluation_attachment',
    options?: { assignment_id?: number; student_record_id?: number }
  ) => {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('context', context)
    if (options?.assignment_id) formData.append('assignment_id', String(options.assignment_id))
    if (options?.student_record_id) formData.append('student_record_id', String(options.student_record_id))
    return apiClient.post<HomeworkFileUploadResponse>('/homework/files/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },

  getDownloadUrl: (fileUrlOrId: string | number) => {
    const raw = String(fileUrlOrId || '')
    if (raw.startsWith('http://') || raw.startsWith('https://')) return raw
    if (raw.startsWith('/api/v1/')) return raw
    if (/^\d+$/.test(raw)) return `/api/v1/homework/files/${raw}/download`
    return raw
  },

  searchStudents: (params: {
    standard_id?: number | string
    division_id?: number | string
    academic_year_id?: number | string
    search?: string
  }) =>
    apiClient.get<{
      items: Array<{
        student_id: number
        student_name: string
        admission_number: string
        roll_number?: string | null
        division_id?: number | null
        division_name?: string | null
      }>
      total: number
    }>('/homework/students/search', { params }),

  previewRecipients: (payload: {
    academic_year_id: number
    standard_id: number
    division_id?: number | null
    subject_id?: number | null
    recipient_type: string
    recipient_batch_ids?: number[]
    selected_student_ids?: number[]
  }) =>
    apiClient.post<{ count: number; students: HomeworkRecipientPreviewStudent[] }>('/homework/recipients/preview', payload),

  listAssignments: (params?: {
    division_id?: number | string
    standard_id?: number | string
    subject_id?: number | string
    teacher_id?: number | string
    status?: string
    assignment_type?: string
    submission_method?: string
    is_template?: boolean
    search?: string
    page?: number
    limit?: number
  }) => apiClient.get<{ items: HomeworkAssignmentItem[]; total: number; page: number; limit: number }>('/homework/assignments', { params }),

  createAssignment: (payload: any) =>
    apiClient.post<{ success: boolean; message: string; id: number; assignment_code: string; status: string; original_recipient_count: number }>('/homework/assignments', payload),

  getAssignment: (id: number | string) =>
    apiClient.get<HomeworkAssignmentItem>(`/homework/assignments/${id}`),

  updateAssignment: (id: number | string, payload: any) =>
    apiClient.put<{ success: boolean; message: string }>(`/homework/assignments/${id}`, payload),

  deleteAssignment: (id: number | string) =>
    apiClient.delete<{ success: boolean; message: string }>(`/homework/assignments/${id}`),

  publishAssignment: (
    id: number | string,
    payload?: { selected_student_ids?: number[]; student_overrides?: StudentAssignmentOverride[] }
  ) => apiClient.post<{ success: boolean; message: string; id: number; status: string; original_recipient_count: number }>(`/homework/assignments/${id}/publish`, payload || {}),

  closeAssignment: (id: number | string) =>
    apiClient.post<{ success: boolean; message: string; status: string }>(`/homework/assignments/${id}/close`),

  reopenAssignment: (id: number | string, payload?: { new_due_date?: string; reason?: string }) =>
    apiClient.post<{ success: boolean; message: string; status: string; due_date: string }>(`/homework/assignments/${id}/reopen`, payload || {}),

  syncLateJoiners: (id: number | string, payload?: { student_ids?: number[]; reason?: string }) =>
    apiClient.post<{ assignment_id: number; original_recipient_count: number; added_count: number; added_student_ids: number[] }>(`/homework/assignments/${id}/sync-late-joiners`, payload || {}),

  getCheckingRegister: (assignmentId: number | string, params?: { search?: string; review_status?: string }) =>
    apiClient.get<{ assignment_id: number; students: CheckingRegisterStudent[]; total: number }>(`/homework/assignments/${assignmentId}/register`, { params }),

  checkRegister: (assignmentId: number | string, payload: { items: any[] }) =>
    apiClient.post<{ success: boolean; updated_count: number }>(`/homework/assignments/${assignmentId}/check`, payload),

  evaluateRecord: (
    recordId: number | string,
    payload: {
      review_status: string
      marks_obtained?: number | null
      teacher_remarks?: string
      teacher_feedback_attachments?: HomeworkAttachment[]
      correction_requested?: boolean
    }
  ) => apiClient.post<{ success: boolean; record_id: number; review_status: string; status: string; marks_obtained?: number | null }>(`/homework/records/${recordId}/evaluate`, payload),

  requestResubmission: (recordId: number | string, payload: { remarks: string; extended_due_date?: string }) =>
    apiClient.post<{ success: boolean; message: string; record_id: number }>(`/homework/records/${recordId}/resubmit`, payload),

  extendDueDate: (recordId: number | string, payload: { new_due_date: string; reason?: string }) =>
    apiClient.post<{ success: boolean; message: string; new_due_date: string }>(`/homework/records/${recordId}/extend`, payload),

  exemptStudent: (recordId: number | string, payload: { reason: string }) =>
    apiClient.post<{ success: boolean; message: string; record_id: number }>(`/homework/records/${recordId}/exempt`, payload),

  getMyHomework: (params?: { student_id?: number | string; status?: string }) =>
    apiClient.get<{ student_id: number; items: StudentPortalHomeworkItem[]; total: number }>('/homework/student/my-homework', { params }),

  markViewed: (recordId: number | string) =>
    apiClient.post<{ success: boolean; record_id: number; status: string; viewed_at?: string | null }>(`/homework/student/${recordId}/view`),

  submitHomework: (recordId: number | string, payload: { submission_text?: string; submission_files?: any[] }) =>
    apiClient.post<{ success: boolean; message: string; record_id: number; submission_status: string; submission_version?: number }>(`/homework/student/${recordId}/submit`, payload),

  getTeacherDashboard: (params?: { teacher_id?: number | string }) =>
    apiClient.get<TeacherHomeworkDashboard>('/homework/dashboards/teacher', { params }),

  getStudentDashboard: (params?: { student_id?: number | string }) =>
    apiClient.get<StudentHomeworkDashboard>('/homework/dashboards/student', { params }),

  getMyNotifications: (params?: { unread_only?: boolean }) =>
    apiClient.get<{ items: HomeworkNotificationItem[]; unread_count: number }>('/homework/notifications/my', { params }),

  markNotificationRead: (logId: number | string) =>
    apiClient.post<{ success: boolean; id: number; is_read: boolean }>(`/homework/notifications/${logId}/read`),

  runReminders: (params?: { institution_id?: number | string }) =>
    apiClient.post<{ success: boolean; student_reminders_sent: number; teacher_reminders_sent: number }>('/homework/reminders/run', undefined, { params }),

  getStudentActivityRegister: (studentId: number | string, params?: { activity_type?: string }) =>
    apiClient.get<{ student_id: number; activities: AcademicActivityRegisterItem[]; items?: AcademicActivityRegisterItem[]; total: number }>(`/homework/reports/activity-register/${studentId}`, { params }),

  getDailyRegisterReport: (params?: { target_date?: string; division_id?: number | string; standard_id?: number | string }) =>
    apiClient.get<DailyHomeworkRegisterReport>('/homework/reports/daily-register', { params }),

  getBatchReport: (assignmentId: number | string) =>
    apiClient.get<BatchHomeworkReport>(`/homework/reports/batch/${assignmentId}`),

  getInstituteAnalytics: (params?: { standard_id?: number | string; division_id?: number | string; subject_id?: number | string }) =>
    apiClient.get<InstituteHomeworkAnalytics>('/homework/reports/analytics', { params }),

  listTemplates: (params?: { standard_id?: number | string; subject_id?: number | string }) =>
    apiClient.get<{ templates: any[] }>('/homework/templates', { params }),
}

// ─── Unified Planning & Activities Workspace ─────────────────────────────────

export const planningApi = {
  listActivities: (params: {
    start: string
    end: string
    include_sources?: boolean
    include_cancelled?: boolean
    institution_id?: number
  }) => apiClient.get<{ items: PlanningItem[]; timezone: string }>('/planning/activities', { params }),

  getActivity: (id: number | string) =>
    apiClient.get<{ item: PlanningItem }>(`/planning/activities/${id}`),

  createActivity: (payload: PlanningPayload) =>
    apiClient.post<{ item: PlanningItem }>('/planning/activities', payload),

  updateActivity: (
    id: number | string,
    payload: Partial<PlanningPayload> & { expected_version: number }
  ) => apiClient.put<{ item: PlanningItem }>(`/planning/activities/${id}`, payload),

  transitionActivity: (
    id: number | string,
    payload: { status: PlanningItem['status']; expected_version: number }
  ) => apiClient.patch<{ id: number; status: PlanningItem['status']; version: number }>(
    `/planning/activities/${id}/status`,
    payload
  ),

  cancelActivity: (id: number | string) =>
    apiClient.delete<{ id: number; status: PlanningItem['status']; version?: number }>(
      `/planning/activities/${id}`
    ),

  cancelOccurrence: (id: number | string, occurrence_date: string) =>
    apiClient.post<{ activity_id: number; occurrence_date: string }>(
      `/planning/activities/${id}/exceptions`,
      null,
      { params: { occurrence_date } }
    ),

  rescheduleOccurrence: (
    id: number | string,
    payload: {
      occurrence_date: string
      rescheduled_start_at: string
      rescheduled_end_at?: string
    }
  ) =>
    apiClient.post<{
      activity_id: number
      occurrence_date: string
      rescheduled_start_at: string
      rescheduled_end_at?: string
    }>(`/planning/activities/${id}/exceptions`, payload),

  deleteOccurrenceException: (id: number | string, occurrence_date: string) =>
    apiClient.delete<{
      activity_id: number
      occurrence_date: string
      restored: boolean
    }>(`/planning/activities/${id}/exceptions`, { params: { occurrence_date } }),

  getAssignees: () =>
    apiClient.get<{
      users: Array<{ id: number; name: string; role: string }>
      departments: string[]
    }>('/planning/assignees'),

  getHistory: (id: number | string) =>
    apiClient.get<{ items: PlanningHistoryItem[] }>(`/planning/activities/${id}/history`),

  uploadAttachment: (id: number | string, file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    return apiClient.post<{
      id: number
      filename: string
      mime_type: string
      file_size_bytes: number
    }>(`/planning/activities/${id}/attachments`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },

  deleteAttachment: (id: number | string) =>
    apiClient.delete<{ id: number; deleted: boolean; version: number }>(`/planning/attachments/${id}`),

  downloadAttachment: (id: number | string) =>
    apiClient.get(`/planning/attachments/${id}/download`, { responseType: 'blob' }),

  getTasksSummary: (institutionId?: number) =>
    apiClient.get<{
      total_tasks: number
      todo: number
      in_progress: number
      completed: number
      urgent: number
      overdue: number
    }>('/planning/tasks/summary', { params: { institution_id: institutionId } }),

  syncOverdueFeeTasks: (institutionId?: number, academicYearId?: number) =>
    apiClient.post<{
      overdue_invoices_scanned: number
      tasks_created: number
      tasks_already_active: number
    }>('/planning/tasks/sync-fee-overdue', null, {
      params: { institution_id: institutionId, academic_year_id: academicYearId },
    }),

  syncAllTasks: (institutionId?: number, academicYearId?: number) =>
    apiClient.post<{
      total_created: number
      total_already_active: number
      fees: { overdue_invoices_scanned: number; tasks_created: number; tasks_already_active: number }
      homework: { assignments_scanned: number; tasks_created: number; tasks_already_active: number }
      timetable: { unassigned_slots_scanned: number; unavailable_teachers_count: number; tasks_created: number; tasks_already_active: number }
      truancy: { chronic_absentees_detected: number; tasks_created: number; tasks_already_active: number }
    }>('/planning/tasks/sync-all', null, {
      params: { institution_id: institutionId, academic_year_id: academicYearId },
    }),
}

export const reportIntelligenceApi = {
  getDefinitions: () =>
    apiClient.get<{ total: number; items: CalculationDefinitionItem[] }>('/reports/intelligence/definitions'),

  getMetrics: (reportId: string, params?: Record<string, any>) =>
    apiClient.get<ReportIntelligencePayload>(`/reports/intelligence/metrics/${reportId}`, { params }),

  getThresholds: () =>
    apiClient.get<{ institution_id: number; thresholds: Record<string, number> }>('/reports/intelligence/thresholds'),

  updateThresholds: (payload: Record<string, number>) =>
    apiClient.put<{ message: string; thresholds: Record<string, number> }>('/reports/intelligence/thresholds', payload),
}

// ─── Help & About Centre API ──────────────────────────────────────────────────

export const helpApi = {
  getCategories: (includeInactive = false) =>
    apiClient.get<{ items: HelpCategory[] }>('/help/categories', {
      params: includeInactive ? { include_inactive: true } : undefined,
    }),

  upsertCategory: (payload: {
    slug: string
    name: string
    section: string
    description?: string | null
    icon?: string | null
    sort_order?: number
    is_active?: boolean
  }) => apiClient.post<HelpCategory>('/help/categories', payload),

  getArticles: (params?: {
    section?: string
    category_slug?: string
    module_key?: string
    include_unpublished?: boolean
  }) => apiClient.get<{ items: HelpArticleSummary[]; total: number }>('/help/articles', { params }),

  getArticle: (slug: string, includeUnpublished = false) =>
    apiClient.get<HelpArticleDetail>(`/help/articles/${encodeURIComponent(slug)}`, {
      params: includeUnpublished ? { include_unpublished: true } : undefined,
    }),

  createArticle: (payload: {
    slug: string
    category_id?: number | null
    category_slug?: string | null
    section: string
    module_key?: string | null
    title: string
    summary?: string | null
    content_markdown: string
    tags?: string[]
    required_permissions?: string[]
    related_routes?: string[]
    related_slugs?: string[]
    doc_version?: string
    status?: string
    approval_status?: string
    sort_order?: number
    change_note?: string
  }) => apiClient.post<HelpArticleDetail>('/help/articles', payload),

  updateArticle: (
    articleId: number,
    payload: Partial<{
      category_id: number | null
      category_slug: string | null
      module_key: string | null
      title: string
      summary: string | null
      content_markdown: string
      tags: string[]
      required_permissions: string[]
      related_routes: string[]
      related_slugs: string[]
      doc_version: string
      status: string
      approval_status: string
      sort_order: number
      change_note: string
    }>,
  ) => apiClient.put<HelpArticleDetail>(`/help/articles/${articleId}`, payload),

  publishArticle: (articleId: number, publish: boolean, approve?: boolean) =>
    apiClient.patch<HelpArticleDetail>(`/help/articles/${articleId}/publish`, {
      publish,
      ...(approve !== undefined ? { approve } : {}),
    }),

  getRevisions: (articleId: number) =>
    apiClient.get<{ items: HelpArticleRevision[] }>(`/help/articles/${articleId}/revisions`),

  search: (
    q: string,
    params?: { section?: string; category_slug?: string; include_unpublished?: boolean },
  ) => apiClient.get<HelpSearchResponse>('/help/search', { params: { q, ...params } }),

  contextual: (params: { route?: string; module_key?: string }) =>
    apiClient.get<ContextualHelpResolution>('/help/contextual', { params }),

  getProductInfo: () => apiClient.get<HelpProductAndVersionResponse>('/help/product-info'),

  updateProductInfo: (payload: Record<string, string | null | undefined>) =>
    apiClient.put<HelpProductAndVersionResponse>('/help/product-info', payload),

  getSystemInfo: (params?: { frontend_version?: string; frontend_build?: string }) =>
    apiClient.get<HelpSystemInfoResponse>('/help/system-info', { params }),

  getLanAccess: () => apiClient.get<HelpLanAccessResponse>('/help/lan-access'),

  downloadLanCaCert: () =>
    apiClient.get<Blob>('/help/lan-ca-cert', { responseType: 'blob' }),

  getSupportRequests: (params?: { status?: string; request_type?: string }) =>
    apiClient.get<{ items: SupportRequestItem[]; total: number }>('/help/support-requests', { params }),

  createSupportRequest: (payload: {
    request_type: string
    category: string
    priority: string
    subject: string
    description: string
    module_key?: string | null
    page_route?: string | null
    error_reference_id?: string | null
    contact_email?: string | null
    contact_phone?: string | null
  }) => apiClient.post<SupportRequestItem>('/help/support-requests', payload),

  getSupportRequest: (requestId: number) =>
    apiClient.get<SupportRequestItem>(`/help/support-requests/${requestId}`),

  addSupportComment: (requestId: number, message: string, isInternalNote = false) =>
    apiClient.post<SupportRequestItem>(`/help/support-requests/${requestId}/comments`, {
      message,
      is_internal_note: isInternalNote,
    }),

  updateSupportStatus: (
    requestId: number,
    payload: {
      status?: string
      resolution_notes?: string
      assigned_to_id?: number | null
      priority?: string
    },
  ) => apiClient.patch<SupportRequestItem>(`/help/support-requests/${requestId}/status`, payload),
}

// ─── PrathamOne EduBoard (Digital Classroom Engine) ──────────────────────────

export const eduboardApi = {
  getContext: (academicYearId?: number) =>
    apiClient.get<EduBoardContextResponse>('/eduboard/context', {
      params: academicYearId ? { academic_year_id: academicYearId } : undefined,
    }),

  getSettings: () => apiClient.get<EduBoardSettingsConfig>('/eduboard/settings'),

  updateSettings: (payload: Partial<EduBoardSettingsConfig>) =>
    apiClient.put<EduBoardSettingsConfig>('/eduboard/settings', payload),

  getPreferences: () => apiClient.get<EduBoardPreferencesResponse>('/eduboard/preferences'),

  updatePreferences: (payload: Partial<EduBoardDisplayPrefsValues>) =>
    apiClient.put<EduBoardPreferencesResponse>('/eduboard/preferences', payload),

  resetPreferences: () => apiClient.delete<EduBoardPreferencesResponse>('/eduboard/preferences'),

  listBoards: (params?: {
    academic_year_id?: number
    division_id?: number
    subject_id?: number
    teaching_session_id?: number
    status?: string
    is_template?: boolean
    search?: string
  }) => apiClient.get<{ items: EduBoardSummaryItem[]; total: number }>('/eduboard/boards', { params }),

  createBoard: (payload: {
    title: string
    topic?: string
    academic_year_id?: number | null
    standard_id?: number | null
    division_id?: number | null
    subject_id?: number | null
    subject_mapping_id?: number | null
    teaching_session_id?: number | null
    timetable_entry_id?: number | null
    teacher_user_id?: number | null
    board_mode_default?: string
    is_template?: boolean
    template_category?: string
    collaboration_enabled?: boolean
    from_template_id?: number | null
  }) => apiClient.post<EduBoardDetailItem>('/eduboard/boards', payload),

  getBoard: (boardId: number) => apiClient.get<EduBoardDetailItem>(`/eduboard/boards/${boardId}`),

  syncBoard: (
    boardId: number,
    payload: {
      title?: string
      topic?: string
      board_mode_default?: string
      is_template?: boolean
      template_category?: string | null
      collaboration_enabled?: boolean
      expected_revision_no?: number
      force_overwrite?: boolean
      save_type?: 'autosave' | 'manual'
      note?: string
      replace_pages?: boolean
      client_id?: string
      popout_token?: string
      pages?: Array<{
        page_uid: string
        page_order: number
        title: string
        mode: string
        background_style: string
        source_attachment_id?: number | null
        source_page_number?: number | null
        scene_json: unknown
        version?: number
      }>
    },
  ) => apiClient.put<EduBoardDetailItem>(`/eduboard/boards/${boardId}/sync`, payload),

  publishBoard: (boardId: number) =>
    apiClient.post<{ board: EduBoardDetailItem; notified_students: number }>(
      `/eduboard/boards/${boardId}/publish`,
    ),

  updateStatus: (boardId: number, newStatus: string) =>
    apiClient.post<EduBoardSummaryItem>(`/eduboard/boards/${boardId}/status`, null, {
      params: { new_status: newStatus },
    }),

  deleteBoard: (boardId: number) =>
    apiClient.delete<{ success: boolean; deleted_id: number }>(`/eduboard/boards/${boardId}`),

  getRevisions: (boardId: number) =>
    apiClient.get<{ board_id: number; latest_revision_no: number; items: EduBoardRevisionItem[] }>(
      `/eduboard/boards/${boardId}/revisions`,
    ),

  restoreRevision: (boardId: number, revisionId: number) =>
    apiClient.post<EduBoardDetailItem>(`/eduboard/boards/${boardId}/revisions/${revisionId}/restore`),

  uploadAttachment: (
    boardId: number,
    file: File,
    options?: { attachment_role?: string; create_slides?: boolean },
  ) => {
    const fd = new FormData()
    fd.append('file', file)
    fd.append('attachment_role', options?.attachment_role || 'source_document')
    fd.append('create_slides', String(options?.create_slides ?? true))
    return apiClient.post<{
      id: number
      attachment_role: string
      original_filename: string
      mime_type: string
      extension: string
      file_size_bytes: number
      page_count?: number | null
      sha256_checksum: string
      created_pages_count: number
    }>(`/eduboard/boards/${boardId}/attachments`, fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },

  uploadRecording: (
    boardId: number,
    blob: Blob,
    options?: { filename?: string; title?: string; publish_to_study_materials?: boolean },
  ) => {
    const fd = new FormData()
    const fname = options?.filename || `lecture_rec_${boardId}_${Date.now()}.webm`
    fd.append('file', blob, fname)
    if (options?.title) {
      fd.append('title', options.title)
    }
    fd.append('publish_to_study_materials', String(options?.publish_to_study_materials ?? true))
    return apiClient.post<{
      attachment: {
        id: number
        board_id: number
        original_filename: string
        file_size_bytes: number
        mime_type: string
        download_url: string
      }
      study_material?: {
        id: number
        title: string
        file_type: string
      } | null
      message: string
    }>(`/eduboard/boards/${boardId}/recording`, fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },

  fetchAttachmentBlob: (attachmentId: number) =>
    apiClient.get<Blob>(`/eduboard/attachments/${attachmentId}/download`, { responseType: 'blob' }),

  fetchRenderedPdfPageBlob: (attachmentId: number, pageNumber: number) =>
    apiClient.get<Blob>(`/eduboard/attachments/${attachmentId}/pages/${pageNumber}/render`, {
      responseType: 'blob',
    }),

  exportBoardPdfBlob: (boardId: number) =>
    apiClient.get<Blob>(`/eduboard/boards/${boardId}/export-pdf`, { responseType: 'blob' }),

  listStudentBoards: (studentId?: number) =>
    apiClient.get<{ items: EduBoardSummaryItem[]; total: number }>('/eduboard/student/boards', {
      params: studentId ? { student_id: studentId } : undefined,
    }),

  getStudentBoardDetail: (boardId: number, studentId?: number) =>
    apiClient.get<EduBoardDetailItem>(`/eduboard/student/boards/${boardId}`, {
      params: studentId ? { student_id: studentId } : undefined,
    }),

  getReportsSummary: (academicYearId?: number) =>
    apiClient.get<EduBoardReportsSummary>('/eduboard/reports/summary', {
      params: academicYearId ? { academic_year_id: academicYearId } : undefined,
    }),

  createPopoutSession: (
    boardId: number,
    payload: {
      launch_mode: EduBoardPopoutMode
      surface?: EduBoardBackgroundStyle
      compact_tools?: boolean
      show_branding?: boolean
      hide_toolbar?: boolean
    },
  ) => apiClient.post<EduBoardPopoutLaunchResponse>(`/eduboard/boards/${boardId}/popout-session`, payload),

  resolvePopoutSession: (launch: string) =>
    apiClient.get<EduBoardPopoutResolveResponse>('/eduboard/popout/resolve', {
      params: { launch },
    }),

  getWsTicket: (boardId: number) =>
    apiClient.post<{ ws_token: string; expires_in_seconds: number; mode: EduBoardPopoutMode }>(
      `/eduboard/boards/${boardId}/ws-ticket`,
    ),
}

export const chatApi = {
  getRooms: () => apiClient.get<ChatRoomItem[]>('/chat/rooms'),
  createRoom: (payload: CreateChatRoomPayload) => apiClient.post<ChatRoomItem>('/chat/rooms', payload),
  getDirectDirectory: (q?: string) =>
    apiClient.get<DirectChatUserItem[]>('/chat/direct-directory', { params: q ? { q } : {} }),
  getOrCreateDirectRoom: (targetUserId: number) =>
    apiClient.post<ChatRoomItem>('/chat/direct', { target_user_id: targetUserId }),
  getMessages: (roomId: number, limit = 50, beforeId?: number) =>
    apiClient.get<ChatMessageItem[]>(`/chat/rooms/${roomId}/messages`, {
      params: { limit, before_id: beforeId },
    }),
  sendMessage: (roomId: number, payload: SendChatMessagePayload) =>
    apiClient.post<ChatMessageItem>(`/chat/rooms/${roomId}/messages`, payload),
  resolveDoubt: (messageId: number) =>
    apiClient.post<{ id: number; is_doubt_resolved: boolean; resolved_at: string }>(
      `/chat/messages/${messageId}/resolve`,
    ),
  getCurfewStatus: (roomId: number) =>
    apiClient.get<{
      room_id: number
      is_curfew_enabled: boolean
      curfew_start_time: string
      curfew_end_time: string
      is_curfew_active: boolean
    }>(`/chat/rooms/${roomId}/curfew-status`),
  getMentionableEntities: (roomId: number, q: string, limit = 8) =>
    apiClient.get<MentionableEntityItem[]>('/chat/mentionable-entities', {
      params: { room_id: roomId, q, limit },
    }),
  exportTranscriptPdf: (roomId: number) =>
    apiClient.get<Blob>(`/chat/rooms/${roomId}/export-pdf`, {
      responseType: 'blob',
    }),
}

export const catalogueApi = {
  getOverview: (params?: { institution_id?: number | string; academic_year_id?: number | string }) =>
    apiClient.get<CatalogueOverviewResponse>('/catalogue/overview', { params }),
}

export interface ExpenseItem {
  id: number
  expense_number: string
  expense_date: string
  title: string
  description?: string
  amount: number
  category_id: number
  category_name: string
  payment_mode: string
  paid_to_vendor: string
  vendor_contact?: string
  invoice_reference?: string
  attachment_url?: string
  attachment_name?: string
  status: string
  is_recurring: boolean
  recurring_frequency?: string
  recorded_by_name?: string
  created_at: string
}

export interface ExpenseCategoryItem {
  id: number
  name: string
  code: string
  description?: string
  is_active: boolean
}

export interface ExpenseOverviewData {
  today_expenses: number
  today_count: number
  this_month_expenses: number
  month_count: number
  pending_approval_amount: number
  pending_approval_count: number
  total_transactions: number
  categories_breakdown: Array<{
    category: string
    amount: number
    count: number
    percentage: number
  }>
}

export interface DailyCashRegisterData {
  id: number
  cash_register_id: number
  register_name: string
  register_date: string
  status: string
  business_day_start_time: string
  opening_balance: number
  opening_notes?: string
  opening_adjusted: boolean
  cash_inflows_fees: number
  cash_inflows_other: number
  cash_inflows_bank_withdrawal: number
  cash_inflows_transfers: number
  total_cash_inflows: number
  cash_outflows_expenses: number
  cash_outflows_refunds: number
  cash_outflows_bank_deposit: number
  cash_outflows_transfers: number
  total_cash_outflows: number
  expected_closing_balance: number
  physical_closing_balance: number
  difference_amount: number
  difference_type: string
  difference_reason?: string
  denominations: Record<string, number>
  is_locked: boolean
  closed_at?: string
  verified_at?: string
}

export interface DailyCashBookEntry {
  timestamp: string
  type: string
  category: string
  reference: string
  description: string
  inflow: number
  outflow: number
  running_balance: number
}

export interface DailyCashBookData {
  register_date: string
  cash_register_id: number
  opening_balance: number
  total_inflows: number
  total_outflows: number
  expected_closing: number
  physical_closing: number
  difference: number
  status: string
  is_locked: boolean
  entries_count: number
  entries: DailyCashBookEntry[]
}

export interface BudgetPlanItem {
  id: number
  institution_id: number
  branch_id?: number | null
  academic_year_id?: number | null
  fiscal_year_label: string
  name: string
  plan_type: string
  granularity: string
  start_date: string
  end_date: string
  version_number: number
  parent_plan_id?: number | null
  status: 'draft' | 'submitted' | 'approved' | 'locked' | 'superseded'
  enforcement_mode: 'advisory' | 'soft_warn' | 'hard_limit'
  notes?: string | null
  planned_inflow: number
  planned_outflow: number
  planned_net_surplus: number
  line_count: number
  approved_at?: string | null
  locked_at?: string | null
  created_at?: string | null
}

export interface BudgetLineVariance {
  id: number
  period_start: string
  period_end: string
  period_label: string
  line_direction: 'inflow_target' | 'outflow_cap'
  source_domain: string
  expense_category_id?: number | null
  fee_category_id?: number | null
  line_label: string
  planned_amount: number
  actual_amount: number
  pending_amount: number
  variance_amount: number
  utilization_pct: number
  warning_threshold_pct: number
  status: string
  notes?: string | null
}

export interface BudgetVarianceResponse {
  plan: {
    id: number
    name: string
    fiscal_year_label: string
    plan_type: string
    granularity: string
    version_number: number
    status: string
    enforcement_mode: string
    start_date: string
    end_date: string
  }
  summary: {
    revenue_budget: number
    revenue_actual: number
    revenue_realization_pct: number
    cost_budget: number
    cost_actual: number
    cost_pending: number
    cost_utilization_pct: number
    net_margin_budget: number
    net_margin_actual: number
  }
  period_summary: Array<{
    period_start: string
    period_label: string
    revenue_budget: number
    revenue_actual: number
    cost_budget: number
    cost_actual: number
    cost_pending: number
    net_budget: number
    net_actual: number
  }>
  lines: BudgetLineVariance[]
}

export interface ForecastScenarioItem {
  id: number
  institution_id: number
  academic_year_id?: number | null
  linked_budget_plan_id?: number | null
  name: string
  scenario_type: 'baseline' | 'conservative' | 'optimistic' | 'what_if'
  horizon_months: number
  opening_bank_balance: number
  opening_cash_override?: number | null
  assumptions: Record<string, number>
  is_default: boolean
  created_at?: string | null
}

export interface ForecastProjectionRow {
  period_start: string
  period_end: string
  period_label: string
  projected_fee_collections: number
  projected_pipeline_admissions: number
  projected_concessions: number
  projected_refunds: number
  projected_total_inflows: number
  projected_faculty_payroll: number
  projected_staff_payroll: number
  projected_recurring_opex: number
  projected_variable_opex: number
  projected_total_outflows: number
  projected_net_cashflow: number
  projected_ending_liquidity: number
  confidence_low: number
  confidence_high: number
}

export interface ForecastResponse {
  scenario: {
    id?: number | null
    name: string
    scenario_type: string
    horizon_months: number
    assumptions: Record<string, number>
  }
  run_batch_id: string
  summary: {
    starting_cash_register: number
    opening_bank_balance: number
    starting_liquidity: number
    total_projected_inflows: number
    total_projected_outflows: number
    net_projected_surplus: number
    ending_liquidity: number
    trough_month?: string | null
    trough_liquidity: number
    runway_months?: number | null
    runway_status: string
  }
  drivers_context: Record<string, number>
  projections: ForecastProjectionRow[]
}

export const financeApi = {
  getExpenses: (params?: {
    search?: string
    category_id?: number
    payment_mode?: string
    status?: string
    date_from?: string
    date_to?: string
    skip?: number
    limit?: number
    institution_id?: number
  }) =>
    apiClient.get<{ total: number; items: ExpenseItem[]; skip: number; limit: number }>('/finance/expenses', {
      params,
    }),

  getExpenseOverview: (institution_id = 1) =>
    apiClient.get<ExpenseOverviewData>('/finance/expenses/overview', { params: { institution_id } }),

  getExpenseCategories: (institution_id = 1) =>
    apiClient.get<ExpenseCategoryItem[]>('/finance/expenses/categories', { params: { institution_id } }),

  createExpense: (
    payload: {
      category_id: number
      title: string
      amount: number
      expense_date?: string
      payment_mode?: string
      paid_to_vendor: string
      vendor_contact?: string
      invoice_reference?: string
      description?: string
      attachment_url?: string
      attachment_name?: string
      status?: string
      is_recurring?: boolean
      recurring_frequency?: string
      notes?: string
      budget_override_reason?: string
    },
    institution_id = 1,
  ) =>
    apiClient.post<{
      message: string
      id: number
      expense_number: string
      budget_alert?: {
        has_budget: boolean
        alert_level: string
        enforcement_mode?: string
        message?: string | null
        utilization_pct?: number
      }
    }>('/finance/expenses', payload, {
      params: { institution_id },
    }),

  updateExpense: (id: number, payload: Partial<ExpenseItem> & { budget_override_reason?: string }) =>
    apiClient.put<{
      message: string
      id: number
      budget_alert?: { has_budget: boolean; alert_level: string; message?: string | null }
    }>(`/finance/expenses/${id}`, payload),

  deleteExpense: (id: number) => apiClient.delete<{ message: string }>(`/finance/expenses/${id}`),

  approveExpense: (id: number, budget_override_reason?: string) =>
    apiClient.post<{
      message: string
      id: number
      status: string
      budget_alert?: { has_budget: boolean; alert_level: string; message?: string | null }
    }>(`/finance/expenses/${id}/approve`, budget_override_reason ? { budget_override_reason } : undefined),

  payExpense: (id: number) =>
    apiClient.post<{ message: string; id: number; status: string }>(`/finance/expenses/${id}/pay`),

  getCurrentCashRegister: (params?: { institution_id?: number; target_date?: string; register_id?: number }) =>
    apiClient.get<DailyCashRegisterData>('/finance/cash-register/current', { params }),

  submitDailyClosing: (payload: {
    daily_register_id: number
    denominations: Record<string, number>
    difference_reason?: string
  }) =>
    apiClient.post<{
      message: string
      daily_register_id: number
      status: string
      expected_closing: number
      physical_closing: number
      difference: number
      difference_type: string
    }>('/finance/cash-register/close', payload),

  verifyDailyClosing: (daily_register_id: number) =>
    apiClient.post<{ message: string; daily_register_id: number; status: string; is_locked: boolean }>(
      '/finance/cash-register/verify',
      { daily_register_id },
    ),

  reopenDailyClosing: (daily_register_id: number, reason: string) =>
    apiClient.post<{ message: string; daily_register_id: number; status: string; is_locked: boolean }>(
      '/finance/cash-register/reopen',
      { daily_register_id, reason },
    ),

  getCashRegisterHistory: (institution_id = 1, limit = 30) =>
    apiClient.get<any[]>('/finance/cash-register/history', { params: { institution_id, limit } }),

  getDailyCashBook: (params?: { institution_id?: number; target_date?: string; register_id?: number }) =>
    apiClient.get<DailyCashBookData>('/finance/cash-register/cashbook', { params }),

  createCashTransaction: (
    payload: {
      cash_register_id?: number
      transaction_date?: string
      transaction_type: string
      amount: number
      reference_number?: string
      description?: string
      destination_or_source?: string
    },
    institution_id = 1,
  ) =>
    apiClient.post<{ message: string; id: number }>('/finance/cash-transactions', payload, {
      params: { institution_id },
    }),

  // Budgeting & Forecasting (FP&A)
  getBudgetOverview: (institution_id = 1) =>
    apiClient.get<{
      active_plan: BudgetVarianceResponse['plan'] | null
      budget_summary: BudgetVarianceResponse['summary'] | null
      forecast_summary: ForecastResponse['summary']
      plan_count: number
    }>('/finance/budgets/overview', { params: { institution_id } }),

  listBudgets: (institution_id = 1) =>
    apiClient.get<BudgetPlanItem[]>('/finance/budgets', { params: { institution_id } }),

  createBudget: (
    payload: {
      name: string
      fiscal_year_label?: string
      academic_year_id?: number
      plan_type?: string
      granularity?: string
      start_date?: string
      end_date?: string
      enforcement_mode?: string
      seed_default_lines?: boolean
      notes?: string
    },
    institution_id = 1,
  ) =>
    apiClient.post<{ message: string; id: number; name: string; status: string; version_number: number }>(
      '/finance/budgets',
      payload,
      { params: { institution_id } },
    ),

  getBudgetVariance: (planId: number, institution_id = 1) =>
    apiClient.get<BudgetVarianceResponse>(`/finance/budgets/${planId}/variance`, {
      params: { institution_id },
    }),

  upsertBudgetLines: (
    planId: number,
    lines: Array<{
      id?: number
      period_start?: string
      period_end?: string
      period_label?: string
      line_direction: string
      source_domain: string
      expense_category_id?: number | null
      fee_category_id?: number | null
      line_label?: string
      planned_amount: number
      warning_threshold_pct?: number
      notes?: string | null
    }>,
    institution_id = 1,
  ) =>
    apiClient.put<{ message: string; id: number; status: string }>(
      `/finance/budgets/${planId}/lines`,
      { lines },
      { params: { institution_id } },
    ),

  transitionBudget: (
    planId: number,
    action: 'submit' | 'approve' | 'lock' | 'revise',
    notes?: string,
    institution_id = 1,
  ) =>
    apiClient.post<{ message: string; id: number; status: string; version_number: number }>(
      `/finance/budgets/${planId}/${action}`,
      notes ? { notes } : {},
      { params: { institution_id } },
    ),

  getForecastOverview: (params?: { institution_id?: number; horizon_months?: number; opening_bank_balance?: number }) =>
    apiClient.get<ForecastResponse>('/finance/forecasts/overview', { params }),

  listForecastScenarios: (institution_id = 1) =>
    apiClient.get<ForecastScenarioItem[]>('/finance/forecasts/scenarios', { params: { institution_id } }),

  createForecastScenario: (
    payload: {
      name: string
      scenario_type?: string
      academic_year_id?: number
      linked_budget_plan_id?: number
      horizon_months?: number
      opening_bank_balance?: number
      opening_cash_override?: number
      assumptions?: Record<string, number>
      is_default?: boolean
    },
    institution_id = 1,
  ) =>
    apiClient.post<{ message: string; id: number; name: string; scenario_type: string }>(
      '/finance/forecasts/scenarios',
      payload,
      { params: { institution_id } },
    ),

  computeForecastScenario: (
    scenarioId: number,
    payload?: {
      horizon_months?: number
      opening_bank_balance?: number
      overrides?: Record<string, number>
      persist_snapshot?: boolean
    },
    institution_id = 1,
  ) =>
    apiClient.post<ForecastResponse>(
      `/finance/forecasts/scenarios/${scenarioId}/compute`,
      payload || { persist_snapshot: true },
      { params: { institution_id } },
    ),

  simulateForecast: (
    payload: {
      horizon_months?: number
      opening_bank_balance?: number
      overrides?: Record<string, number>
    },
    institution_id = 1,
  ) =>
    apiClient.post<ForecastResponse>('/finance/forecasts/simulate', payload, {
      params: { institution_id },
    }),
}

export interface EduBackupInspectResponse {
  is_v3: boolean
  legacy_format: boolean
  format_version: string
  app_version?: string | null
  alembic_head?: string | null
  created_at?: string | null
  database?: string | null
  label?: string | null
  license_hint?: string | null
  email_hint?: string | null
  available_slots: string[]
  auto_unlock_available: boolean
  hmac_verified: boolean
  can_restore: boolean
  version_status: 'equal' | 'upgrade_required' | 'migrate_forward'
  requires_alembic_upgrade: boolean
  backup_version: string
  running_version: string
  message: string
  filename?: string
  source?: string
  size_bytes?: number
}

export const backupApi = {
  list: (refresh = false) => apiClient.get<{ backups: any[] }>('/backup/list', { params: { refresh } }),
  create: (payload: { label?: string; backup_format?: 'edu' | 'edu_v3'; notes?: string }, institution_id = 1) =>
    apiClient.post('/backup/create', { backup_format: 'edu', ...payload }, { params: { institution_id } }),
  inspect: (formData: FormData) =>
    apiClient.post<EduBackupInspectResponse>('/backup/inspect', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),
  requestEmailOtp: (email: string) =>
    apiClient.post<{ ok: boolean; challenge_id: string; message?: string }>('/backup/email-otp/request', { email }),
  verifyEmailOtp: (payload: { challenge_id: string; code: string; email?: string }) =>
    apiClient.post<{ ok: boolean; registered_email: string; email_unlock_token: string; message?: string }>(
      '/backup/email-otp/verify',
      payload,
    ),
  restore: (formData: FormData) =>
    apiClient.post('/backup/restore', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),
  downloadUrl: (filename: string, source = 'backups') =>
    `/api/v1/backup/${encodeURIComponent(filename)}/download?source=${encodeURIComponent(source)}`,
}

export type { EduBoardPageItem }

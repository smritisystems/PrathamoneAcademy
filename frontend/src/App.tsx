/**
 * @file        App.tsx
 * @project     PrathamOne Academy Coaching Institute Management System
 * @module      frontend.app
 *
 * @author      Jawahar R. Mallah
 * @organization Smritisys & AITDL Networks
 * @client      Prashant Academy Coaching Institute
 * @copyright   Copyright (c) 2026 PrathamOne EduOS
 * @license     Proprietary
 *
 * @version     1.0.0
 * @created     2026-11-03
 * @updated     2026-11-29
 *
 * @description Root React application component defining client-side routing, route guards, and suspense fallbacks.
 */

import React, { Suspense } from 'react'
import { Routes, Route, Navigate, Outlet } from 'react-router-dom'
import { useAuthStore, isUserSysAdmin } from './store/authStore'
import { ErrorBoundary } from './components/ErrorBoundary'
import { OfflineBanner } from './components/OfflineBanner'
import { lazyWithRetry } from './utils/lazyWithRetry'
import Layout from './components/Layout'
import NotFoundPage from './pages/NotFound'

// Lazy-load all pages for code splitting
const LoginPage = lazyWithRetry(() => import('./pages/Login'), 'Login')
const DashboardPage = lazyWithRetry(() => import('./pages/Dashboard'), 'Dashboard')
const CoursesPage = lazyWithRetry(() => import('./pages/Courses'), 'Courses')
const SubjectsPage = lazyWithRetry(() => import('./pages/Subjects'), 'Subjects')
const StudentsPage = lazyWithRetry(() => import('./pages/Students'), 'Students')
const StudentDetailPage = lazyWithRetry(() => import('./pages/StudentDetail'), 'StudentDetail')
const AddStudentPage = lazyWithRetry(() => import('./pages/AddStudent'), 'AddStudent')
const AttendancePage = lazyWithRetry(() => import('./pages/Attendance'), 'Attendance')
const ExaminationsPage = lazyWithRetry(() => import('./pages/Examinations'), 'Examinations')
const FeesPage = lazyWithRetry(() => import('./pages/Fees'), 'Fees')
const FeeCollectionPage = lazyWithRetry(() => import('./pages/FeeCollection'), 'FeeCollection')
const FinanceExpenseWorkspacePage = lazyWithRetry(() => import('./pages/FinanceExpenseWorkspace'), 'FinanceExpenseWorkspace')
const BudgetingForecastingWorkspacePage = lazyWithRetry(() => import('./pages/BudgetingForecastingWorkspace'), 'BudgetingForecastingWorkspace')
const PaymentsPage = lazyWithRetry(() => import('./pages/Payments'), 'Payments')
const ReceiptPage = lazyWithRetry(() => import('./pages/Receipt'), 'Receipt')
const ReportsPage = lazyWithRetry(() => import('./pages/Reports'), 'Reports')
const UsersPage = lazyWithRetry(() => import('./pages/Users'), 'Users')
const UserProfilePage = lazyWithRetry(() => import('./pages/UserProfile'), 'UserProfile')
const ImportFeeRegisterPage = lazyWithRetry(() => import('./pages/ImportFeeRegister'), 'ImportFeeRegister')
const StudentDashboardPage = lazyWithRetry(() => import('./pages/StudentDashboard'), 'StudentDashboard')
const AcademicWorkspacePage = lazyWithRetry(() => import('./pages/AcademicWorkspace'), 'AcademicWorkspace')
const ImportExportPage = lazyWithRetry(() => import('./pages/ImportExport'), 'ImportExport')
const FormsDocumentsPage = lazyWithRetry(() => import('./pages/FormsDocuments'), 'FormsDocuments')
const InstallAppPage = lazyWithRetry(() => import('./pages/InstallApp'), 'InstallApp')
const StaffManagementPage = lazyWithRetry(() => import('./pages/StaffManagement'), 'StaffManagement')
const TeacherManagementPage = lazyWithRetry(() => import('./pages/TeacherManagement'), 'TeacherManagement')
const TeacherProfilePage = lazyWithRetry(() => import('./pages/TeacherProfilePage'), 'TeacherProfilePage')
const StaffProfilePage = lazyWithRetry(() => import('./pages/StaffProfilePage'), 'StaffProfilePage')
const TeacherPayrollPage = lazyWithRetry(() => import('./pages/TeacherPayroll'), 'TeacherPayroll')
const SysAdminWorkspacePage = lazyWithRetry(() => import('./pages/SysAdminWorkspace'), 'SysAdminWorkspace')
const LicenseActivationPage = lazyWithRetry(() => import('./pages/LicenseActivation'), 'LicenseActivation')
const HousekeepingPage = lazyWithRetry(() => import('./pages/Housekeeping'), 'Housekeeping')
const BackupRestorePage = lazyWithRetry(() => import('./pages/BackupRestore'), 'BackupRestore')
const SettingsPage = lazyWithRetry(() => import('./pages/Settings'), 'Settings')
const CommunicationPage = lazyWithRetry(() => import('./pages/Communication'), 'Communication')
const ReleasesPage = lazyWithRetry(() => import('./pages/Releases'), 'Releases')
const CodeXStudioPage = lazyWithRetry(() => import('./pages/CodeXStudio'), 'CodeXStudio')
const HelpCentrePage = lazyWithRetry(() => import('./pages/HelpCentre'), 'HelpCentre')
const LeadManagementPage = lazyWithRetry(() => import('./pages/LeadManagement'), 'LeadManagement')
const CrmOverviewPage = lazyWithRetry(() => import('./pages/crm/CrmOverviewPage'), 'CrmOverviewPage')
const LeadRegisterPage = lazyWithRetry(() => import('./pages/crm/LeadRegisterPage'), 'LeadRegisterPage')
const LeadPipelinePage = lazyWithRetry(() => import('./pages/crm/LeadPipelinePage'), 'LeadPipelinePage')
const FollowUpCentrePage = lazyWithRetry(() => import('./pages/crm/FollowUpCentrePage'), 'FollowUpCentrePage')
const CounsellingDemoPage = lazyWithRetry(() => import('./pages/crm/CounsellingDemoPage'), 'CounsellingDemoPage')
const LeadSourcesPage = lazyWithRetry(() => import('./pages/crm/LeadSourcesPage'), 'LeadSourcesPage')
const CampaignsPage = lazyWithRetry(() => import('./pages/crm/CampaignsPage'), 'CampaignsPage')
const CrmReportsPage = lazyWithRetry(() => import('./pages/crm/CrmReportsPage'), 'CrmReportsPage')
const CrmSettingsPage = lazyWithRetry(() => import('./pages/crm/CrmSettingsPage'), 'CrmSettingsPage')
const TrainingManagementPage = lazyWithRetry(() => import('./pages/TrainingManagement'), 'TrainingManagement')
const HomeworkWorkspacePage = lazyWithRetry(() => import('./pages/HomeworkWorkspace'), 'HomeworkWorkspace')
const PlanningWorkspacePage = lazyWithRetry(() => import('./pages/PlanningWorkspace'), 'PlanningWorkspace')
const EduBoardWorkspacePage = lazyWithRetry(() => import('./pages/EduBoardWorkspace'), 'EduBoardWorkspace')
const EduBoardWindowPage = lazyWithRetry(() => import('./pages/EduBoardWindowPage'), 'EduBoardWindowPage')
const VideoStudioPage = lazyWithRetry(() => import('./pages/VideoStudio'), 'VideoStudio')
const MasterCataloguesHubPage = lazyWithRetry(() => import('./pages/MasterCataloguesHub'), 'MasterCataloguesHub')

function PageLoader() {
  return (
    <div className="flex items-center justify-center min-h-[300px]">
      <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600" />
    </div>
  )
}

function PrivateRoute({ children }: { children: React.ReactNode }) {
  const token = useAuthStore((s) => s.token)
  return token ? <>{children}</> : <Navigate to="/login" replace />
}

function StaffRoute({ children }: { children: React.ReactNode }) {
  const user = useAuthStore((s) => s.user)
  if ((user?.role || '').toLowerCase() === 'student') {
    return <Navigate to="/student-portal" replace />
  }
  return <>{children}</>
}

function RoleOutlet({ roles, sysadminOnly = false }: { roles?: string[]; sysadminOnly?: boolean }) {
  const user = useAuthStore((s) => s.user)
  const role = (user?.role || '').toLowerCase()
  if (role === 'student') {
    return <Navigate to="/student-portal" replace />
  }
  if (isUserSysAdmin(user)) {
    return <Outlet />
  }
  if (sysadminOnly) {
    return <Navigate to="/dashboard" replace />
  }
  if (roles && !roles.map((r) => r.toLowerCase()).includes(role)) {
    return <Navigate to="/dashboard" replace />
  }
  return <Outlet />
}

function IndexRedirect() {
  const user = useAuthStore((s) => s.user)
  const token = useAuthStore((s) => s.token)

  // Not authenticated — handled by PrivateRoute, but guard here too
  if (!token) return <Navigate to="/login" replace />

  // Store is hydrated: route based on role
  if (user?.role === 'student') {
    return <Navigate to="/student-portal" replace />
  }
  return <Navigate to="/dashboard" replace />
}

export default function App() {
  return (
    <ErrorBoundary>
      <OfflineBanner />
      <Routes>
        <Route
          path="/login"
          element={
            <Suspense fallback={<PageLoader />}>
              <LoginPage />
            </Suspense>
          }
        />
        <Route
          path="/eduboard/window"
          element={
            <PrivateRoute>
              <ErrorBoundary fallbackTitle="EduBoard Detached Window Error">
                <Suspense fallback={<PageLoader />}>
                  <EduBoardWindowPage />
                </Suspense>
              </ErrorBoundary>
            </PrivateRoute>
          }
        />
        <Route
          path="/video-studio"
          element={
            <PrivateRoute>
              <ErrorBoundary fallbackTitle="PrathamOne Video Studio Error">
                <Suspense fallback={<PageLoader />}>
                  <VideoStudioPage />
                </Suspense>
              </ErrorBoundary>
            </PrivateRoute>
          }
        />
        <Route
          path="/studio"
          element={<Navigate to="/video-studio" replace />}
        />
        <Route
          path="/"
          element={
            <PrivateRoute>
              <Layout />
            </PrivateRoute>
          }
        >
          <Route index element={<IndexRedirect />} />
          <Route
            path="dashboard"
            element={
              <StaffRoute>
                <ErrorBoundary fallbackTitle="Dashboard error">
                  <Suspense fallback={<PageLoader />}>
                    <DashboardPage />
                  </Suspense>
                </ErrorBoundary>
              </StaffRoute>
            }
          />
          <Route
            path="student/dashboard"
            element={
              <ErrorBoundary fallbackTitle="Student portal error">
                <Suspense fallback={<PageLoader />}>
                  <StudentDashboardPage />
                </Suspense>
              </ErrorBoundary>
            }
          />
          <Route
            path="student-portal"
            element={
              <ErrorBoundary fallbackTitle="Student portal error">
                <Suspense fallback={<PageLoader />}>
                  <StudentDashboardPage />
                </Suspense>
              </ErrorBoundary>
            }
          />
          <Route path="receipts/:receiptNumber" element={<Suspense fallback={<PageLoader />}><ReceiptPage /></Suspense>} />
          <Route path="receipts/payment/:paymentId" element={<Suspense fallback={<PageLoader />}><ReceiptPage /></Suspense>} />
          <Route path="install" element={<Suspense fallback={<PageLoader />}><InstallAppPage /></Suspense>} />

          {/* SysAdmin-Only Control Plane & Legacy Cluster Endpoints */}
          <Route element={<RoleOutlet sysadminOnly />}>
            <Route path="sysadmin" element={<Suspense fallback={<PageLoader />}><SysAdminWorkspacePage /></Suspense>} />
            <Route path="fees/import" element={<Suspense fallback={<PageLoader />}><ImportFeeRegisterPage /></Suspense>} />
            <Route path="import/fee-register" element={<Suspense fallback={<PageLoader />}><ImportFeeRegisterPage /></Suspense>} />
          </Route>

          <Route element={<RoleOutlet roles={['admin']} />}>
            <Route path="license-activation" element={<Suspense fallback={<PageLoader />}><LicenseActivationPage /></Suspense>} />
          </Route>

          {/* Institution Admins can view housekeeping telemetry and create database backups. */}
          <Route element={<RoleOutlet roles={['admin']} />}>
            <Route path="housekeeping" element={<Suspense fallback={<PageLoader />}><HousekeepingPage /></Suspense>} />
            <Route path="housekeeping/:tab" element={<Suspense fallback={<PageLoader />}><HousekeepingPage /></Suspense>} />
            <Route path="backup-restore" element={<Suspense fallback={<PageLoader />}><BackupRestorePage /></Suspense>} />
          </Route>

          {/* Institution Administrator & Principal Governance Routes */}
          <Route element={<RoleOutlet roles={['admin', 'principal']} />}>
            <Route path="users" element={<Suspense fallback={<PageLoader />}><UsersPage /></Suspense>} />
            <Route path="users/:id" element={<Suspense fallback={<PageLoader />}><UserProfilePage /></Suspense>} />
            <Route path="settings" element={<Suspense fallback={<PageLoader />}><SettingsPage /></Suspense>} />
            <Route path="codex" element={<Suspense fallback={<PageLoader />}><CodeXStudioPage /></Suspense>} />
            <Route path="import-export" element={<Suspense fallback={<PageLoader />}><ImportExportPage /></Suspense>} />
            <Route path="releases" element={<Suspense fallback={<PageLoader />}><ReleasesPage /></Suspense>} />
            <Route path="admin/releases" element={<Suspense fallback={<PageLoader />}><ReleasesPage /></Suspense>} />
            <Route path="training" element={<Suspense fallback={<PageLoader />}><TrainingManagementPage /></Suspense>} />
            <Route path="admin/training" element={<Suspense fallback={<PageLoader />}><TrainingManagementPage /></Suspense>} />
          </Route>

          {/* Finance Desk Routes */}
          <Route element={<RoleOutlet roles={['admin', 'principal', 'accountant', 'staff']} />}>
            <Route path="fees" element={<Suspense fallback={<PageLoader />}><FeesPage /></Suspense>} />
            <Route path="fees/overview" element={<Suspense fallback={<PageLoader />}><FeesPage /></Suspense>} />
            <Route path="fees/matrix" element={<Suspense fallback={<PageLoader />}><FeesPage /></Suspense>} />
            <Route path="fees/structures" element={<Suspense fallback={<PageLoader />}><FeesPage /></Suspense>} />
            <Route path="fees/invoicing" element={<Suspense fallback={<PageLoader />}><FeesPage /></Suspense>} />
            <Route path="fees/collection" element={<Suspense fallback={<PageLoader />}><FeesPage /></Suspense>} />
            <Route path="fees/defaulters" element={<Suspense fallback={<PageLoader />}><FeesPage /></Suspense>} />
            <Route path="fees/concessions" element={<Suspense fallback={<PageLoader />}><FeesPage /></Suspense>} />
            <Route path="fees/online-gateway" element={<Suspense fallback={<PageLoader />}><FeesPage /></Suspense>} />
            <Route path="fees/reports" element={<Suspense fallback={<PageLoader />}><FeesPage /></Suspense>} />
            <Route path="fees/register" element={<Suspense fallback={<PageLoader />}><FeesPage /></Suspense>} />
            <Route path="fees/collect" element={<Suspense fallback={<PageLoader />}><FeesPage /></Suspense>} />
            <Route path="fees/collect/:studentId" element={<Suspense fallback={<PageLoader />}><FeeCollectionPage /></Suspense>} />
            <Route path="fees/payments" element={<Navigate to="/payments" replace />} />
            <Route path="fees/receipts" element={<Navigate to="/payments" replace />} />
            <Route path="fees/plans" element={<Suspense fallback={<PageLoader />}><FeesPage /></Suspense>} />
            <Route path="fees/settings" element={<Suspense fallback={<PageLoader />}><FeesPage /></Suspense>} />
            <Route path="payments" element={<Suspense fallback={<PageLoader />}><PaymentsPage /></Suspense>} />
            <Route path="expenses" element={<Suspense fallback={<PageLoader />}><FinanceExpenseWorkspacePage /></Suspense>} />
            <Route path="expenses/register" element={<Suspense fallback={<PageLoader />}><FinanceExpenseWorkspacePage /></Suspense>} />
            <Route path="expenses/daily" element={<Suspense fallback={<PageLoader />}><FinanceExpenseWorkspacePage /></Suspense>} />
            <Route path="expenses/cash-register" element={<Suspense fallback={<PageLoader />}><FinanceExpenseWorkspacePage /></Suspense>} />
            <Route path="finance/expenses" element={<Suspense fallback={<PageLoader />}><FinanceExpenseWorkspacePage /></Suspense>} />
            <Route path="finance/cash-register" element={<Suspense fallback={<PageLoader />}><FinanceExpenseWorkspacePage /></Suspense>} />
            <Route path="cash-register" element={<Suspense fallback={<PageLoader />}><FinanceExpenseWorkspacePage /></Suspense>} />
            <Route path="cashbook" element={<Suspense fallback={<PageLoader />}><FinanceExpenseWorkspacePage /></Suspense>} />
          </Route>

          {/* Budgeting & Forecasting Routes (Admin, Principal, Accountant) */}
          <Route element={<RoleOutlet roles={['admin', 'principal', 'accountant']} />}>
            <Route path="finance/budgets" element={<Suspense fallback={<PageLoader />}><BudgetingForecastingWorkspacePage /></Suspense>} />
            <Route path="finance/variance" element={<Suspense fallback={<PageLoader />}><BudgetingForecastingWorkspacePage /></Suspense>} />
            <Route path="finance/forecasts" element={<Suspense fallback={<PageLoader />}><BudgetingForecastingWorkspacePage /></Suspense>} />
          </Route>

          {/* Teacher Payroll Routes */}
          <Route element={<RoleOutlet roles={['admin', 'principal', 'accountant', 'teacher']} />}>
            <Route path="teacher-payroll" element={<Suspense fallback={<PageLoader />}><TeacherPayrollPage /></Suspense>} />
            <Route path="payroll" element={<Suspense fallback={<PageLoader />}><TeacherPayrollPage /></Suspense>} />
          </Route>

          {/* Non-Student Staff & Faculty Operational Workspaces */}
          <Route element={<RoleOutlet />}>
          {/* Master Catalogues & MDM Hub */}
          <Route path="catalogue" element={<Suspense fallback={<PageLoader />}><MasterCataloguesHubPage /></Suspense>} />
          <Route path="catalogue/overview" element={<Suspense fallback={<PageLoader />}><MasterCataloguesHubPage /></Suspense>} />
          <Route path="mdm" element={<Navigate to="/catalogue" replace />} />
          {/* Academic Structure Dedicated Workspaces */}
          <Route path="academic" element={<Suspense fallback={<PageLoader />}><AcademicWorkspacePage /></Suspense>} />
          <Route path="academic/overview" element={<Suspense fallback={<PageLoader />}><AcademicWorkspacePage /></Suspense>} />
          <Route path="academic/boards" element={<Suspense fallback={<PageLoader />}><AcademicWorkspacePage /></Suspense>} />
          <Route path="academic/classes" element={<Suspense fallback={<PageLoader />}><AcademicWorkspacePage /></Suspense>} />
          <Route path="academic/standards" element={<Suspense fallback={<PageLoader />}><AcademicWorkspacePage /></Suspense>} />
          <Route path="academic/subjects" element={<Suspense fallback={<PageLoader />}><AcademicWorkspacePage /></Suspense>} />
          <Route path="academic/batches" element={<Suspense fallback={<PageLoader />}><AcademicWorkspacePage /></Suspense>} />
          <Route path="academic/timetable" element={<Suspense fallback={<PageLoader />}><AcademicWorkspacePage /></Suspense>} />
          <Route path="academic/enrollment" element={<Suspense fallback={<PageLoader />}><AcademicWorkspacePage /></Suspense>} />
          <Route path="academic/reports" element={<Suspense fallback={<PageLoader />}><AcademicWorkspacePage /></Suspense>} />
          <Route path="academic/settings" element={<Suspense fallback={<PageLoader />}><AcademicWorkspacePage /></Suspense>} />
          <Route path="boards" element={<Suspense fallback={<PageLoader />}><AcademicWorkspacePage /></Suspense>} />
          <Route path="timetable" element={<Suspense fallback={<PageLoader />}><AcademicWorkspacePage /></Suspense>} />
          {/* Digital Library & Study Materials Dedicated Workspaces (/library + /courses aliases) */}
          <Route path="library" element={<Suspense fallback={<PageLoader />}><CoursesPage /></Suspense>} />
          <Route path="library/overview" element={<Suspense fallback={<PageLoader />}><CoursesPage /></Suspense>} />
          <Route path="library/repository" element={<Suspense fallback={<PageLoader />}><CoursesPage /></Suspense>} />
          <Route path="library/upload" element={<Suspense fallback={<PageLoader />}><CoursesPage /></Suspense>} />
          <Route path="library/notes" element={<Suspense fallback={<PageLoader />}><CoursesPage /></Suspense>} />
          <Route path="library/question-banks" element={<Suspense fallback={<PageLoader />}><CoursesPage /></Suspense>} />
          <Route path="library/video-lectures" element={<Suspense fallback={<PageLoader />}><CoursesPage /></Suspense>} />
          <Route path="library/syllabi" element={<Suspense fallback={<PageLoader />}><CoursesPage /></Suspense>} />
          <Route path="library/settings" element={<Suspense fallback={<PageLoader />}><CoursesPage /></Suspense>} />
          <Route path="courses" element={<Suspense fallback={<PageLoader />}><CoursesPage /></Suspense>} />
          <Route path="courses/overview" element={<Suspense fallback={<PageLoader />}><CoursesPage /></Suspense>} />
          <Route path="courses/repository" element={<Suspense fallback={<PageLoader />}><CoursesPage /></Suspense>} />
          <Route path="courses/upload" element={<Suspense fallback={<PageLoader />}><CoursesPage /></Suspense>} />
          <Route path="courses/notes" element={<Suspense fallback={<PageLoader />}><CoursesPage /></Suspense>} />
          <Route path="courses/question-banks" element={<Suspense fallback={<PageLoader />}><CoursesPage /></Suspense>} />
          <Route path="courses/video-lectures" element={<Suspense fallback={<PageLoader />}><CoursesPage /></Suspense>} />
          <Route path="courses/syllabi" element={<Suspense fallback={<PageLoader />}><CoursesPage /></Suspense>} />
          <Route path="courses/settings" element={<Suspense fallback={<PageLoader />}><CoursesPage /></Suspense>} />
          <Route path="standards" element={<Suspense fallback={<PageLoader />}><AcademicWorkspacePage /></Suspense>} />
          <Route path="subjects" element={<Suspense fallback={<PageLoader />}><SubjectsPage /></Suspense>} />
          <Route path="batches" element={<Suspense fallback={<PageLoader />}><AcademicWorkspacePage /></Suspense>} />
          {/* Students & Admissions Centre Dedicated Workspaces */}
          <Route path="students" element={<Suspense fallback={<PageLoader />}><StudentsPage /></Suspense>} />
          <Route path="students/overview" element={<Suspense fallback={<PageLoader />}><StudentsPage /></Suspense>} />
          <Route path="students/directory" element={<Suspense fallback={<PageLoader />}><StudentsPage /></Suspense>} />
          <Route path="students/admission" element={<Suspense fallback={<PageLoader />}><StudentsPage /></Suspense>} />
          <Route path="students/allocations" element={<Suspense fallback={<PageLoader />}><StudentsPage /></Suspense>} />
          <Route path="students/id-cards" element={<Suspense fallback={<PageLoader />}><StudentsPage /></Suspense>} />
          <Route path="students/history" element={<Suspense fallback={<PageLoader />}><StudentsPage /></Suspense>} />
          <Route path="students/reactivation" element={<Suspense fallback={<PageLoader />}><StudentsPage /></Suspense>} />
          <Route path="students/settings" element={<Suspense fallback={<PageLoader />}><StudentsPage /></Suspense>} />
          <Route path="students/add" element={<Suspense fallback={<PageLoader />}><AddStudentPage /></Suspense>} />
          <Route path="students/:id" element={<Suspense fallback={<PageLoader />}><StudentDetailPage /></Suspense>} />
            {/* Lead Management & CRM Dedicated Workspaces */}
            <Route path="leads" element={<Suspense fallback={<PageLoader />}><LeadManagementPage /></Suspense>} />
            <Route path="crm" element={<Suspense fallback={<PageLoader />}><LeadManagementPage /></Suspense>} />
            <Route path="leads/overview" element={<Suspense fallback={<PageLoader />}><CrmOverviewPage /></Suspense>} />
            <Route path="crm/overview" element={<Suspense fallback={<PageLoader />}><CrmOverviewPage /></Suspense>} />
            <Route path="leads/all" element={<Suspense fallback={<PageLoader />}><LeadRegisterPage /></Suspense>} />
            <Route path="crm/leads" element={<Suspense fallback={<PageLoader />}><LeadRegisterPage /></Suspense>} />
            <Route path="leads/pipeline" element={<Suspense fallback={<PageLoader />}><LeadPipelinePage /></Suspense>} />
            <Route path="crm/pipeline" element={<Suspense fallback={<PageLoader />}><LeadPipelinePage /></Suspense>} />
            <Route path="leads/follow-ups" element={<Suspense fallback={<PageLoader />}><FollowUpCentrePage /></Suspense>} />
            <Route path="leads/followups" element={<Suspense fallback={<PageLoader />}><FollowUpCentrePage /></Suspense>} />
            <Route path="crm/follow-ups" element={<Suspense fallback={<PageLoader />}><FollowUpCentrePage /></Suspense>} />
            <Route path="leads/counselling" element={<Suspense fallback={<PageLoader />}><CounsellingDemoPage /></Suspense>} />
            <Route path="leads/demo" element={<Suspense fallback={<PageLoader />}><CounsellingDemoPage /></Suspense>} />
            <Route path="crm/counselling" element={<Suspense fallback={<PageLoader />}><CounsellingDemoPage /></Suspense>} />
            <Route path="leads/sources" element={<Suspense fallback={<PageLoader />}><LeadSourcesPage /></Suspense>} />
            <Route path="crm/sources" element={<Suspense fallback={<PageLoader />}><LeadSourcesPage /></Suspense>} />
            <Route path="leads/campaigns" element={<Suspense fallback={<PageLoader />}><CampaignsPage /></Suspense>} />
            <Route path="crm/campaigns" element={<Suspense fallback={<PageLoader />}><CampaignsPage /></Suspense>} />
            <Route path="leads/reports" element={<Suspense fallback={<PageLoader />}><CrmReportsPage /></Suspense>} />
            <Route path="crm/reports" element={<Suspense fallback={<PageLoader />}><CrmReportsPage /></Suspense>} />
            <Route path="leads/settings" element={<Suspense fallback={<PageLoader />}><CrmSettingsPage /></Suspense>} />
            <Route path="crm/settings" element={<Suspense fallback={<PageLoader />}><CrmSettingsPage /></Suspense>} />
          {/* Attendance Centre Dedicated Workspaces */}
          <Route path="attendance" element={<Suspense fallback={<PageLoader />}><AttendancePage /></Suspense>} />
          <Route path="attendance/overview" element={<Suspense fallback={<PageLoader />}><AttendancePage /></Suspense>} />
          <Route path="attendance/daily" element={<Suspense fallback={<PageLoader />}><AttendancePage /></Suspense>} />
          <Route path="attendance/qr-terminal" element={<Suspense fallback={<PageLoader />}><AttendancePage /></Suspense>} />
          <Route path="attendance/register" element={<Suspense fallback={<PageLoader />}><AttendancePage /></Suspense>} />
          <Route path="attendance/absenteeism" element={<Suspense fallback={<PageLoader />}><AttendancePage /></Suspense>} />
          <Route path="attendance/leaves" element={<Suspense fallback={<PageLoader />}><AttendancePage /></Suspense>} />
          <Route path="attendance/reports" element={<Suspense fallback={<PageLoader />}><AttendancePage /></Suspense>} />
          <Route path="attendance/settings" element={<Suspense fallback={<PageLoader />}><AttendancePage /></Suspense>} />
          {/* Examination Centre Dedicated Workspaces */}
          <Route path="examinations" element={<Suspense fallback={<PageLoader />}><ExaminationsPage /></Suspense>} />
          <Route path="examinations/overview" element={<Suspense fallback={<PageLoader />}><ExaminationsPage /></Suspense>} />
          <Route path="examinations/schedules" element={<Suspense fallback={<PageLoader />}><ExaminationsPage /></Suspense>} />
          <Route path="examinations/marks-entry" element={<Suspense fallback={<PageLoader />}><ExaminationsPage /></Suspense>} />
          <Route path="examinations/analytics" element={<Suspense fallback={<PageLoader />}><ExaminationsPage /></Suspense>} />
          <Route path="examinations/report-cards" element={<Suspense fallback={<PageLoader />}><ExaminationsPage /></Suspense>} />
          <Route path="examinations/papers" element={<Suspense fallback={<PageLoader />}><ExaminationsPage /></Suspense>} />
          <Route path="examinations/settings" element={<Suspense fallback={<PageLoader />}><ExaminationsPage /></Suspense>} />
          {/* Universal Task Management & Planning Center */}
          <Route path="tasks" element={<Navigate to="/planning?view=kanban" replace />} />
          <Route path="tasks/kanban" element={<Navigate to="/planning?view=kanban" replace />} />
          <Route path="tasks/calendar" element={<Navigate to="/planning?view=calendar" replace />} />
          <Route path="tasks/agenda" element={<Navigate to="/planning?view=agenda" replace />} />
          <Route path="tasks/timeline" element={<Navigate to="/planning?view=timeline" replace />} />
          <Route path="planning" element={<Suspense fallback={<PageLoader />}><PlanningWorkspacePage /></Suspense>} />
          <Route path="homework" element={<Suspense fallback={<PageLoader />}><HomeworkWorkspacePage /></Suspense>} />
          <Route path="homework/overview" element={<Suspense fallback={<PageLoader />}><HomeworkWorkspacePage /></Suspense>} />
          <Route path="homework/new" element={<Suspense fallback={<PageLoader />}><HomeworkWorkspacePage /></Suspense>} />
          <Route path="homework/create" element={<Suspense fallback={<PageLoader />}><HomeworkWorkspacePage /></Suspense>} />
          <Route path="homework/checking" element={<Suspense fallback={<PageLoader />}><HomeworkWorkspacePage /></Suspense>} />
          <Route path="homework/submissions" element={<Suspense fallback={<PageLoader />}><HomeworkWorkspacePage /></Suspense>} />
          <Route path="homework/templates" element={<Suspense fallback={<PageLoader />}><HomeworkWorkspacePage /></Suspense>} />
          <Route path="homework/reports" element={<Suspense fallback={<PageLoader />}><HomeworkWorkspacePage /></Suspense>} />
          {/* PrathamOne EduBoard Interactive Classroom Engine */}
          <Route path="eduboard" element={<Suspense fallback={<PageLoader />}><EduBoardWorkspacePage /></Suspense>} />
          <Route path="eduboard/:boardId" element={<Suspense fallback={<PageLoader />}><EduBoardWorkspacePage /></Suspense>} />
          {/* Fees & Payments aliases already guarded above */}
          <Route path="reports" element={<Suspense fallback={<PageLoader />}><ReportsPage /></Suspense>} />
          <Route path="teachers" element={<Suspense fallback={<PageLoader />}><TeacherManagementPage /></Suspense>} />
          <Route path="teachers/overview" element={<Suspense fallback={<PageLoader />}><TeacherManagementPage /></Suspense>} />
          <Route path="teachers/directory" element={<Suspense fallback={<PageLoader />}><TeacherManagementPage /></Suspense>} />
          <Route path="teachers/allocations" element={<Suspense fallback={<PageLoader />}><TeacherManagementPage /></Suspense>} />
          <Route path="teachers/timetable" element={<Suspense fallback={<PageLoader />}><TeacherManagementPage /></Suspense>} />
          <Route path="teachers/attendance" element={<Suspense fallback={<PageLoader />}><TeacherManagementPage /></Suspense>} />
          <Route path="teachers/payroll" element={<Suspense fallback={<PageLoader />}><TeacherManagementPage /></Suspense>} />
          <Route path="teachers/performance" element={<Suspense fallback={<PageLoader />}><TeacherManagementPage /></Suspense>} />
          <Route path="teachers/settings" element={<Suspense fallback={<PageLoader />}><TeacherManagementPage /></Suspense>} />
          <Route path="teachers/:id" element={<Suspense fallback={<PageLoader />}><TeacherProfilePage /></Suspense>} />
          <Route path="teacher-management" element={<Suspense fallback={<PageLoader />}><TeacherManagementPage /></Suspense>} />
          {/* Staff & HR Management Dedicated Workspaces */}
          <Route path="staff" element={<Suspense fallback={<PageLoader />}><StaffManagementPage /></Suspense>} />
          <Route path="staff/overview" element={<Suspense fallback={<PageLoader />}><StaffManagementPage /></Suspense>} />
          <Route path="staff/directory" element={<Suspense fallback={<PageLoader />}><StaffManagementPage /></Suspense>} />
          <Route path="staff/onboarding" element={<Suspense fallback={<PageLoader />}><StaffManagementPage /></Suspense>} />
          <Route path="staff/duties" element={<Suspense fallback={<PageLoader />}><StaffManagementPage /></Suspense>} />
          <Route path="staff/attendance" element={<Suspense fallback={<PageLoader />}><StaffManagementPage /></Suspense>} />
          <Route path="staff/leaves" element={<Suspense fallback={<PageLoader />}><StaffManagementPage /></Suspense>} />
          <Route path="staff/documents" element={<Suspense fallback={<PageLoader />}><StaffManagementPage /></Suspense>} />
          <Route path="staff/settings" element={<Suspense fallback={<PageLoader />}><StaffManagementPage /></Suspense>} />
          <Route path="staff/:id" element={<Suspense fallback={<PageLoader />}><StaffProfilePage /></Suspense>} />
          {/* Forms & KYC Document Studio Dedicated Workspaces */}
          <Route path="forms" element={<Suspense fallback={<PageLoader />}><FormsDocumentsPage /></Suspense>} />
          <Route path="forms/overview" element={<Suspense fallback={<PageLoader />}><FormsDocumentsPage /></Suspense>} />
          <Route path="forms/admissions" element={<Suspense fallback={<PageLoader />}><FormsDocumentsPage /></Suspense>} />
          <Route path="forms/id-cards" element={<Suspense fallback={<PageLoader />}><FormsDocumentsPage /></Suspense>} />
          <Route path="forms/financial" element={<Suspense fallback={<PageLoader />}><FormsDocumentsPage /></Suspense>} />
          <Route path="forms/academic" element={<Suspense fallback={<PageLoader />}><FormsDocumentsPage /></Suspense>} />
          <Route path="forms/certificates" element={<Suspense fallback={<PageLoader />}><FormsDocumentsPage /></Suspense>} />
          <Route path="forms/bulk-print" element={<Suspense fallback={<PageLoader />}><FormsDocumentsPage /></Suspense>} />
          <Route path="forms/audit-logs" element={<Suspense fallback={<PageLoader />}><FormsDocumentsPage /></Suspense>} />
          <Route path="forms-documents" element={<Suspense fallback={<PageLoader />}><FormsDocumentsPage /></Suspense>} />
          {/* Communication Center Dedicated Workspaces */}
          <Route path="communication" element={<Suspense fallback={<PageLoader />}><CommunicationPage /></Suspense>} />
          <Route path="communication/overview" element={<Suspense fallback={<PageLoader />}><CommunicationPage /></Suspense>} />
          <Route path="communication/chat" element={<Suspense fallback={<PageLoader />}><CommunicationPage /></Suspense>} />
          <Route path="chat" element={<Navigate to="/communication/chat" replace />} />
          <Route path="communication/broadcasts" element={<Suspense fallback={<PageLoader />}><CommunicationPage /></Suspense>} />
          <Route path="communication/compose" element={<Suspense fallback={<PageLoader />}><CommunicationPage /></Suspense>} />
          <Route path="communication/notices" element={<Suspense fallback={<PageLoader />}><CommunicationPage /></Suspense>} />
          <Route path="notices" element={<Navigate to="/communication/notices" replace />} />
          <Route path="communication/whatsapp" element={<Suspense fallback={<PageLoader />}><CommunicationPage /></Suspense>} />
          <Route path="communication/templates" element={<Suspense fallback={<PageLoader />}><CommunicationPage /></Suspense>} />
          <Route path="communication/history" element={<Suspense fallback={<PageLoader />}><CommunicationPage /></Suspense>} />
          <Route path="communication/automations" element={<Suspense fallback={<PageLoader />}><CommunicationPage /></Suspense>} />
          <Route path="communication/gateways" element={<Suspense fallback={<PageLoader />}><CommunicationPage /></Suspense>} />
          <Route path="communication/diagnostics" element={<Suspense fallback={<PageLoader />}><CommunicationPage /></Suspense>} />
          <Route path="communication/settings" element={<Suspense fallback={<PageLoader />}><CommunicationPage /></Suspense>} />
          </Route>

          {/* Help & About Centre Workspaces */}
          <Route path="help" element={<Suspense fallback={<PageLoader />}><HelpCentrePage /></Suspense>} />
          <Route path="help/article/:slug" element={<Suspense fallback={<PageLoader />}><HelpCentrePage /></Suspense>} />
          <Route path="help/support" element={<Suspense fallback={<PageLoader />}><HelpCentrePage /></Suspense>} />
          <Route path="help/about-product" element={<Suspense fallback={<PageLoader />}><HelpCentrePage /></Suspense>} />
          <Route path="help/about-company" element={<Suspense fallback={<PageLoader />}><HelpCentrePage /></Suspense>} />
          <Route path="help/version" element={<Suspense fallback={<PageLoader />}><HelpCentrePage /></Suspense>} />
          <Route path="help/legal" element={<Suspense fallback={<PageLoader />}><HelpCentrePage /></Suspense>} />
          <Route path="help/legal/:slug" element={<Suspense fallback={<PageLoader />}><HelpCentrePage /></Suspense>} />
          <Route path="help/system-info" element={<Suspense fallback={<PageLoader />}><HelpCentrePage /></Suspense>} />
          <Route path="help/governance" element={<Suspense fallback={<PageLoader />}><HelpCentrePage /></Suspense>} />
          <Route path="about" element={<Suspense fallback={<PageLoader />}><HelpCentrePage /></Suspense>} />
          <Route path="support" element={<Suspense fallback={<PageLoader />}><HelpCentrePage /></Suspense>} />

          {/* 404 within authenticated shell */}
          <Route path="*" element={<NotFoundPage />} />
        </Route>
        {/* 404 outside auth shell */}
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </ErrorBoundary>
  )
}

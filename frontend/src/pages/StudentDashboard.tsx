/**
 * @file        StudentDashboard.tsx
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
 * @created     2026-11-04
 * @updated     2026-12-03
 *
 * @description Dedicated student portal dashboard presenting enrolled courses, timetable, and exam results.
 */

import React, { useState, useEffect } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  Home, BookOpen, Calendar, ClipboardCheck, Award, CreditCard,
  FileText, User, Bell, Clock, MapPin, Phone, Mail, CheckCircle,
  AlertCircle, Download, ChevronRight, Save, RefreshCw, ShieldAlert,
  FileCheck, Upload, MessageSquare, Paperclip, AlertTriangle, CheckCircle2,
  XCircle, Send, Sparkles, Presentation, Printer, ChevronLeft, Check, X,
  Trophy, FileSpreadsheet, PlayCircle, Video, ArrowUpRight
} from 'lucide-react'
import toast from 'react-hot-toast'
import { studentPortalApi, studentsApi, homeworkApi, eduboardApi, libraryApi } from '../api/endpoints'
import { useAuthStore } from '../store/authStore'
import { useLicenseModules } from '../hooks/useLicenseModules'
import { StatusBadge } from '../components/Badge'
import Modal from '../components/Modal'
import EduBoardCanvas from '../components/eduboard/EduBoardCanvas'
import LibraryReaderModal from '../components/library/LibraryReaderModal'
import NepRoadmapModal from '../components/common/NepRoadmapModal'
import ContextualHelpButton from '../components/common/ContextualHelpButton'
import type {
  TimetableSlot,
  StudyMaterialItem,
  StudentPortalHomeworkItem,
  HomeworkSubmissionFile,
  StudentHomeworkDashboard,
  HomeworkNotificationItem,
  EduBoardSummaryItem,
  EduBoardDetailItem,
  StudentReportCardData,
} from '../types'

const fmt = (n: number) =>
  new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(n)

function numberToWordsINR(num: number): string {
  const a = ['', 'One ', 'Two ', 'Three ', 'Four ', 'Five ', 'Six ', 'Seven ', 'Eight ', 'Nine ', 'Ten ', 'Eleven ', 'Twelve ', 'Thirteen ', 'Fourteen ', 'Fifteen ', 'Sixteen ', 'Seventeen ', 'Eighteen ', 'Nineteen ']
  const b = ['', '', 'Twenty', 'Thirty', 'Forty', 'Fifty', 'Sixty', 'Seventy', 'Eighty', 'Ninety']
  const n = Math.floor(Math.abs(num))
  if (n === 0) return 'Zero Rupees Only'
  function inWords(nStr: string): string {
    const val = Number(nStr)
    if (val === 0) return ''
    if (val < 20) return a[val]
    const d0 = Math.floor(val / 10)
    const d1 = val % 10
    return b[d0] + (d1 > 0 ? ' ' + a[d1] : ' ')
  }
  let str = ''
  const crore = Math.floor(n / 10000000)
  const lakh = Math.floor((n % 10000000) / 100000)
  const thousand = Math.floor((n % 100000) / 1000)
  const hundred = Math.floor((n % 1000) / 100)
  const rest = n % 100
  if (crore > 0) str += inWords(String(crore)) + 'Crore '
  if (lakh > 0) str += inWords(String(lakh)) + 'Lakh '
  if (thousand > 0) str += inWords(String(thousand)) + 'Thousand '
  if (hundred > 0) str += inWords(String(hundred)) + 'Hundred '
  if (rest > 0) str += inWords(String(rest))
  return str.trim() + ' Rupees Only'
}

const PORTAL_TABS = [
  { id: 'home', label: 'Home', icon: Home },
  { id: 'classes', label: 'My Classes', icon: BookOpen },
  { id: 'timetable', label: 'Timetable', icon: Calendar },
  { id: 'homework', label: 'My Homework', icon: FileCheck },
  { id: 'attendance', label: 'Attendance', icon: ClipboardCheck },
  { id: 'tests', label: 'Tests & Results', icon: Award },
  { id: 'fees', label: 'Fees', icon: CreditCard },
  { id: 'materials', label: 'Study Materials', icon: FileText },
  { id: 'profile', label: 'Profile', icon: User },
] as const

type PortalTab = (typeof PORTAL_TABS)[number]['id']

export default function StudentDashboardPage() {
  const queryClient = useQueryClient()
  const { user } = useAuthStore()
  const [searchParams] = useSearchParams()
  const urlStudentId = searchParams.get('student_id')
    ? Number(searchParams.get('student_id'))
    : undefined

  const isStaffOrAdmin = user?.role !== 'student'
  const { isModuleEnabled } = useLicenseModules()
  const allowHomeworkModule = isModuleEnabled('homework')
  const allowEduBoardModule = isModuleEnabled('eduboard')
  const allowStudyMaterialsModule = isModuleEnabled('study_materials')

  const [activeTab, setActiveTab] = useState<PortalTab>('home')
  const [selectedStudentId, setSelectedStudentId] = useState<number | undefined>(urlStudentId)
  const [editSuccessMessage, setEditSuccessMessage] = useState<string | null>(null)
  const [isProfileEditMode, setIsProfileEditMode] = useState(false)
  const [showNepModal, setShowNepModal] = useState(false)

  useEffect(() => {
    setIsProfileEditMode(false)
  }, [activeTab, selectedStudentId])

  useEffect(() => {
    if (urlStudentId) {
      setSelectedStudentId(urlStudentId)
    }
  }, [urlStudentId])

  // 1. Fetch student list for Admin/Staff switcher dropdown
  const { data: studentsListResp } = useQuery({
    queryKey: ['portal-students-list'],
    queryFn: () => studentsApi.list({ page_size: 100 }).then((r) => r.data),
    enabled: isStaffOrAdmin,
  })
  const allStudents = studentsListResp?.data || []

  // Effective student ID for switcher
  const effectiveId = selectedStudentId || (allStudents.length > 0 ? allStudents[0].id : undefined)

  // 2. Fetch Dashboard summary
  const { data: dashboard, isLoading: isDashboardLoading, refetch: refetchDashboard } = useQuery({
    queryKey: ['student-portal-dashboard', effectiveId],
    queryFn: () => studentPortalApi.getDashboard(effectiveId).then((r) => r.data),
    enabled: activeTab === 'home',
    staleTime: 5 * 60 * 1000,
    placeholderData: (prev) => prev,
  })

  // 3. Fetch Classes
  const { data: classesData } = useQuery({
    queryKey: ['student-portal-classes', effectiveId],
    queryFn: () => studentPortalApi.getClasses(effectiveId).then((r) => r.data),
    enabled: activeTab === 'classes',
    staleTime: 10 * 60 * 1000,
    placeholderData: (prev) => prev,
  })

  // 4. Fetch Timetable
  const { data: timetableData } = useQuery({
    queryKey: ['student-portal-timetable', effectiveId],
    queryFn: () => studentPortalApi.getTimetable(effectiveId).then((r) => r.data),
    enabled: activeTab === 'timetable',
    staleTime: 5 * 60 * 1000,
    placeholderData: (prev) => prev,
  })

  // Attendance date navigation
  const [selectedAttendanceYear, setSelectedAttendanceYear] = useState<number>(new Date().getFullYear())
  const [selectedAttendanceMonth, setSelectedAttendanceMonth] = useState<number>(new Date().getMonth() + 1)

  // 5. Fetch Attendance with Monthly Calendar & Absentee Log
  const { data: attendanceData, refetch: refetchAttendance } = useQuery({
    queryKey: ['student-portal-attendance', effectiveId, selectedAttendanceYear, selectedAttendanceMonth],
    queryFn: () =>
      studentPortalApi
        .getAttendance({
          student_id: effectiveId,
          year: selectedAttendanceYear,
          month: selectedAttendanceMonth,
        })
        .then((r) => r.data),
    enabled: activeTab === 'attendance',
    staleTime: 5 * 60 * 1000,
    placeholderData: (prev) => prev,
  })

  // 6. Fetch Tests & Results + Multi-Curriculum Report Cards
  const { data: testsData } = useQuery({
    queryKey: ['student-portal-tests', effectiveId],
    queryFn: () => studentPortalApi.getTests(effectiveId).then((r) => r.data),
    enabled: activeTab === 'tests',
    staleTime: 5 * 60 * 1000,
    placeholderData: (prev) => prev,
  })

  const [selectedReportCardExamId, setSelectedReportCardExamId] = useState<number | null>(null)
  const [reportCardScale, setReportCardScale] = useState<string>('STANDARD_6_POINT')

  const { data: reportCardsData, refetch: refetchReportCards } = useQuery({
    queryKey: ['student-portal-report-cards', effectiveId, reportCardScale],
    queryFn: () => studentPortalApi.getReportCards(effectiveId, reportCardScale).then((r) => r.data),
    enabled: activeTab === 'tests',
    staleTime: 5 * 60 * 1000,
    placeholderData: (prev) => prev,
  })

  const { data: activeReportCardDetail, isLoading: loadingReportCardDetail } = useQuery({
    queryKey: ['student-portal-report-card-detail', selectedReportCardExamId, effectiveId, reportCardScale],
    queryFn: () =>
      selectedReportCardExamId
        ? studentPortalApi.getReportCard(selectedReportCardExamId, effectiveId, reportCardScale).then((r) => r.data)
        : null,
    enabled: !!selectedReportCardExamId,
    staleTime: 5 * 60 * 1000,
    placeholderData: (prev) => prev,
  })

  // 7. Fetch Fees, Online Checkout & Receipt Voucher
  const { data: feesData } = useQuery({
    queryKey: ['student-portal-fees', effectiveId],
    queryFn: () => studentPortalApi.getFees(effectiveId).then((r) => r.data),
    enabled: activeTab === 'fees',
    staleTime: 2 * 60 * 1000,
    placeholderData: (prev) => prev,
  })

  const [selectedInvoiceForPayment, setSelectedInvoiceForPayment] = useState<any | null>(null)
  const [payAmount, setPayAmount] = useState<number>(0)
  const [payMethod, setPayMethod] = useState<string>('online_upi')
  const [payNotes, setPayNotes] = useState<string>('')
  const [selectedReceiptVoucher, setSelectedReceiptVoucher] = useState<any | null>(null)

  const payOnlineMutation = useMutation({
    mutationFn: (payload: { invoice_id: number; amount: number; payment_method: string; notes?: string }) =>
      studentPortalApi.payFeesOnline(payload, effectiveId),
    onSuccess: (res) => {
      toast.success(res.data.message || 'Online payment processed successfully!')
      setSelectedInvoiceForPayment(null)
      queryClient.invalidateQueries({ queryKey: ['student-portal-fees', effectiveId] })
      queryClient.invalidateQueries({ queryKey: ['student-portal-dashboard', effectiveId] })
      if (res.data.receipt_number) {
        handleViewReceiptVoucher(res.data.receipt_number)
      }
    },
    onError: (err: any) => {
      toast.error(err.response?.data?.detail || 'Online payment failed.')
    },
  })

  const handleViewReceiptVoucher = async (receiptNumOrId: string | number) => {
    try {
      const resp = await studentPortalApi.getReceiptVoucher(receiptNumOrId, effectiveId)
      setSelectedReceiptVoucher(resp.data.voucher)
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to fetch receipt voucher.')
    }
  }

  // 8. Fetch Study Materials & Published EduBoard Lecture Boards
  const [librarySearch, setLibrarySearch] = useState<string>('')
  const [libraryKindFilter, setLibraryKindFilter] = useState<string>('all')
  const [activeLibraryReaderItem, setActiveLibraryReaderItem] = useState<StudyMaterialItem | null>(null)

  const { data: materialsData, refetch: refetchMaterials } = useQuery({
    queryKey: ['student-portal-materials', effectiveId, libraryKindFilter, librarySearch],
    queryFn: () =>
      studentPortalApi
        .getStudyMaterials({
          student_id: effectiveId,
          resource_kind: libraryKindFilter !== 'all' ? libraryKindFilter : undefined,
          search: librarySearch.trim() || undefined,
        })
        .then((r) => r.data),
    enabled: activeTab === 'materials' && allowStudyMaterialsModule,
    staleTime: 60 * 1000,
    placeholderData: (prev) => prev,
  })

  const { data: libraryPoliciesData } = useQuery({
    queryKey: ['library-policies-student'],
    queryFn: () => libraryApi.getPolicies().then((r) => r.data.policies),
    enabled: activeTab === 'materials' && allowStudyMaterialsModule,
    staleTime: 5 * 60 * 1000,
  })

  const { data: studentCollectionsData } = useQuery({
    queryKey: ['library-collections-student', effectiveId],
    queryFn: () => libraryApi.listCollections().then((r) => r.data.collections),
    enabled: activeTab === 'materials' && allowStudyMaterialsModule,
    staleTime: 2 * 60 * 1000,
  })

  const { data: studentEduBoardsData } = useQuery({
    queryKey: ['student-portal-eduboards', effectiveId],
    queryFn: () =>
      typeof eduboardApi?.listStudentBoards === 'function'
        ? eduboardApi.listStudentBoards(effectiveId).then((r) => r.data)
        : Promise.resolve({ items: [] as EduBoardSummaryItem[], total: 0 }),
    enabled: (activeTab === 'materials' || activeTab === 'home') && allowEduBoardModule,
  })

  const [selectedEduBoardId, setSelectedEduBoardId] = useState<number | null>(null)
  const [viewerPageIdx, setViewerPageIdx] = useState<number>(0)
  const { data: activeEduBoardDetail, isLoading: loadingEduBoardDetail } = useQuery<EduBoardDetailItem | null>({
    queryKey: ['student-portal-eduboard-detail', selectedEduBoardId, effectiveId],
    queryFn: () =>
      selectedEduBoardId && typeof eduboardApi?.getStudentBoardDetail === 'function'
        ? eduboardApi.getStudentBoardDetail(selectedEduBoardId, effectiveId).then((r) => r.data)
        : Promise.resolve(null),
    enabled: !!selectedEduBoardId && allowEduBoardModule,
  })

  // 9. Fetch Profile
  const { data: profileData, refetch: refetchProfile } = useQuery({
    queryKey: ['student-portal-profile', effectiveId],
    queryFn: () => studentPortalApi.getProfile(effectiveId).then((r) => r.data),
    enabled: activeTab === 'profile',
  })

  // 10. Fetch Homework, Dashboard KPIs & Notifications
  const [homeworkFilter, setHomeworkFilter] = useState<string>('all')
  const [selectedHwForSubmission, setSelectedHwForSubmission] = useState<StudentPortalHomeworkItem | null>(null)
  const [submitText, setSubmitText] = useState('')
  const [submitFileUrl, setSubmitFileUrl] = useState('')
  const [submitFileName, setSubmitFileName] = useState('')
  const [uploadedSubmissionFiles, setUploadedSubmissionFiles] = useState<HomeworkSubmissionFile[]>([])
  const [isUploadingSubFile, setIsUploadingSubFile] = useState(false)
  const [selectedVideoPlayback, setSelectedVideoPlayback] = useState<StudyMaterialItem | null>(null)

  const { data: homeworkData, isLoading: isLoadingHomework, refetch: refetchHomework } = useQuery({
    queryKey: ['student-portal-homework', effectiveId, homeworkFilter],
    queryFn: () => homeworkApi.getMyHomework({
      student_id: effectiveId,
      status: homeworkFilter !== 'all' ? homeworkFilter : undefined,
    }).then((r) => r.data),
    enabled: !!effectiveId && allowHomeworkModule,
  })

  const { data: studentHwDash, refetch: refetchStudentHwDash } = useQuery<StudentHomeworkDashboard | undefined>({
    queryKey: ['student-hw-dashboard', effectiveId],
    queryFn: () =>
      typeof homeworkApi.getStudentDashboard === 'function'
        ? homeworkApi.getStudentDashboard({ student_id: effectiveId }).then((r) => r.data)
        : Promise.resolve(undefined),
    enabled: activeTab === 'homework' && !!effectiveId && allowHomeworkModule,
  })

  const { data: hwNotifsData, refetch: refetchHwNotifs } = useQuery<{
    items: HomeworkNotificationItem[]
    unread_count: number
  }>({
    queryKey: ['student-hw-notifications'],
    queryFn: () =>
      typeof homeworkApi.getMyNotifications === 'function'
        ? homeworkApi.getMyNotifications({ unread_only: true }).then((r) => r.data)
        : Promise.resolve({ items: [], unread_count: 0 }),
    enabled: activeTab === 'homework' && allowHomeworkModule,
  })

  const homeworkItems: StudentPortalHomeworkItem[] = homeworkData?.items || []
  const pendingHomeworkCount = homeworkItems.filter((h) =>
    ['assigned', 'viewed', 'in_progress', 'pending', 'resubmit_required', 'returned', 'reopened', 'overdue'].includes(h.status)
  ).length

  const submitHomeworkMutation = useMutation({
    mutationFn: ({ recordId, data }: { recordId: number; data: any }) =>
      homeworkApi.submitHomework(recordId, data),
    onSuccess: () => {
      toast.success('Homework solution submitted successfully!')
      setSelectedHwForSubmission(null)
      setSubmitText('')
      setSubmitFileUrl('')
      setSubmitFileName('')
      setUploadedSubmissionFiles([])
      refetchHomework()
      refetchStudentHwDash()
    },
    onError: (err: any) => {
      toast.error(err.response?.data?.detail || 'Failed to submit homework.')
    },
  })

  const handleStudentFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files
    if (!files || files.length === 0 || !selectedHwForSubmission) return
    setIsUploadingSubFile(true)
    try {
      const added: HomeworkSubmissionFile[] = []
      for (const f of Array.from(files)) {
        const res = await homeworkApi.uploadFile(f, 'submission_file', {
          assignment_id: selectedHwForSubmission.assignment_id,
          student_record_id: selectedHwForSubmission.record_id,
        })
        added.push({
          file_id: res.data.id,
          file_url: res.data.file_url,
          file_name: res.data.file_name || f.name,
          file_type: res.data.file_type,
          file_size_bytes: res.data.file_size_bytes,
        })
      }
      setUploadedSubmissionFiles((prev) => [...prev, ...added])
      toast.success(`Uploaded ${added.length} submission file(s).`)
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'File upload failed.')
    } finally {
      setIsUploadingSubFile(false)
      e.target.value = ''
    }
  }

  // Profile Form state
  const [profileForm, setProfileForm] = useState({
    phone: '',
    email: '',
    blood_group: '',
    address: '',
    city: '',
    state: '',
    pincode: '',
  })

  // Sync profile data to form when loaded
  React.useEffect(() => {
    if (profileData?.student) {
      setProfileForm({
        phone: profileData.student.phone || '',
        email: profileData.student.email || '',
        blood_group: profileData.student.blood_group || '',
        address: profileData.student.address || '',
        city: profileData.student.city || '',
        state: profileData.student.state || '',
        pincode: profileData.student.pincode || '',
      })
    }
  }, [profileData])

  const profileMutation = useMutation({
    mutationFn: (data: typeof profileForm) =>
      studentPortalApi.updateProfile(data, effectiveId),
    onSuccess: () => {
      setIsProfileEditMode(false)
      setEditSuccessMessage('Profile details saved successfully!')
      queryClient.invalidateQueries({ queryKey: ['student-portal-profile', effectiveId] })
      queryClient.invalidateQueries({ queryKey: ['student-portal-dashboard', effectiveId] })
      setTimeout(() => setEditSuccessMessage(null), 4000)
    },
  })

  if (isDashboardLoading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[400px]">
        <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-primary-700" />
        <p className="mt-3 text-sm text-gray-500">Loading Student Portal...</p>
      </div>
    )
  }

  if (!dashboard) {
    return (
      <div className="card text-center py-16">
        <ShieldAlert className="w-12 h-12 text-amber-500 mx-auto mb-3" />
        <h2 className="text-lg font-semibold text-gray-800">Student Portal Unavailable</h2>
        <p className="text-gray-500 text-sm mt-1 max-w-md mx-auto">
          No student record is linked to this account, or no student records are currently available in the coaching institute.
        </p>
      </div>
    )
  }

  const { student, active_enrollment, fee_status, attendance_summary, recent_results, upcoming_classes, announcements, stats } = dashboard

  return (
    <div className="space-y-6">
      {/* Admin / Teacher Preview Banner & Student Switcher */}
      {isStaffOrAdmin && (
        <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 flex flex-col md:flex-row items-start md:items-center justify-between gap-3 shadow-sm">
          <div className="flex items-center gap-3">
            <span className="p-2 bg-amber-100 rounded-lg text-amber-800">
              <RefreshCw className="w-4 h-4" />
            </span>
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-amber-800">Administrator / Teacher Portal Preview</p>
              <p className="text-sm text-amber-900">
                Viewing student portal experience as: <span className="font-bold">{student.full_name}</span> ({student.admission_number})
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2 w-full md:w-auto">
            <label className="text-xs font-medium text-amber-900 whitespace-nowrap">Switch Student:</label>
            <select
              value={effectiveId || student.id}
              onChange={(e) => {
                setSelectedStudentId(Number(e.target.value))
              }}
              className="form-input text-xs py-1.5 px-3 rounded-lg border-amber-300 bg-white"
            >
              {allStudents.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.first_name} {s.last_name} ({s.admission_number})
                </option>
              ))}
            </select>
          </div>
        </div>
      )}

      {/* Student Welcome Header Card */}
      <div className="bg-gradient-to-r from-primary-800 via-primary-700 to-indigo-800 rounded-2xl p-6 text-white shadow-md relative overflow-hidden">
        <div className="relative z-10 flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            <div className="w-16 h-16 rounded-2xl bg-white/20 backdrop-blur-sm border border-white/30 flex items-center justify-center text-2xl font-bold">
              {student.first_name[0]}{student.last_name[0]}
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-2xl font-bold">{student.full_name}</h1>
                <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-500/20 text-emerald-200 border border-emerald-400/30">
                  {active_enrollment ? active_enrollment.status : 'Active'}
                </span>
              </div>
              <p className="text-primary-100 text-sm mt-0.5">
                Admission No: <span className="font-mono font-bold text-white">{student.admission_number}</span> &bull; Roll No: <span className="font-mono">{active_enrollment?.roll_number || 'N/A'}</span>
              </p>
              <p className="text-xs text-primary-200 mt-1 flex items-center gap-2">
                <span className="bg-white/15 px-2 py-0.5 rounded">{active_enrollment?.board_name || 'General Board'}</span>
                <span>&bull;</span>
                <span className="bg-white/15 px-2 py-0.5 rounded">{active_enrollment?.standard_name || 'Class X'}</span>
                <span>&bull;</span>
                <span className="bg-white/15 px-2 py-0.5 rounded font-medium">Batch: {active_enrollment?.division_name || 'Main Batch'}</span>
              </p>
            </div>
          </div>
          <div className="flex flex-wrap md:flex-col items-end gap-2 text-right">
            <span className="text-xs text-primary-200">Academic Year: {active_enrollment?.academic_year || '2024-25'}</span>
            <div className="flex items-center gap-2">
              <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white/10 backdrop-blur text-xs font-medium text-white border border-white/20">
                <Clock className="w-3.5 h-3.5 text-primary-200" /> Current Term
              </div>
              <ContextualHelpButton routePath="/student-portal" variant="pill" label="Portal Help" />
            </div>
          </div>
        </div>
      </div>

      {/* NEP 2020 Reassuring Learning Philosophy Message (Option C) */}
      <div className="bg-gradient-to-r from-indigo-50/90 via-blue-50/70 to-slate-50 border border-indigo-100/90 rounded-xl px-4 py-2.5 flex flex-col sm:flex-row sm:items-center justify-between gap-2.5 text-xs shadow-2xs">
        <div className="flex items-center gap-2.5 min-w-0">
          <span className="px-2 py-0.5 text-[10px] font-bold tracking-wider uppercase bg-indigo-600 text-white rounded-md shrink-0 shadow-2xs">
            NEP 2020 Aligned
          </span>
          <p className="text-slate-700 font-medium">
            Powered by NEP 2020-aligned competency analytics to help students master concepts, not just memorize.
          </p>
        </div>
        <button
          type="button"
          onClick={() => setShowNepModal(true)}
          className="text-[11px] font-bold text-indigo-700 hover:text-indigo-900 flex items-center gap-1 shrink-0 transition-colors self-end sm:self-auto cursor-pointer"
        >
          <span>Learn More</span>
          <ArrowUpRight className="w-3.5 h-3.5" />
        </button>
      </div>

      {/* NEP 2020 Roadmap Modal */}
      <NepRoadmapModal isOpen={showNepModal} onClose={() => setShowNepModal(false)} />

      {/* Responsive Navigation Tabs */}
      <div className="bg-white border border-gray-200 rounded-xl p-1.5 shadow-sm overflow-x-auto scrollbar-none">
        <div className="flex items-center gap-1 min-w-max">
          {PORTAL_TABS.map((tab) => {
            const Icon = tab.icon
            const isActive = activeTab === tab.id
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`flex items-center gap-2 px-4 py-2.5 rounded-lg text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-primary-700 text-white shadow-sm font-semibold'
                    : 'text-gray-600 hover:text-gray-900 hover:bg-gray-100'
                }`}
              >
                <Icon className={`w-4 h-4 ${isActive ? 'text-white' : 'text-gray-500'}`} />
                <span>{tab.label}</span>
                {tab.id === 'homework' && pendingHomeworkCount > 0 && (
                  <span className={`px-1.5 py-0.2 rounded-full text-[10px] ${isActive ? 'bg-white/20 text-white' : 'bg-rose-100 text-rose-700 font-bold'}`}>
                    {pendingHomeworkCount}
                  </span>
                )}
                {tab.id === 'materials' && stats.study_materials_count > 0 && (
                  <span className={`px-1.5 py-0.2 rounded-full text-[10px] ${isActive ? 'bg-white/20 text-white' : 'bg-primary-100 text-primary-700 font-bold'}`}>
                    {stats.study_materials_count}
                  </span>
                )}
                {tab.id === 'tests' && stats.upcoming_tests_count > 0 && (
                  <span className={`px-1.5 py-0.2 rounded-full text-[10px] ${isActive ? 'bg-white/20 text-white' : 'bg-amber-100 text-amber-700 font-bold'}`}>
                    {stats.upcoming_tests_count}
                  </span>
                )}
              </button>
            )
          })}
        </div>
      </div>

      {/* TAB CONTENT 1: HOME */}
      {activeTab === 'home' && (
        <div className="space-y-6">
          {/* Quick Metrics Cards */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="card border-l-4 border-l-emerald-500">
              <p className="text-xs text-gray-500 font-medium">Attendance Rate</p>
              <div className="flex items-baseline gap-2 mt-1">
                <span className="text-2xl font-bold text-gray-900">{attendance_summary.attendance_percentage}%</span>
                <span className="text-xs text-emerald-600 font-medium">{attendance_summary.present_days}/{attendance_summary.total_days} Days</span>
              </div>
              <div className="w-full bg-gray-100 rounded-full h-1.5 mt-2">
                <div className="bg-emerald-500 h-1.5 rounded-full" style={{ width: `${attendance_summary.attendance_percentage}%` }} />
              </div>
            </div>

            <div className="card border-l-4 border-l-blue-500">
              <p className="text-xs text-gray-500 font-medium">Fee Obligation</p>
              <div className="flex items-baseline gap-2 mt-1">
                <span className="text-xl font-bold text-gray-900">{fmt(fee_status.total_fees)}</span>
              </div>
              <p className="text-xs text-gray-500 mt-2">Paid: <span className="font-semibold text-emerald-600">{fmt(fee_status.paid_amount)}</span></p>
            </div>

            <div className="card border-l-4 border-l-amber-500">
              <p className="text-xs text-gray-500 font-medium">Outstanding Balance</p>
              <div className="flex items-baseline gap-2 mt-1">
                <span className={`text-xl font-bold ${fee_status.outstanding_balance > 0 ? 'text-amber-600' : 'text-emerald-600'}`}>
                  {fmt(fee_status.outstanding_balance)}
                </span>
              </div>
              <span className={`inline-block px-2 py-0.5 rounded text-[10px] font-semibold mt-2 ${
                fee_status.status === 'Paid' ? 'bg-emerald-100 text-emerald-800' : 'bg-amber-100 text-amber-800'
              }`}>
                {fee_status.status}
              </span>
            </div>

            <div className="card border-l-4 border-l-purple-500">
              <p className="text-xs text-gray-500 font-medium">Upcoming Schedule</p>
              <div className="flex items-baseline gap-2 mt-1">
                <span className="text-2xl font-bold text-gray-900">{upcoming_classes.length}</span>
                <span className="text-xs text-purple-600 font-medium">Sessions Today</span>
              </div>
              <p className="text-xs text-gray-500 mt-2">Study Materials: <span className="font-semibold text-gray-700">{stats.study_materials_count}</span></p>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Upcoming Classes / Timetable */}
            <div className="card lg:col-span-2 space-y-4">
              <div className="flex items-center justify-between pb-3 border-b border-gray-100">
                <div className="flex items-center gap-2">
                  <Calendar className="w-5 h-5 text-primary-700" />
                  <h3 className="font-bold text-gray-900">Today & Upcoming Classes</h3>
                </div>
                <button
                  onClick={() => setActiveTab('timetable')}
                  className="text-xs font-semibold text-primary-700 hover:text-primary-800 flex items-center gap-1"
                >
                  Full Weekly Timetable <ChevronRight className="w-3.5 h-3.5" />
                </button>
              </div>

              {upcoming_classes.length === 0 ? (
                <p className="text-sm text-gray-500 py-6 text-center">No scheduled lectures for today.</p>
              ) : (
                <div className="divide-y divide-gray-100">
                  {upcoming_classes.map((cls) => (
                    <div key={cls.id} className="py-3 flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <div className="w-10 h-10 rounded-xl bg-primary-50 text-primary-700 flex items-center justify-center font-bold text-xs">
                          {cls.start_time}
                        </div>
                        <div>
                          <p className="text-sm font-semibold text-gray-900">{cls.subject_name}</p>
                          <p className="text-xs text-gray-500 flex items-center gap-2 mt-0.5">
                            <span className="font-medium text-gray-600">{cls.day_of_week}</span>
                            <span>&bull;</span>
                            <span className="flex items-center gap-1"><Clock className="w-3 h-3" /> {cls.start_time} - {cls.end_time}</span>
                            <span>&bull;</span>
                            <span className="flex items-center gap-1"><MapPin className="w-3 h-3" /> {cls.room_number}</span>
                          </p>
                        </div>
                      </div>
                      <span className="px-2 py-0.5 rounded text-xs font-medium bg-emerald-50 text-emerald-700 border border-emerald-200">
                        Scheduled
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Announcements / Notice Board */}
            <div className="card space-y-4">
              <div className="flex items-center justify-between pb-3 border-b border-gray-100">
                <div className="flex items-center gap-2">
                  <Bell className="w-5 h-5 text-amber-600" />
                  <h3 className="font-bold text-gray-900">Notice Board</h3>
                </div>
              </div>

              {announcements.length === 0 ? (
                <p className="text-sm text-gray-500 py-6 text-center">No announcements at this time.</p>
              ) : (
                <div className="space-y-3">
                  {announcements.map((ann) => (
                    <div key={ann.id} className={`p-3 rounded-xl border ${ann.is_pinned ? 'bg-amber-50/50 border-amber-200' : 'bg-gray-50 border-gray-200'}`}>
                      <div className="flex items-center justify-between gap-2">
                        <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-white border border-gray-200 text-gray-700">
                          {ann.category}
                        </span>
                        <span className="text-[11px] text-gray-400">{ann.publish_date}</span>
                      </div>
                      <h4 className="text-xs font-bold text-gray-900 mt-1.5">{ann.title}</h4>
                      <p className="text-xs text-gray-600 mt-1 line-clamp-2">{ann.content}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Recent Test Results on Home */}
          <div className="card space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-gray-100">
              <div className="flex items-center gap-2">
                <Award className="w-5 h-5 text-primary-600" />
                <h3 className="font-bold text-gray-900">Recent Test Results</h3>
              </div>
              <button
                onClick={() => setActiveTab('tests')}
                className="text-xs font-semibold text-primary-700 hover:text-primary-800 flex items-center gap-1"
              >
                View All Results <ChevronRight className="w-3.5 h-3.5" />
              </button>
            </div>

            {recent_results.length === 0 ? (
              <p className="text-sm text-gray-500 py-6 text-center">No examination records recorded yet.</p>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {recent_results.map((res) => (
                  <div key={res.id} className="p-4 rounded-xl border border-gray-200 bg-gray-50/50 flex flex-col justify-between">
                    <div>
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-bold text-gray-700">{res.subject_name}</span>
                        <span className="px-2 py-0.5 rounded text-xs font-bold bg-primary-100 text-primary-800">
                          Grade {res.grade}
                        </span>
                      </div>
                      <p className="text-xs text-gray-500 mt-0.5">{res.exam_name} &bull; {res.exam_type}</p>
                    </div>
                    <div className="mt-4 pt-3 border-t border-gray-200 flex items-baseline justify-between">
                      <div>
                        <span className="text-xl font-bold text-gray-900">{res.marks_obtained}</span>
                        <span className="text-xs text-gray-500"> / {res.max_marks}</span>
                      </div>
                      <span className="text-xs font-semibold text-emerald-600">{res.percentage}%</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB CONTENT 2: MY CLASSES */}
      {activeTab === 'classes' && (
        <div className="space-y-6">
          <div className="card space-y-4">
            <div className="flex items-center gap-2 pb-3 border-b border-gray-100">
              <BookOpen className="w-5 h-5 text-primary-700" />
              <h3 className="font-bold text-gray-900">Enrolled Courses & Batches</h3>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {classesData?.enrollments?.map((enr: any) => (
                <div key={enr.id} className="p-5 rounded-xl border border-gray-200 bg-white shadow-sm space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="px-2.5 py-1 rounded-md text-xs font-bold bg-primary-50 text-primary-700 border border-primary-200">
                      {enr.board_name}
                    </span>
                    <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800">
                      {enr.status.toUpperCase()}
                    </span>
                  </div>
                  <div>
                    <h4 className="text-lg font-bold text-gray-900">{enr.standard_name}</h4>
                    <p className="text-sm text-gray-600">Batch Division: <span className="font-semibold">{enr.division_name}</span></p>
                    <p className="text-xs text-gray-500 mt-1">Roll Number: <span className="font-mono font-medium">{enr.roll_number}</span> &bull; Enrolled on {enr.enrollment_date}</p>
                  </div>
                  <div className="pt-3 border-t border-gray-100 flex items-center justify-between text-xs text-gray-500">
                    <span>Academic Year: {enr.academic_year}</span>
                    <span>Level: Standard {enr.standard_level}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Subjects for enrolled standard */}
          <div className="card space-y-4">
            <h3 className="font-bold text-gray-900">Curriculum Subjects</h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {classesData?.subjects?.map((sub: any) => (
                <div key={sub.id} className="p-4 rounded-xl border border-gray-200 bg-gray-50 flex items-center justify-between">
                  <div>
                    <p className="font-bold text-sm text-gray-900">{sub.name}</p>
                    <p className="text-xs text-gray-500 font-mono">Code: {sub.code || 'N/A'}</p>
                  </div>
                  <div className="text-right">
                    <span className="text-xs text-gray-500">Max Marks</span>
                    <p className="text-sm font-bold text-gray-800">{sub.max_marks}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* TAB CONTENT 3: TIMETABLE */}
      {activeTab === 'timetable' && (
        <div className="card space-y-6">
          <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-2 pb-4 border-b border-gray-100">
            <div>
              <h3 className="font-bold text-lg text-gray-900">Weekly Class Timetable</h3>
              <p className="text-xs text-gray-500">Batch: <span className="font-semibold text-primary-700">{timetableData?.batch_name || 'Standard Batch'}</span></p>
            </div>
            <div className="inline-flex items-center gap-2 text-xs font-medium text-gray-500">
              <Clock className="w-3.5 h-3.5" /> Sessions: Monday through Saturday
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'].map((day) => {
              const daySlots = timetableData?.grouped_by_day?.[day] || []
              return (
                <div key={day} className="border border-gray-200 rounded-xl overflow-hidden bg-white shadow-sm flex flex-col">
                  <div className="bg-primary-50 px-4 py-2.5 border-b border-primary-100 flex items-center justify-between">
                    <span className="font-bold text-sm text-primary-900">{day}</span>
                    <span className="text-[11px] font-semibold text-primary-700 bg-white px-2 py-0.5 rounded-full border border-primary-200">
                      {daySlots.length} lecture{daySlots.length === 1 ? '' : 's'}
                    </span>
                  </div>
                  <div className="p-3 divide-y divide-gray-100 flex-1">
                    {daySlots.length === 0 ? (
                      <p className="text-xs text-gray-400 py-6 text-center italic">No scheduled lectures</p>
                    ) : (
                      daySlots.map((slot: TimetableSlot) => (
                        <div key={slot.id} className="py-2.5 first:pt-0 last:pb-0">
                          <div className="flex items-center justify-between">
                            <span className="text-xs font-bold text-gray-900">{slot.subject_name}</span>
                            <span className="text-[11px] font-mono text-primary-700 bg-primary-50 px-1.5 py-0.5 rounded">
                              {slot.start_time} - {slot.end_time}
                            </span>
                          </div>
                          <div className="flex items-center justify-between text-[11px] text-gray-500 mt-1">
                            <span>Room: {slot.room_number}</span>
                            <span className="text-emerald-600 font-medium">Regular</span>
                          </div>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      )}

      {/* TAB CONTENT: MY HOMEWORK */}
      {activeTab === 'homework' && (
        <div className="space-y-6">
          {/* Header & Metrics */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <h2 className="text-lg font-bold text-gray-900">My Homework & Assignments</h2>
              <p className="text-xs text-gray-500">Track assigned coursework, evaluate teacher feedback, and submit solutions.</p>
            </div>
            <div className="flex items-center gap-2">
              <button
                onClick={() => refetchHomework()}
                className="btn-secondary text-xs flex items-center gap-1.5"
              >
                <RefreshCw className="w-3.5 h-3.5" /> Refresh
              </button>
            </div>
          </div>

          {/* 6 Phase 10 Student Dashboard KPIs */}
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
            <div className="card text-center border-l-4 border-l-blue-500">
              <p className="text-xs text-gray-500 font-medium">New Homework</p>
              <p className="text-2xl font-bold text-blue-700 mt-1">
                {studentHwDash?.new_homework ?? homeworkItems.filter((h) => h.status === 'assigned').length}
              </p>
            </div>
            <div className="card text-center border-l-4 border-l-amber-500">
              <p className="text-xs text-gray-500 font-medium">Due Today</p>
              <p className="text-2xl font-bold text-amber-600 mt-1">
                {studentHwDash?.due_today ?? 0}
              </p>
            </div>
            <div className="card text-center border-l-4 border-l-indigo-500">
              <p className="text-xs text-gray-500 font-medium">Upcoming</p>
              <p className="text-2xl font-bold text-indigo-700 mt-1">
                {studentHwDash?.upcoming_deadlines ??
                  homeworkItems.filter((h) => ['assigned', 'viewed', 'in_progress', 'pending'].includes(h.status)).length}
              </p>
            </div>
            <div className="card text-center border-l-4 border-l-rose-500">
              <p className="text-xs text-gray-500 font-medium">Overdue Work</p>
              <p className="text-2xl font-bold text-rose-600 mt-1">
                {studentHwDash?.overdue_work ?? homeworkItems.filter((h) => h.status === 'overdue').length}
              </p>
            </div>
            <div className="card text-center border-l-4 border-l-purple-500">
              <p className="text-xs text-gray-500 font-medium">Submitted</p>
              <p className="text-2xl font-bold text-purple-600 mt-1">
                {studentHwDash?.submitted_work ??
                  homeworkItems.filter((h) => ['submitted', 'late_submitted'].includes(h.submission_status)).length}
              </p>
            </div>
            <div className="card text-center border-l-4 border-l-emerald-500">
              <p className="text-xs text-gray-500 font-medium">Evaluated</p>
              <p className="text-2xl font-bold text-emerald-600 mt-1">
                {studentHwDash?.evaluated_work ??
                  homeworkItems.filter((h) => ['done', 'evaluated', 'checked', 'completed'].includes(h.review_status)).length}
              </p>
            </div>
          </div>

          {/* Unread Homework Notification Alerts */}
          {(hwNotifsData?.items || []).length > 0 && (
            <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-200 space-y-2">
              <div className="flex items-center justify-between text-xs font-bold text-amber-900">
                <span className="flex items-center gap-1.5">
                  <Bell className="w-4 h-4 text-amber-600" />
                  Homework Updates ({hwNotifsData?.unread_count})
                </span>
              </div>
              <div className="space-y-1.5">
                {(hwNotifsData?.items || []).slice(0, 3).map((n) => (
                  <div key={n.id} className="flex items-center justify-between gap-2 text-xs bg-white p-2 rounded-lg border border-amber-100">
                    <div>
                      <span className="font-bold text-gray-900">{n.subject}: </span>
                      <span className="text-gray-600">{n.message}</span>
                    </div>
                    <button
                      type="button"
                      onClick={async () => {
                        await homeworkApi.markNotificationRead?.(n.id)
                        refetchHwNotifs()
                        refetchStudentHwDash()
                      }}
                      className="px-2 py-1 text-[11px] font-semibold text-primary-700 hover:bg-primary-50 rounded shrink-0"
                    >
                      Mark Read
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Filter Chips */}
          <div className="flex items-center gap-2 overflow-x-auto pb-1">
            {[
              { id: 'all', label: 'All Assignments' },
              { id: 'pending', label: 'Pending & Incomplete' },
              { id: 'submitted', label: 'Submitted' },
              { id: 'checked', label: 'Checked & Graded' },
              { id: 'overdue', label: 'Overdue' },
            ].map((f) => (
              <button
                key={f.id}
                onClick={() => setHomeworkFilter(f.id)}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold whitespace-nowrap transition-colors ${
                  homeworkFilter === f.id
                    ? 'bg-primary-700 text-white shadow-sm'
                    : 'bg-white border border-gray-200 text-gray-600 hover:bg-gray-50'
                }`}
              >
                {f.label}
              </button>
            ))}
          </div>

          {/* Assignments List */}
          {isLoadingHomework ? (
            <div className="card text-center py-12">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-700 mx-auto" />
              <p className="mt-3 text-xs text-gray-500">Loading assignments...</p>
            </div>
          ) : homeworkItems.length === 0 ? (
            <div className="card text-center py-12">
              <FileCheck className="w-12 h-12 text-gray-300 mx-auto mb-3" />
              <p className="text-sm font-semibold text-gray-800">No Homework Found</p>
              <p className="text-xs text-gray-500 mt-1">
                {homeworkFilter === 'all'
                  ? 'No homework assignments have been issued to your batch yet.'
                  : `No assignments matching filter "${homeworkFilter}".`}
              </p>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {homeworkItems.map((hw) => {
                const isOverdue =
                  hw.status === 'overdue' ||
                  (new Date(`${hw.due_date}T${hw.due_time || '23:59'}`) < new Date() &&
                    !['submitted', 'late_submitted', 'checked', 'completed', 'evaluated', 'excused'].includes(hw.status))
                const isPhysical = hw.submission_method === 'physical_notebook' || hw.submission_method === 'in_class'
                const alreadySubmitted = hw.submission_status === 'submitted' || hw.submission_status === 'late'
                const canResubmit = alreadySubmitted && (hw.allow_resubmission !== false) && hw.status !== 'closed'
                const canSubmit =
                  !isPhysical &&
                  (
                    ['assigned', 'viewed', 'in_progress', 'pending', 'resubmit_required', 'returned', 'reopened', 'overdue'].includes(hw.status) ||
                    canResubmit
                  ) &&
                  (!isOverdue || hw.allow_late_submissions)
                const allReferenceAttachments = [
                  ...(hw.attachments || []),
                  ...(hw.custom_attachments || []),
                ]

                return (
                  <div
                    key={hw.record_id}
                    className="card flex flex-col justify-between border-slate-200 hover:shadow-md transition-shadow"
                  >
                    <div className="space-y-3">
                      {/* Top Header */}
                      <div className="flex items-start justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-primary-100 text-primary-800">
                            {hw.subject_name}
                          </span>
                          {hw.assignment_type && (
                            <span className="px-2 py-0.5 rounded text-[10px] font-semibold uppercase bg-indigo-50 text-indigo-700">
                              {hw.assignment_type.replace('_', ' ')}
                            </span>
                          )}
                          <span className="font-mono text-xs font-semibold text-gray-600">
                            {hw.assignment_code}
                          </span>
                        </div>
                        <span
                          className={`px-2.5 py-0.5 rounded-full text-xs font-semibold capitalize ${
                            ['checked', 'completed', 'evaluated'].includes(hw.status)
                              ? 'bg-emerald-100 text-emerald-800'
                              : ['submitted', 'late_submitted'].includes(hw.status)
                              ? 'bg-purple-100 text-purple-800'
                              : ['resubmit_required', 'returned'].includes(hw.status)
                              ? 'bg-amber-100 text-amber-800'
                              : isOverdue
                              ? 'bg-rose-100 text-rose-800'
                              : 'bg-blue-100 text-blue-800'
                          }`}
                        >
                          {hw.status.replace('_', ' ')}
                        </span>
                      </div>

                      {/* Title & Topic */}
                      <div>
                        <h3 className="font-bold text-gray-900 text-base">{hw.title}</h3>
                        {(hw.chapter || hw.topic || hw.estimated_duration_minutes) && (
                          <p className="text-xs text-gray-500 mt-0.5">
                            {hw.chapter && <span>Chapter: {hw.chapter}</span>}
                            {hw.chapter && hw.topic && <span> &bull; </span>}
                            {hw.topic && <span>Topic: {hw.topic}</span>}
                            {hw.estimated_duration_minutes && <span> &bull; ~{hw.estimated_duration_minutes} mins</span>}
                          </p>
                        )}
                      </div>

                      {/* Description & Instructions */}
                      {hw.instructions && (
                        <div className="p-2.5 rounded-lg bg-gray-50 border border-gray-100 text-xs text-gray-700">
                          <p className="font-semibold text-gray-900 mb-0.5">Instructions:</p>
                          <p className="whitespace-pre-line">{hw.instructions}</p>
                        </div>
                      )}

                      {/* Downloadable Reference Attachments */}
                      {allReferenceAttachments.length > 0 && (
                        <div className="flex flex-wrap gap-1.5">
                          {allReferenceAttachments.map((att, idx) => (
                            <a
                              key={idx}
                              href={
                                typeof homeworkApi.getDownloadUrl === 'function'
                                  ? homeworkApi.getDownloadUrl(att.file_url)
                                  : att.file_url
                              }
                              target="_blank"
                              rel="noreferrer"
                              onClick={() => homeworkApi.markViewed?.(hw.record_id).catch(() => {})}
                              className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-primary-50 text-xs font-semibold text-primary-700 border border-slate-200"
                            >
                              <Download className="w-3 h-3" />
                              <span>{att.title || `Attachment ${idx + 1}`}</span>
                            </a>
                          ))}
                        </div>
                      )}

                      {/* Submission Method Banner */}
                      <div className="text-xs">
                        {isPhysical ? (
                          <div className="p-2 rounded-lg bg-amber-50/80 border border-amber-200 text-amber-800 flex items-center gap-2">
                            <BookOpen className="w-4 h-4 shrink-0 text-amber-600" />
                            <span>Physical Notebook: Show complete homework to teacher in class.</span>
                          </div>
                        ) : (
                          <div className="p-2 rounded-lg bg-indigo-50/80 border border-indigo-200 text-indigo-800 flex items-center gap-2">
                            <Upload className="w-4 h-4 shrink-0 text-indigo-600" />
                            <span>Digital Submission: Upload files or enter written response.</span>
                          </div>
                        )}
                      </div>

                      {/* Metadata Details */}
                      <div className="grid grid-cols-2 gap-2 text-xs text-gray-600 pt-1">
                        <div>
                          <span className="text-gray-400 block text-[10px] uppercase font-bold">Teacher</span>
                          <span className="font-medium text-gray-800">{hw.teacher_name}</span>
                        </div>
                        <div>
                          <span className="text-gray-400 block text-[10px] uppercase font-bold">Max Marks</span>
                          <span className="font-medium text-gray-800">{hw.max_marks ? `${hw.max_marks} Marks` : 'Ungraded'}</span>
                        </div>
                        <div className="col-span-2">
                          <span className="text-gray-400 block text-[10px] uppercase font-bold">Due Date & Time</span>
                          <span className={`font-semibold ${isOverdue ? 'text-rose-600 font-bold' : 'text-gray-800'}`}>
                            {hw.due_date} at {hw.due_time || '23:59'}
                            {isOverdue && ' (Overdue)'}
                          </span>
                        </div>
                      </div>

                      {/* Feedback & Grading Section */}
                      {(['done', 'evaluated', 'checked', 'returned'].includes(hw.review_status) || hw.marks_obtained !== null || hw.teacher_remarks) && (
                        <div className="p-3 rounded-xl border border-emerald-200 bg-emerald-50/60 space-y-1.5">
                          <div className="flex items-center justify-between">
                            <span className="text-xs font-bold text-emerald-900">Teacher Evaluation</span>
                            {hw.marks_obtained !== null && (
                              <span className="px-2 py-0.5 rounded text-xs font-bold bg-emerald-600 text-white">
                                {hw.marks_obtained}{hw.max_marks ? ` / ${hw.max_marks}` : ''} Marks
                              </span>
                            )}
                          </div>
                          {hw.teacher_remarks && (
                            <p className="text-xs text-emerald-800 italic">
                              &ldquo;{hw.teacher_remarks}&rdquo;
                            </p>
                          )}
                          {(hw.teacher_feedback_attachments || []).length > 0 && (
                            <div className="flex flex-wrap gap-1.5 pt-1">
                              {(hw.teacher_feedback_attachments || []).map((fa, idx) => (
                                <a
                                  key={idx}
                                  href={
                                    typeof homeworkApi.getDownloadUrl === 'function'
                                      ? homeworkApi.getDownloadUrl(fa.file_url)
                                      : fa.file_url
                                  }
                                  target="_blank"
                                  rel="noreferrer"
                                  className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-white text-[11px] font-semibold text-emerald-800 border border-emerald-200"
                                >
                                  <Download className="w-3 h-3" /> {fa.title || 'Feedback File'}
                                </a>
                              ))}
                            </div>
                          )}
                          {hw.resubmission_count > 0 && (
                            <p className="text-[10px] text-emerald-700">Resubmissions: {hw.resubmission_count}</p>
                          )}
                        </div>
                      )}

                      {/* Student's Submitted Content (versioned) */}
                      {(hw.submission_status === 'submitted' || hw.submission_status === 'late') && (hw.submission_text || (hw.submission_files && hw.submission_files.length > 0)) && (
                        <div className="p-2.5 rounded-lg bg-gray-50 border border-gray-200 text-xs space-y-1.5">
                          <div className="flex items-center justify-between">
                            <span className="font-semibold text-gray-800">
                              Your Submitted Work {hw.submission_version ? `(v${hw.submission_version})` : ''}:
                            </span>
                            {hw.submission_time && (
                              <span className="text-[10px] text-gray-400">{new Date(hw.submission_time).toLocaleString()}</span>
                            )}
                          </div>
                          {hw.submission_text && (
                            <p className="text-gray-700 bg-white p-2 rounded border border-gray-100">{hw.submission_text}</p>
                          )}
                          {hw.submission_files?.map((f, i) => (
                            <div key={i} className="flex items-center gap-1.5 text-primary-700 font-medium">
                              <Paperclip className="w-3.5 h-3.5" />
                              <a
                                href={
                                  typeof homeworkApi.getDownloadUrl === 'function'
                                    ? homeworkApi.getDownloadUrl(f.file_url)
                                    : f.file_url
                                }
                                target="_blank"
                                rel="noreferrer"
                                className="underline hover:text-primary-900"
                              >
                                {f.file_name || `Attachment ${i + 1}`}
                              </a>
                            </div>
                          ))}
                          {hw.submission_history && hw.submission_history.length > 1 && (
                            <details className="text-[11px] text-gray-600 pt-1">
                              <summary className="cursor-pointer font-semibold text-indigo-700">
                                Version History ({hw.submission_history.length} submissions)
                              </summary>
                              <div className="mt-1 space-y-1 pl-2">
                                {hw.submission_history.map((v, idx) => (
                                  <div key={idx} className="bg-white p-1.5 rounded border border-gray-100">
                                    <strong>v{v.version}</strong> &bull; {new Date(v.submitted_at).toLocaleString()}
                                    {v.is_late && ' (Late)'}
                                  </div>
                                ))}
                              </div>
                            </details>
                          )}
                        </div>
                      )}
                    </div>

                    {/* Card Footer Actions */}
                    <div className="pt-4 border-t border-gray-100 flex items-center justify-between mt-3">
                      <span className="text-[11px] text-gray-400">
                        {hw.submission_time ? `Submitted ${new Date(hw.submission_time).toLocaleDateString()}` : hw.viewed_at ? 'Viewed' : 'Not submitted yet'}
                      </span>
                      {canSubmit && (
                        <button
                          onClick={() => {
                            homeworkApi.markViewed?.(hw.record_id).catch(() => {})
                            setSelectedHwForSubmission(hw)
                            setSubmitText(hw.submission_text || '')
                            setUploadedSubmissionFiles(hw.submission_files || [])
                            setSubmitFileName('')
                            setSubmitFileUrl('')
                          }}
                          className="px-3 py-1.5 rounded-lg bg-primary-700 hover:bg-primary-800 text-white text-xs font-semibold flex items-center gap-1.5 shadow-sm transition"
                        >
                          <Send className="w-3.5 h-3.5" />
                          {hw.status === 'resubmit_required' || hw.status === 'returned' || alreadySubmitted
                            ? 'Resubmit Homework'
                            : 'Submit Solution'}
                        </button>
                      )}
                    </div>
                  </div>
                )
              })}
            </div>
          )}
        </div>
      )}

      {/* TAB CONTENT 4: ATTENDANCE */}
      {activeTab === 'attendance' && (
        <div className="space-y-6">
          {/* Header & Month Navigation */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <h2 className="text-lg font-bold text-gray-900">Real-Time Attendance Calendar & Absentee Log</h2>
              <p className="text-xs text-gray-500">Track daily classroom presence, examine monthly streaks, and audit excused absences.</p>
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => {
                  if (selectedAttendanceMonth === 1) {
                    setSelectedAttendanceMonth(12)
                    setSelectedAttendanceYear((y) => y - 1)
                  } else {
                    setSelectedAttendanceMonth((m) => m - 1)
                  }
                }}
                className="btn-secondary text-xs px-2.5 py-1.5 flex items-center gap-1"
              >
                <ChevronLeft className="w-3.5 h-3.5" /> Prev Month
              </button>
              <span className="px-3 py-1.5 bg-white border border-gray-200 rounded-lg text-xs font-bold text-gray-800 shadow-sm min-w-[130px] text-center">
                {attendanceData?.month_name || 'Month'} {attendanceData?.year || selectedAttendanceYear}
              </span>
              <button
                type="button"
                onClick={() => {
                  if (selectedAttendanceMonth === 12) {
                    setSelectedAttendanceMonth(1)
                    setSelectedAttendanceYear((y) => y + 1)
                  } else {
                    setSelectedAttendanceMonth((m) => m + 1)
                  }
                }}
                className="btn-secondary text-xs px-2.5 py-1.5 flex items-center gap-1"
              >
                Next Month <ChevronRight className="w-3.5 h-3.5" />
              </button>
              <button
                type="button"
                onClick={() => refetchAttendance()}
                className="btn-secondary text-xs p-2"
                title="Refresh Attendance"
              >
                <RefreshCw className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>

          {/* 5 KPI Cards */}
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
            <div className="card text-center border-l-4 border-l-emerald-500">
              <p className="text-xs text-gray-500 font-medium">Overall Attendance</p>
              <p className="text-2xl font-bold text-emerald-600 mt-1">
                {attendanceData?.summary.attendance_percentage ?? 100}%
              </p>
            </div>
            <div className="card text-center border-l-4 border-l-blue-500">
              <p className="text-xs text-gray-500 font-medium">Monthly Rate</p>
              <p className="text-2xl font-bold text-blue-700 mt-1">
                {attendanceData?.summary.monthly_percentage ?? 100}%
              </p>
            </div>
            <div className="card text-center border-l-4 border-l-green-500">
              <p className="text-xs text-gray-500 font-medium">Present Days</p>
              <p className="text-2xl font-bold text-green-700 mt-1">
                {attendanceData?.summary.monthly_present ?? attendanceData?.summary.present_days ?? 0}
              </p>
            </div>
            <div className="card text-center border-l-4 border-l-rose-500">
              <p className="text-xs text-gray-500 font-medium">Absent Days</p>
              <p className="text-2xl font-bold text-rose-600 mt-1">
                {attendanceData?.summary.monthly_absent ?? attendanceData?.summary.absent_days ?? 0}
              </p>
            </div>
            <div className="card text-center border-l-4 border-l-amber-500">
              <p className="text-xs text-gray-500 font-medium">Late / Excused</p>
              <p className="text-2xl font-bold text-amber-600 mt-1">
                {(attendanceData?.summary.monthly_late ?? 0) + (attendanceData?.summary.monthly_excused ?? 0)}
              </p>
            </div>
          </div>

          {/* VISUAL MONTHLY CALENDAR GRID */}
          <div className="card space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-3 border-b border-gray-100">
              <div className="flex items-center gap-2">
                <Calendar className="w-5 h-5 text-primary-700" />
                <h3 className="font-bold text-gray-900">
                  {attendanceData?.month_name || 'Monthly'} {attendanceData?.year || selectedAttendanceYear} Attendance Register
                </h3>
              </div>
              {/* Legend */}
              <div className="flex flex-wrap items-center gap-2 text-[11px] text-gray-600">
                <span className="flex items-center gap-1"><span className="w-2.5 h-2.5 rounded-full bg-emerald-500"></span> Present</span>
                <span className="flex items-center gap-1"><span className="w-2.5 h-2.5 rounded-full bg-rose-500"></span> Absent</span>
                <span className="flex items-center gap-1"><span className="w-2.5 h-2.5 rounded-full bg-amber-500"></span> Late</span>
                <span className="flex items-center gap-1"><span className="w-2.5 h-2.5 rounded-full bg-indigo-500"></span> Excused</span>
                <span className="flex items-center gap-1"><span className="w-2.5 h-2.5 rounded-full bg-slate-300"></span> Holiday / Weekend</span>
              </div>
            </div>

            <div className="grid grid-cols-7 gap-2">
              {['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].map((dayName) => (
                <div key={dayName} className="text-center font-bold text-xs text-gray-500 py-1 uppercase tracking-wider">
                  {dayName}
                </div>
              ))}
              {attendanceData?.calendar_days?.map((cDay) => {
                const isPresent = cDay.status === 'present'
                const isAbsent = cDay.status === 'absent'
                const isLate = cDay.status === 'late'
                const isExcused = cDay.status === 'excused'
                const isWeekend = cDay.status === 'weekend' || cDay.is_weekend
                const isUpcoming = cDay.status === 'upcoming'

                return (
                  <div
                    key={cDay.day}
                    className={`p-2.5 rounded-xl border flex flex-col justify-between min-h-[70px] transition-all ${
                      isPresent
                        ? 'bg-emerald-50/70 border-emerald-200 text-emerald-900'
                        : isAbsent
                        ? 'bg-rose-50 border-rose-200 text-rose-900 shadow-sm'
                        : isLate
                        ? 'bg-amber-50 border-amber-200 text-amber-900'
                        : isExcused
                        ? 'bg-indigo-50 border-indigo-200 text-indigo-900'
                        : isWeekend
                        ? 'bg-slate-50 border-slate-200 text-slate-500'
                        : isUpcoming
                        ? 'bg-gray-50/50 border-dashed border-gray-200 text-gray-400'
                        : 'bg-white border-gray-100 text-gray-600'
                    }`}
                    title={`${cDay.date}: ${cDay.remarks}`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold">{cDay.day}</span>
                      {isPresent && <CheckCircle className="w-3.5 h-3.5 text-emerald-600" />}
                      {isAbsent && <XCircle className="w-3.5 h-3.5 text-rose-600" />}
                      {isLate && <Clock className="w-3.5 h-3.5 text-amber-600" />}
                      {isExcused && <Award className="w-3.5 h-3.5 text-indigo-600" />}
                    </div>
                    <div className="mt-1">
                      <span className={`text-[10px] font-bold uppercase px-1.5 py-0.5 rounded ${
                        isPresent ? 'bg-emerald-100 text-emerald-800' :
                        isAbsent ? 'bg-rose-100 text-rose-800' :
                        isLate ? 'bg-amber-100 text-amber-800' :
                        isExcused ? 'bg-indigo-100 text-indigo-800' :
                        isWeekend ? 'bg-slate-200 text-slate-700' : 'bg-gray-100 text-gray-500'
                      }`}>
                        {cDay.status}
                      </span>
                    </div>
                  </div>
                )
              })}
            </div>
          </div>

          {/* ABSENTEE LOG & EXCUSES */}
          <div className="card space-y-4">
            <div className="flex items-center gap-2 pb-3 border-b border-gray-100">
              <AlertTriangle className="w-5 h-5 text-rose-600" />
              <div>
                <h3 className="font-bold text-gray-900">Absentee Log &amp; Leave Notices</h3>
                <p className="text-xs text-gray-500">Record of missed classroom sessions and parental acknowledgements.</p>
              </div>
            </div>
            {(!attendanceData?.absentee_log || attendanceData.absentee_log.length === 0) ? (
              <div className="p-6 text-center text-sm text-emerald-700 bg-emerald-50 rounded-xl border border-emerald-100">
                <CheckCircle2 className="w-6 h-6 mx-auto mb-1 text-emerald-600" />
                <p className="font-bold">Perfect Attendance Recorded</p>
                <p className="text-xs text-emerald-600 mt-0.5">No unauthorized absent marks logged for this student.</p>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-gray-200 text-xs font-semibold text-gray-500 uppercase">
                      <th className="py-2.5 px-3">Absent Date</th>
                      <th className="py-2.5 px-3">Status</th>
                      <th className="py-2.5 px-3">Reason / Remarks</th>
                      <th className="py-2.5 px-3">Guardian Notice</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {attendanceData.absentee_log.map((item) => (
                      <tr key={item.id} className="hover:bg-gray-50">
                        <td className="py-2.5 px-3 font-mono font-bold text-rose-700">{item.date}</td>
                        <td className="py-2.5 px-3">
                          <span className="px-2 py-0.5 rounded text-xs font-bold uppercase bg-rose-100 text-rose-800">
                            {item.status}
                          </span>
                        </td>
                        <td className="py-2.5 px-3 text-xs text-gray-700 font-medium">{item.remarks}</td>
                        <td className="py-2.5 px-3">
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-bold bg-blue-50 text-blue-700 border border-blue-200">
                            <CheckCircle2 className="w-3 h-3 text-blue-600" /> Parent Notified
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {/* Dated Attendance History */}
          <div className="card space-y-4">
            <h3 className="font-bold text-gray-900">Dated Attendance History Log</h3>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-gray-200 text-xs font-semibold text-gray-500 uppercase">
                    <th className="py-2.5 px-3">Date</th>
                    <th className="py-2.5 px-3">Status</th>
                    <th className="py-2.5 px-3">Remarks</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {attendanceData?.records?.map((rec: any) => (
                    <tr key={rec.id} className="hover:bg-gray-50">
                      <td className="py-2.5 px-3 font-medium text-gray-900">{rec.date}</td>
                      <td className="py-2.5 px-3">
                        <span className={`px-2 py-0.5 rounded text-xs font-bold uppercase ${
                          rec.status === 'present' ? 'bg-green-100 text-green-800' :
                          rec.status === 'absent' ? 'bg-red-100 text-red-800' : 'bg-amber-100 text-amber-800'
                        }`}>
                          {rec.status}
                        </span>
                      </td>
                      <td className="py-2.5 px-3 text-gray-500 text-xs">{rec.remarks || 'Regular Attendance'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* TAB CONTENT 5: TESTS & RESULTS */}
      {activeTab === 'tests' && (
        <div className="space-y-6">
          {/* Upcoming Tests */}
          <div className="card space-y-4">
            <div className="flex items-center gap-2 pb-3 border-b border-gray-100">
              <Award className="w-5 h-5 text-primary-700" />
              <h3 className="font-bold text-gray-900">Upcoming Examinations & Unit Tests</h3>
            </div>
            {testsData?.upcoming_tests?.length === 0 ? (
              <p className="text-sm text-gray-500 py-4 text-center">No upcoming examinations scheduled.</p>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {testsData?.upcoming_tests?.map((t: any) => (
                  <div key={t.id} className="p-4 rounded-xl border border-primary-200 bg-primary-50/40 flex items-center justify-between">
                    <div>
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase bg-primary-100 text-primary-800">
                        {t.exam_type}
                      </span>
                      <h4 className="font-bold text-gray-900 mt-1">{t.name}</h4>
                      <p className="text-xs text-gray-500 mt-0.5">Start Date: <span className="font-medium text-gray-700">{t.start_date || 'TBA'}</span></p>
                    </div>
                    <div className="text-right">
                      <span className="text-xs text-gray-500">Max Marks</span>
                      <p className="text-lg font-bold text-gray-900">{t.max_marks}</p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* OFFICIAL MULTI-CURRICULUM REPORT CARD DOSSIERS */}
          <div className="card space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-gray-100">
              <div className="flex items-center gap-2">
                <Trophy className="w-5 h-5 text-amber-600" />
                <div>
                  <h3 className="font-bold text-gray-900">Official Multi-Curriculum Report Card Dossiers</h3>
                  <p className="text-xs text-gray-500">Official terminal transcripts with letter grades, GPA, division rank, and printable layouts.</p>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <label className="text-xs font-medium text-gray-600">Grading Scale:</label>
                <select
                  value={reportCardScale}
                  onChange={(e) => setReportCardScale(e.target.value)}
                  className="form-select text-xs py-1 px-2.5 rounded-lg border-gray-200 font-medium"
                >
                  <option value="STANDARD_6_POINT">Standard 6-Point (A+ to F)</option>
                  <option value="CBSE_9_POINT">CBSE 9-Point (A1 to E2)</option>
                  <option value="ICSE_PERCENTAGE">ICSE Percentage Scale</option>
                  <option value="HSC_GRADE">Higher Secondary 7-Point</option>
                </select>
                <button
                  type="button"
                  onClick={() => refetchReportCards()}
                  className="btn-secondary text-xs p-1.5"
                  title="Refresh Report Cards"
                >
                  <RefreshCw className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>

            {(!reportCardsData?.report_cards || reportCardsData.report_cards.length === 0) ? (
              <p className="text-sm text-gray-500 py-4 text-center">No examination report cards compiled yet for this academic year.</p>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {reportCardsData.report_cards.map((rc: any) => (
                  <div key={rc.examination.id} className="p-4 rounded-xl border border-primary-100 bg-gradient-to-br from-primary-50/30 to-white space-y-3 shadow-sm hover:shadow-md transition-all">
                    <div className="flex items-start justify-between">
                      <div>
                        <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase bg-primary-100 text-primary-800">
                          {rc.examination.exam_type}
                        </span>
                        <h4 className="font-bold text-gray-900 mt-1">{rc.examination.name}</h4>
                        <p className="text-xs text-gray-500">{rc.examination.start_date || 'Current Session'}</p>
                      </div>
                      <span className="px-2.5 py-1 rounded-lg text-sm font-bold bg-emerald-100 text-emerald-800 border border-emerald-200">
                        Grade {rc.summary.grade}
                      </span>
                    </div>

                    <div className="grid grid-cols-3 gap-2 py-2 px-3 bg-white rounded-lg border border-gray-100 text-center">
                      <div>
                        <p className="text-[10px] text-gray-400 font-medium">Marks</p>
                        <p className="text-xs font-bold text-gray-900 font-mono mt-0.5">
                          {rc.summary.total_obtained}/{rc.summary.total_max_marks}
                        </p>
                      </div>
                      <div>
                        <p className="text-[10px] text-gray-400 font-medium">Percentage</p>
                        <p className="text-xs font-bold text-emerald-700 mt-0.5">{rc.summary.percentage}%</p>
                      </div>
                      <div>
                        <p className="text-[10px] text-gray-400 font-medium">GPA</p>
                        <p className="text-xs font-bold text-indigo-700 mt-0.5">{rc.summary.gpa ?? 'N/A'}</p>
                      </div>
                    </div>

                    <div className="flex items-center justify-between pt-1">
                      <span className="text-[11px] font-medium text-gray-500">
                        Rank: <span className="font-bold text-gray-800">{rc.summary.class_rank || 'Top 10%'}</span>
                      </span>
                      <button
                        type="button"
                        onClick={() => setSelectedReportCardExamId(rc.examination.id)}
                        className="btn-primary text-xs py-1.5 px-3 flex items-center gap-1.5"
                      >
                        <FileText className="w-3.5 h-3.5" /> View Dossier
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Result History */}
          <div className="card space-y-4">
            <h3 className="font-bold text-gray-900">Completed Test Marks & Grades</h3>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-gray-200 text-xs font-semibold text-gray-500 uppercase">
                    <th className="py-2.5 px-3">Examination</th>
                    <th className="py-2.5 px-3">Subject</th>
                    <th className="py-2.5 px-3">Marks Obtained</th>
                    <th className="py-2.5 px-3">Max Marks</th>
                    <th className="py-2.5 px-3">Percentage</th>
                    <th className="py-2.5 px-3">Grade</th>
                    <th className="py-2.5 px-3">Remarks</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {testsData?.results?.map((res: any) => (
                    <tr key={res.id} className="hover:bg-gray-50">
                      <td className="py-2.5 px-3 font-medium text-gray-900">{res.exam_name}</td>
                      <td className="py-2.5 px-3 text-gray-700 font-semibold">{res.subject_name}</td>
                      <td className="py-2.5 px-3 font-mono font-bold text-gray-900">{res.marks_obtained}</td>
                      <td className="py-2.5 px-3 font-mono text-gray-500">{res.max_marks}</td>
                      <td className="py-2.5 px-3 text-emerald-600 font-semibold">{res.percentage}%</td>
                      <td className="py-2.5 px-3">
                        <span className="px-2 py-0.5 rounded text-xs font-bold bg-primary-100 text-primary-800">
                          {res.grade}
                        </span>
                      </td>
                      <td className="py-2.5 px-3 text-xs text-gray-500">{res.remarks || 'Pass'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* TAB CONTENT 6: FEES */}
      {activeTab === 'fees' && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
            <div className="card text-center">
              <p className="text-xs text-gray-500">Original Assessed Fee</p>
              <p className="text-lg font-bold text-gray-900 mt-1">
                {fmt((feesData?.summary as any)?.original_fee ?? feesData?.summary?.total_fees ?? 0)}
              </p>
            </div>
            <div className="card text-center">
              <p className="text-xs text-gray-500">Approved Benefits</p>
              <p className="text-lg font-bold text-indigo-700 mt-1">
                {fmt((feesData?.summary as any)?.approved_benefits ?? 0)}
              </p>
              {((feesData?.summary as any)?.approved_unapplied ?? 0) > 0 && (
                <p className="text-[10px] text-amber-700 font-semibold mt-0.5">
                  Unapplied: {fmt((feesData?.summary as any)?.approved_unapplied)}
                </p>
              )}
            </div>
            <div className="card text-center">
              <p className="text-xs text-gray-500">Applied Concessions &amp; Scholarships</p>
              <p className="text-lg font-bold text-emerald-700 mt-1">
                {fmt((feesData?.summary as any)?.applied_concessions ?? 0)}
              </p>
              <p className="text-[10px] text-gray-400 mt-0.5">
                Waivers: {fmt((feesData?.summary as any)?.fee_waivers ?? 0)} · Sch: {fmt((feesData?.summary as any)?.scholarships ?? 0)}
              </p>
            </div>
            <div className="card text-center">
              <p className="text-xs text-gray-500">Net Paid</p>
              <p className="text-lg font-bold text-green-600 mt-1">{fmt(feesData?.summary?.paid_amount || 0)}</p>
              {((feesData?.summary as any)?.refunds_completed ?? 0) > 0 && (
                <p className="text-[10px] text-rose-600 mt-0.5">
                  Refunded: {fmt((feesData?.summary as any)?.refunds_completed)}
                </p>
              )}
            </div>
            <div className="card text-center">
              <p className="text-xs text-gray-500">Outstanding Balance</p>
              <p className="text-lg font-bold text-red-600 mt-1">{fmt(feesData?.summary?.outstanding_balance || 0)}</p>
              <p className="text-[10px] text-gray-500 mt-0.5">Net Fee: {fmt(feesData?.summary?.total_fees || 0)}</p>
            </div>
          </div>

          {/* Student Benefits, Waivers & Approval History */}
          {Array.isArray((feesData as any)?.benefits) && (feesData as any).benefits.length > 0 && (
            <div className="card space-y-3">
              <h3 className="font-bold text-gray-900">Concessions, Fee Waivers &amp; Scholarship Statement</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-gray-200 text-gray-500 uppercase font-semibold">
                      <th className="py-2 px-3">Ref #</th>
                      <th className="py-2 px-3">Scheme / Title</th>
                      <th className="py-2 px-3">Classification</th>
                      <th className="py-2 px-3 text-right">Approved</th>
                      <th className="py-2 px-3 text-right">Applied</th>
                      <th className="py-2 px-3">Status</th>
                      <th className="py-2 px-3">Remarks</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {(feesData as any).benefits.map((b: any) => (
                      <tr key={b.id} className="hover:bg-gray-50">
                        <td className="py-2 px-3 font-mono font-semibold text-primary-700">{b.application_number}</td>
                        <td className="py-2 px-3 font-semibold text-gray-900">{b.concession_name}</td>
                        <td className="py-2 px-3 capitalize text-gray-600">{String(b.benefit_type || 'fee_concession').replace(/_/g, ' ')}</td>
                        <td className="py-2 px-3 text-right font-semibold">{fmt(b.approved_amount)}</td>
                        <td className="py-2 px-3 text-right font-bold text-emerald-700">{fmt(b.applied_amount)}</td>
                        <td className="py-2 px-3">
                          <StatusBadge status={b.status} />
                        </td>
                        <td className="py-2 px-3 text-gray-500">{b.remarks || '—'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Fee Invoices */}
          <div className="card space-y-4">
            <div className="flex items-center justify-between pb-2 border-b border-gray-100">
              <h3 className="font-bold text-gray-900">Fee Invoices &amp; Installments</h3>
              <span className="text-xs text-gray-500">Self-service online fee settlement with instant voucher generation</span>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-gray-200 text-xs font-semibold text-gray-500 uppercase">
                    <th className="py-2.5 px-3">Invoice No</th>
                    <th className="py-2.5 px-3">Date</th>
                    <th className="py-2.5 px-3">Total Amount</th>
                    <th className="py-2.5 px-3">Paid Amount</th>
                    <th className="py-2.5 px-3">Balance</th>
                    <th className="py-2.5 px-3">Status</th>
                    <th className="py-2.5 px-3 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {feesData?.invoices?.map((inv: any) => {
                    const balance = Number(inv.outstanding_amount || 0)
                    return (
                      <tr key={inv.id} className="hover:bg-gray-50">
                        <td className="py-2.5 px-3 font-mono font-semibold text-primary-700">{inv.invoice_number}</td>
                        <td className="py-2.5 px-3 text-gray-600">{inv.issue_date}</td>
                        <td className="py-2.5 px-3 font-bold text-gray-900">{fmt(inv.net_amount)}</td>
                        <td className="py-2.5 px-3 text-green-600 font-semibold">{fmt(inv.paid_amount)}</td>
                        <td className="py-2.5 px-3 text-red-600 font-semibold">{fmt(inv.outstanding_amount)}</td>
                        <td className="py-2.5 px-3">
                          <StatusBadge status={inv.status} />
                        </td>
                        <td className="py-2.5 px-3 text-right">
                          {balance > 0 ? (
                            <button
                              type="button"
                              onClick={() => {
                                setSelectedInvoiceForPayment(inv)
                                setPayAmount(balance)
                                setPayMethod('online_upi')
                                setPayNotes('')
                              }}
                              className="btn-primary text-xs py-1 px-3 inline-flex items-center gap-1.5 shadow-sm"
                            >
                              <CreditCard className="w-3.5 h-3.5" /> Pay Online
                            </button>
                          ) : (
                            <span className="text-xs font-bold text-emerald-600 inline-flex items-center gap-1">
                              <CheckCircle2 className="w-3.5 h-3.5" /> Settled
                            </span>
                          )}
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          </div>

          {/* Payments & Receipts */}
          <div className="card space-y-4">
            <h3 className="font-bold text-gray-900">Payment Transactions &amp; Authorized Receipts</h3>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-gray-200 text-xs font-semibold text-gray-500 uppercase">
                    <th className="py-2.5 px-3">Receipt No</th>
                    <th className="py-2.5 px-3">Payment Date</th>
                    <th className="py-2.5 px-3">Payment Mode</th>
                    <th className="py-2.5 px-3">Reference</th>
                    <th className="py-2.5 px-3 text-right">Amount</th>
                    <th className="py-2.5 px-3 text-right">Receipt Voucher</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {feesData?.payments?.map((pmt: any) => (
                    <tr key={pmt.id} className="hover:bg-gray-50">
                      <td className="py-2.5 px-3 font-mono font-semibold text-primary-700">{pmt.receipt_number}</td>
                      <td className="py-2.5 px-3 text-gray-600">{pmt.payment_date}</td>
                      <td className="py-2.5 px-3 uppercase text-xs font-medium text-gray-700">{pmt.payment_method}</td>
                      <td className="py-2.5 px-3 font-mono text-xs text-gray-500">{pmt.transaction_reference}</td>
                      <td className="py-2.5 px-3 text-right font-bold text-emerald-700">{fmt(pmt.amount)}</td>
                      <td className="py-2.5 px-3 text-right">
                        <button
                          type="button"
                          onClick={() => handleViewReceiptVoucher(pmt.receipt_number || pmt.id)}
                          className="btn-secondary text-xs py-1 px-2.5 inline-flex items-center gap-1"
                        >
                          <Printer className="w-3.5 h-3.5" /> View Voucher
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="p-3 bg-gray-50 rounded-lg text-xs text-gray-500 flex items-center gap-2">
              <AlertCircle className="w-4 h-4 text-gray-400 flex-shrink-0" />
              <span>All payment transactions and receipts are verified by the institute administration. For payment assistance, please contact the academy office.</span>
            </div>
          </div>
        </div>
      )}

      {/* TAB CONTENT 7: STUDY MATERIALS & DIGITAL LIBRARY */}
      {activeTab === 'materials' && (
        <div className="card space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-gray-100">
            <div className="flex items-center gap-2">
              <BookOpen className="w-5 h-5 text-primary-700" />
              <div>
                <h3 className="font-bold text-gray-900">Digital Library & Study Materials</h3>
                <p className="text-[11px] text-gray-500">Interactive reader, chapter notes, PYQs, offline packs & resume sync</p>
              </div>
            </div>
            <div className="flex items-center gap-2 flex-wrap">
              <input
                type="text"
                value={librarySearch}
                onChange={(e) => setLibrarySearch(e.target.value)}
                placeholder="Search books, chapters, keywords..."
                className="px-3 py-1.5 rounded-lg border border-gray-200 bg-gray-50 text-xs w-56 outline-hidden focus:ring-2 focus:ring-primary-500"
              />
              <span className="text-xs text-gray-500 font-mono">{materialsData?.materials?.length || 0} items</span>
            </div>
          </div>

          <div className="flex items-center gap-1.5 flex-wrap">
            {[
              { id: 'all', label: 'All Resources' },
              { id: 'ebook', label: 'eBooks' },
              { id: 'notes', label: 'Chapter Notes' },
              { id: 'pyq', label: 'PYQs & Question Banks' },
              { id: 'video', label: 'Videos' },
              { id: 'audio', label: 'Audio' },
            ].map((chip) => (
              <button
                key={chip.id}
                type="button"
                onClick={() => setLibraryKindFilter(chip.id)}
                className={`px-2.5 py-1 rounded-full text-[11px] font-bold transition ${
                  libraryKindFilter === chip.id
                    ? 'bg-primary-600 text-white'
                    : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                }`}
              >
                {chip.label}
              </button>
            ))}
          </div>

          {/* Curated Teacher Playlists & Study Sequences */}
          {(studentCollectionsData?.length || 0) > 0 && (
            <div className="p-3.5 rounded-xl bg-indigo-50/40 border border-indigo-200/70 space-y-2.5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-indigo-900 flex items-center gap-1.5">
                  <Sparkles className="w-3.5 h-3.5 text-indigo-600" /> Curated Chapter Playlists &amp; Exam Packs
                </span>
                <span className="text-[10px] font-mono text-indigo-700">{studentCollectionsData?.length} pack(s)</span>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
                {studentCollectionsData?.map((col) => (
                  <div key={col.id} className="p-3 rounded-lg bg-white border border-indigo-100 space-y-1.5">
                    <div className="flex items-center justify-between text-[10px]">
                      <span className="font-bold uppercase text-indigo-700">{col.collection_type}</span>
                      <span className="font-mono text-gray-400">{col.item_count} item(s)</span>
                    </div>
                    <p className="text-xs font-bold text-gray-900">{col.title}</p>
                    <div className="flex flex-wrap gap-1 pt-1">
                      {col.items.map((ci) => {
                        const matched = materialsData?.materials?.find((m) => m.id === ci.material_id)
                        return (
                          <button
                            key={ci.id}
                            type="button"
                            onClick={() => matched && setActiveLibraryReaderItem(matched)}
                            disabled={!matched}
                            className="px-2 py-0.5 rounded bg-indigo-50 hover:bg-indigo-100 text-[11px] font-medium text-indigo-800 disabled:opacity-50 truncate max-w-[200px]"
                          >
                            {ci.sequence_order}. {ci.title}
                          </button>
                        )
                      })}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {materialsData?.materials?.length === 0 ? (
            <p className="text-sm text-gray-500 py-8 text-center">No digital library resources matched your filter.</p>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {materialsData?.materials?.map((mat: StudyMaterialItem) => (
                <div key={mat.id} className="p-4 rounded-xl border border-gray-200 bg-white shadow-sm flex flex-col justify-between hover:border-primary-300 transition-colors">
                  <div>
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-1.5">
                        <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase bg-primary-100 text-primary-800">
                          {mat.resource_kind || mat.file_type}
                        </span>
                        {mat.exam_track && (
                          <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-50 text-amber-800 border border-amber-200">
                            {mat.exam_track}
                          </span>
                        )}
                      </div>
                      <span className="text-xs text-gray-400 font-mono">
                        {mat.page_count ? `${mat.page_count}p · ` : ''}
                        {(mat.file_size_bytes / 1024 / 1024).toFixed(1)} MB
                      </span>
                    </div>
                    <h4 className="font-bold text-gray-900 mt-2 text-sm">{mat.title}</h4>
                    {mat.description && <p className="text-xs text-gray-500 mt-1 line-clamp-2">{mat.description}</p>}
                    <p className="text-xs font-semibold text-primary-700 mt-2">
                      {mat.subject_name}
                      {mat.chapter_tag ? ` · ${mat.chapter_tag}` : ''}
                    </p>
                    {mat.progress && (
                      <div className="mt-2 space-y-1">
                        <div className="flex items-center justify-between text-[10px] text-gray-500 font-mono">
                          <span>{mat.progress.is_completed ? 'Completed' : `Resume Page ${mat.progress.last_page}`}</span>
                          <span>{Math.round(mat.progress.completion_pct)}%</span>
                        </div>
                        <div className="h-1.5 w-full bg-gray-100 rounded-full overflow-hidden">
                          <div
                            className="h-full bg-emerald-500 rounded-full transition-all"
                            style={{ width: `${Math.min(100, Math.round(mat.progress.completion_pct))}%` }}
                          />
                        </div>
                      </div>
                    )}
                  </div>
                  <div className="mt-4 pt-3 border-t border-gray-100 flex items-center justify-between gap-2">
                    <span className="text-[11px] text-gray-400">{mat.standard_name}</span>
                    <div className="flex items-center gap-1.5">
                      <button
                        type="button"
                        onClick={() => setActiveLibraryReaderItem(mat)}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold bg-primary-600 text-white hover:bg-primary-700 transition-colors"
                      >
                        <BookOpen className="w-3.5 h-3.5" /> Open Reader
                      </button>
                      {(mat.file_type === 'Lecture Recording' ||
                        mat.resource_kind === 'video' ||
                        mat.file_type === 'Video Lecture') && !mat.has_binary && (
                        <button
                          type="button"
                          onClick={() => setSelectedVideoPlayback(mat)}
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold bg-rose-50 text-rose-700 hover:bg-rose-100 transition-colors"
                        >
                          <PlayCircle className="w-3.5 h-3.5" /> Play
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* Published Lecture Boards (PrathamOne EduBoard Read-Only Archive) */}
          <div className="pt-4 mt-4 border-t border-gray-200 space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Presentation className="w-5 h-5 text-indigo-700" />
                <h3 className="font-bold text-gray-900">Published Lecture Boards (EduBoard)</h3>
              </div>
              <span className="text-xs text-gray-500">
                {studentEduBoardsData?.items?.length || 0} published board(s)
              </span>
            </div>

            {!studentEduBoardsData?.items?.length ? (
              <p className="text-xs text-gray-500 py-4 text-center">
                No classroom lecture boards have been published for your enrolled batches yet.
              </p>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {studentEduBoardsData.items.map((eb: EduBoardSummaryItem) => (
                  <div
                    key={eb.id}
                    className="p-4 rounded-xl border border-indigo-100 bg-indigo-50/30 flex flex-col justify-between gap-3"
                  >
                    <div>
                      <div className="flex items-center justify-between gap-2">
                        <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase bg-indigo-100 text-indigo-800">
                          {eb.board_mode_default}
                        </span>
                        <span className="text-[11px] text-gray-500 font-mono">{eb.page_count} page(s)</span>
                      </div>
                      <h4 className="font-bold text-gray-900 mt-2 text-sm">{eb.title}</h4>
                      <p className="text-xs text-gray-600 mt-0.5">
                        {eb.subject_name || 'Subject'} · {eb.teacher_name || 'Faculty'}
                      </p>
                    </div>
                    <div className="flex items-center justify-between gap-2 pt-2 border-t border-indigo-100">
                      <button
                        type="button"
                        onClick={() => {
                          setViewerPageIdx(0)
                          setSelectedEduBoardId(eb.id)
                        }}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-indigo-600 text-white hover:bg-indigo-700"
                      >
                        <Presentation className="w-3.5 h-3.5" /> View Lecture Board
                      </button>
                      <button
                        type="button"
                        onClick={async () => {
                          try {
                            const res = await eduboardApi.exportBoardPdfBlob(eb.id)
                            const url = URL.createObjectURL(res.data)
                            const a = document.createElement('a')
                            a.href = url
                            a.download = `${eb.board_code}_notes.pdf`
                            document.body.appendChild(a)
                            a.click()
                            a.remove()
                            setTimeout(() => URL.revokeObjectURL(url), 1000)
                          } catch {
                            toast.error('Failed to download lecture PDF')
                          }
                        }}
                        className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium border border-indigo-200 bg-white text-indigo-700 hover:bg-indigo-50"
                      >
                        <Download className="w-3.5 h-3.5" /> Export PDF
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <Modal
            isOpen={!!selectedEduBoardId}
            onClose={() => setSelectedEduBoardId(null)}
            title={activeEduBoardDetail ? `${activeEduBoardDetail.title} (Read-Only)` : 'Lecture Board Viewer'}
          >
            {loadingEduBoardDetail ? (
              <p className="text-xs text-slate-500 py-8 text-center">Loading lecture board...</p>
            ) : activeEduBoardDetail?.pages?.length ? (
              <div className="space-y-3">
                <div className="flex items-center justify-between text-xs text-slate-600">
                  <span>
                    Page {viewerPageIdx + 1} of {activeEduBoardDetail.pages.length}:{' '}
                    <strong>{activeEduBoardDetail.pages[viewerPageIdx]?.title}</strong>
                  </span>
                  <div className="flex gap-1.5">
                    <button
                      type="button"
                      disabled={viewerPageIdx === 0}
                      onClick={() => setViewerPageIdx((i) => Math.max(0, i - 1))}
                      className="px-2.5 py-1 rounded border border-slate-300 disabled:opacity-40"
                    >
                      Previous
                    </button>
                    <button
                      type="button"
                      disabled={viewerPageIdx >= activeEduBoardDetail.pages.length - 1}
                      onClick={() =>
                        setViewerPageIdx((i) => Math.min(activeEduBoardDetail.pages.length - 1, i + 1))
                      }
                      className="px-2.5 py-1 rounded border border-slate-300 disabled:opacity-40"
                    >
                      Next
                    </button>
                  </div>
                </div>
                <EduBoardCanvas page={activeEduBoardDetail.pages[viewerPageIdx]} readOnly={true} />
              </div>
            ) : (
              <p className="text-xs text-slate-500 py-8 text-center">No slides available in this board.</p>
            )}
          </Modal>
        </div>
      )}

      {/* TAB CONTENT 8: PROFILE */}
      {activeTab === 'profile' && (
        <div className="space-y-6">
          {editSuccessMessage && (
            <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-sm flex items-center gap-2">
              <CheckCircle className="w-5 h-5 text-emerald-600" />
              <span>{editSuccessMessage}</span>
            </div>
          )}

          {/* Student Personal Info & Editable Contact Details */}
          <div className="card space-y-6">
            <div className="flex items-center justify-between pb-3 border-b border-gray-100">
              <div className="flex items-center gap-2">
                <User className="w-5 h-5 text-primary-700" />
                <h3 className="font-bold text-gray-900">Student Personal & Contact Profile</h3>
                <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase ${isProfileEditMode ? 'bg-amber-100 text-amber-800' : 'bg-slate-100 text-slate-600'}`}>
                  {isProfileEditMode ? 'Edit Mode' : 'View Mode'}
                </span>
              </div>
              {!isProfileEditMode ? (
                <button
                  type="button"
                  onClick={() => setIsProfileEditMode(true)}
                  className="btn-secondary text-xs py-1.5 px-3"
                >
                  Edit Contact Details
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() => setIsProfileEditMode(false)}
                  className="btn-secondary text-xs py-1.5 px-3"
                >
                  Cancel Edit
                </button>
              )}
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault()
                if (!isProfileEditMode) {
                  toast.error('Activate Edit Mode above before saving profile changes.')
                  return
                }
                profileMutation.mutate(profileForm)
              }}
              className="space-y-4"
            >
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div>
                  <label className="text-xs text-gray-500">Admission Number</label>
                  <p className="font-mono font-bold text-gray-900 mt-1">{profileData?.student?.admission_number}</p>
                </div>
                <div>
                  <label className="text-xs text-gray-500">Full Name</label>
                  <p className="font-bold text-gray-900 mt-1">{profileData?.student?.full_name}</p>
                </div>
                <div>
                  <label className="text-xs text-gray-500">Date of Birth</label>
                  <p className="font-medium text-gray-800 mt-1">{profileData?.student?.date_of_birth}</p>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 pt-4 border-t border-gray-100">
                <div>
                  <label className="text-xs font-medium text-gray-700">Phone Number</label>
                  <input
                    type="text"
                    disabled={!isProfileEditMode}
                    value={profileForm.phone}
                    onChange={(e) => setProfileForm({ ...profileForm, phone: e.target.value })}
                    className="form-input text-sm mt-1 disabled:bg-gray-50 disabled:text-gray-600"
                    placeholder="Enter contact number"
                  />
                </div>
                <div>
                  <label className="text-xs font-medium text-gray-700">Email Address</label>
                  <input
                    type="email"
                    disabled={!isProfileEditMode}
                    value={profileForm.email}
                    onChange={(e) => setProfileForm({ ...profileForm, email: e.target.value })}
                    className="form-input text-sm mt-1 disabled:bg-gray-50 disabled:text-gray-600"
                    placeholder="student@prathamone.com"
                  />
                </div>
                <div>
                  <label className="text-xs font-medium text-gray-700">Blood Group</label>
                  <input
                    type="text"
                    disabled={!isProfileEditMode}
                    value={profileForm.blood_group}
                    onChange={(e) => setProfileForm({ ...profileForm, blood_group: e.target.value })}
                    className="form-input text-sm mt-1 disabled:bg-gray-50 disabled:text-gray-600"
                    placeholder="e.g. O+, B+, A+"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                <div className="md:col-span-2">
                  <label className="text-xs font-medium text-gray-700">Residential Address</label>
                  <input
                    type="text"
                    disabled={!isProfileEditMode}
                    value={profileForm.address}
                    onChange={(e) => setProfileForm({ ...profileForm, address: e.target.value })}
                    className="form-input text-sm mt-1 disabled:bg-gray-50 disabled:text-gray-600"
                    placeholder="Street, Building, Landmark"
                  />
                </div>
                <div>
                  <label className="text-xs font-medium text-gray-700">City</label>
                  <input
                    type="text"
                    disabled={!isProfileEditMode}
                    value={profileForm.city}
                    onChange={(e) => setProfileForm({ ...profileForm, city: e.target.value })}
                    className="form-input text-sm mt-1 disabled:bg-gray-50 disabled:text-gray-600"
                    placeholder="e.g. Thane / Mumbai"
                  />
                </div>
                <div>
                  <label className="text-xs font-medium text-gray-700">Pincode</label>
                  <input
                    type="text"
                    disabled={!isProfileEditMode}
                    value={profileForm.pincode}
                    onChange={(e) => setProfileForm({ ...profileForm, pincode: e.target.value })}
                    className="form-input text-sm mt-1 disabled:bg-gray-50 disabled:text-gray-600"
                    placeholder="e.g. 400601"
                  />
                </div>
              </div>

              {isProfileEditMode && (
                <div className="flex justify-end pt-3">
                  <button
                    type="submit"
                    disabled={profileMutation.isPending}
                    className="btn-primary flex items-center gap-2"
                  >
                    <Save className="w-4 h-4" />
                    {profileMutation.isPending ? 'Saving Details...' : 'Save Profile Changes'}
                  </button>
                </div>
              )}
            </form>
          </div>

          {/* Guardians */}
          <div className="card space-y-4">
            <h3 className="font-bold text-gray-900">Parent / Guardian Information</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {profileData?.guardians?.map((g: any) => (
                <div key={g.id} className="p-4 rounded-xl border border-gray-200 bg-gray-50 space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-sm text-gray-900">{g.first_name} {g.last_name}</span>
                    <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase bg-white border border-gray-200 text-gray-700">
                      {g.relation}
                    </span>
                  </div>
                  <p className="text-xs text-gray-500">Phone: <span className="font-mono text-gray-800">{g.phone || 'N/A'}</span></p>
                  <p className="text-xs text-gray-500">Email: <span className="text-gray-800">{g.email || 'N/A'}</span></p>
                </div>
              ))}
            </div>
          </div>

          {/* Documents */}
          <div className="card space-y-4">
            <h3 className="font-bold text-gray-900">Uploaded Student Documents</h3>
            {profileData?.documents?.length === 0 ? (
              <p className="text-xs text-gray-500 py-4 text-center">No documents uploaded.</p>
            ) : (
              <div className="divide-y divide-gray-100">
                {profileData?.documents?.map((d: any) => (
                  <div key={d.id} className="py-2.5 flex items-center justify-between">
                    <div>
                      <p className="text-sm font-semibold text-gray-900">{d.title}</p>
                      <p className="text-xs text-gray-500">{d.document_type} &bull; Uploaded {d.uploaded_at}</p>
                    </div>
                    <span className="px-2.5 py-0.5 rounded text-xs font-semibold bg-emerald-100 text-emerald-800">
                      {d.status}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* DIGITAL HOMEWORK SUBMISSION MODAL */}
      {selectedHwForSubmission && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 space-y-4 shadow-xl border border-slate-100">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-base font-bold text-gray-900">Submit Homework Solution</h3>
                <p className="text-xs text-gray-500">
                  {selectedHwForSubmission.assignment_code} &bull; {selectedHwForSubmission.title}
                </p>
              </div>
              <button
                onClick={() => setSelectedHwForSubmission(null)}
                className="p-1 rounded-lg text-gray-400 hover:text-gray-600 hover:bg-gray-100"
              >
                <XCircle className="w-5 h-5" />
              </button>
            </div>

            <div className="space-y-3">
              <div>
                <label className="text-xs font-semibold text-gray-700 block mb-1">
                  Written Response / Solution
                </label>
                <textarea
                  rows={4}
                  value={submitText}
                  onChange={(e) => setSubmitText(e.target.value)}
                  placeholder="Enter your answers, explanations, or solution text here..."
                  className="w-full text-xs p-2.5 border border-gray-200 rounded-lg focus:ring-2 focus:ring-primary-500 focus:outline-none"
                />
              </div>

              {/* Secure Multi-File Upload */}
              <div className="p-3 rounded-xl border border-slate-200 bg-slate-50 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-slate-700">Upload Homework Files (PDF / Image / Doc)</span>
                  <label className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-primary-600 hover:bg-primary-700 text-white text-xs font-bold cursor-pointer">
                    <Upload className="w-3.5 h-3.5" />
                    <span>{isUploadingSubFile ? 'Uploading...' : 'Select Files'}</span>
                    <input
                      type="file"
                      multiple
                      disabled={isUploadingSubFile}
                      onChange={handleStudentFileUpload}
                      className="hidden"
                    />
                  </label>
                </div>
                {uploadedSubmissionFiles.length > 0 && (
                  <div className="space-y-1">
                    {uploadedSubmissionFiles.map((f, idx) => (
                      <div key={idx} className="flex items-center justify-between text-xs bg-white px-2.5 py-1.5 rounded border border-slate-200">
                        <span className="truncate font-medium text-slate-700">{f.file_name || `File ${idx + 1}`}</span>
                        <button
                          type="button"
                          onClick={() => setUploadedSubmissionFiles((prev) => prev.filter((_, i) => i !== idx))}
                          className="text-rose-500 hover:text-rose-700 text-[11px] font-bold ml-2"
                        >
                          Remove
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                <div>
                  <label className="text-xs font-semibold text-gray-700 block mb-1">
                    Optional External File Name
                  </label>
                  <input
                    type="text"
                    value={submitFileName}
                    onChange={(e) => setSubmitFileName(e.target.value)}
                    placeholder="e.g. math_homework_ch3.pdf"
                    className="w-full text-xs p-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-primary-500 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="text-xs font-semibold text-gray-700 block mb-1">
                    Optional External Link / URL
                  </label>
                  <input
                    type="text"
                    value={submitFileUrl}
                    onChange={(e) => setSubmitFileUrl(e.target.value)}
                    placeholder="https://..."
                    className="w-full text-xs p-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-primary-500 focus:outline-none"
                  />
                </div>
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-2 border-t border-gray-100">
              <button
                type="button"
                onClick={() => setSelectedHwForSubmission(null)}
                className="px-4 py-2 rounded-lg text-xs font-medium text-gray-600 hover:bg-gray-100"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={
                  submitHomeworkMutation.isPending ||
                  isUploadingSubFile ||
                  (!submitText.trim() && uploadedSubmissionFiles.length === 0 && !submitFileUrl.trim())
                }
                onClick={() => {
                  const files = [
                    ...uploadedSubmissionFiles,
                    ...(submitFileUrl.trim()
                      ? [{ file_url: submitFileUrl.trim(), file_name: submitFileName.trim() || 'homework_solution' }]
                      : []),
                  ]
                  submitHomeworkMutation.mutate({
                    recordId: selectedHwForSubmission.record_id,
                    data: {
                      submission_text: submitText.trim() || undefined,
                      submission_files: files,
                    },
                  })
                }}
                className="btn-primary text-xs flex items-center gap-1.5"
              >
                <Send className="w-3.5 h-3.5" />
                {submitHomeworkMutation.isPending ? 'Submitting...' : 'Confirm Submission'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* 1. ONLINE FEE PAYMENT CHECKOUT MODAL */}
      {selectedInvoiceForPayment && (
        <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4 overflow-y-auto">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 space-y-5 shadow-2xl border border-slate-100 my-8">
            <div className="flex items-center justify-between pb-3 border-b border-gray-100">
              <div className="flex items-center gap-2.5">
                <div className="w-9 h-9 rounded-xl bg-primary-50 text-primary-600 flex items-center justify-center font-bold">
                  <CreditCard className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-base font-bold text-gray-900">Instant Online Fee Checkout</h3>
                  <p className="text-xs text-gray-500">
                    Invoice #{selectedInvoiceForPayment.invoice_number || selectedInvoiceForPayment.id} &bull; Due: {selectedInvoiceForPayment.due_date || 'N/A'}
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setSelectedInvoiceForPayment(null)}
                className="p-1 rounded-lg text-gray-400 hover:text-gray-600 hover:bg-gray-100 transition-colors"
              >
                <XCircle className="w-5 h-5" />
              </button>
            </div>

            {/* Invoice Breakdown Banner */}
            <div className="bg-slate-50 rounded-xl p-4 border border-slate-200/80 grid grid-cols-3 gap-3 text-center">
              <div>
                <p className="text-[11px] text-gray-500 font-medium">Total Billed</p>
                <p className="text-sm font-bold text-gray-800">{fmt(Number(selectedInvoiceForPayment.total_amount || 0))}</p>
              </div>
              <div>
                <p className="text-[11px] text-gray-500 font-medium">Already Paid</p>
                <p className="text-sm font-bold text-emerald-600">{fmt(Number(selectedInvoiceForPayment.paid_amount || 0))}</p>
              </div>
              <div>
                <p className="text-[11px] text-gray-500 font-medium">Remaining Due</p>
                <p className="text-sm font-bold text-rose-600">{fmt(Number(selectedInvoiceForPayment.outstanding_amount || 0))}</p>
              </div>
            </div>

            {/* Payment Amount Input & Quick Selectors */}
            <div className="space-y-2">
              <label className="text-xs font-semibold text-gray-700 block">
                Payment Amount (₹)
              </label>
              <div className="relative">
                <span className="absolute left-3.5 top-1/2 -translate-y-1/2 text-gray-400 font-bold text-sm">₹</span>
                <input
                  type="number"
                  min={1}
                  max={Number(selectedInvoiceForPayment.outstanding_amount || 0)}
                  value={payAmount || ''}
                  onChange={(e) => setPayAmount(Math.max(0, Math.min(Number(selectedInvoiceForPayment.outstanding_amount || 0), Number(e.target.value))))}
                  className="w-full pl-8 pr-3 py-2 text-sm font-bold border border-gray-200 rounded-lg focus:ring-2 focus:ring-primary-500 focus:outline-none"
                  placeholder="Enter amount to pay"
                />
              </div>
              <div className="flex gap-2 pt-1">
                <button
                  type="button"
                  onClick={() => setPayAmount(Number(selectedInvoiceForPayment.outstanding_amount || 0))}
                  className="px-2.5 py-1 text-[11px] font-bold rounded bg-primary-50 text-primary-700 hover:bg-primary-100 transition-colors"
                >
                  Pay Full Balance ({fmt(Number(selectedInvoiceForPayment.outstanding_amount || 0))})
                </button>
                {Number(selectedInvoiceForPayment.outstanding_amount || 0) > 1000 && (
                  <button
                    type="button"
                    onClick={() => setPayAmount(Math.round(Number(selectedInvoiceForPayment.outstanding_amount || 0) / 2))}
                    className="px-2.5 py-1 text-[11px] font-medium rounded bg-gray-100 text-gray-700 hover:bg-gray-200 transition-colors"
                  >
                    Pay 50% ({fmt(Math.round(Number(selectedInvoiceForPayment.outstanding_amount || 0) / 2))})
                  </button>
                )}
              </div>
            </div>

            {/* Payment Method Selector */}
            <div className="space-y-2">
              <label className="text-xs font-semibold text-gray-700 block">
                Select Online Payment Gateway / Method
              </label>
              <div className="grid grid-cols-3 gap-2">
                {[
                  { id: 'online_upi', label: 'UPI / QR', desc: 'GPay, PhonePe, Paytm' },
                  { id: 'online_card', label: 'Debit / Card', desc: 'Visa, RuPay, MC' },
                  { id: 'online_netbanking', label: 'Net Banking', desc: 'All Major Banks' },
                ].map((m) => (
                  <button
                    key={m.id}
                    type="button"
                    onClick={() => setPayMethod(m.id)}
                    className={`p-2.5 rounded-xl border text-left transition-all ${
                      payMethod === m.id
                        ? 'border-primary-600 bg-primary-50/50 ring-2 ring-primary-500/20'
                        : 'border-gray-200 hover:border-gray-300 bg-white'
                    }`}
                  >
                    <p className={`text-xs font-bold ${payMethod === m.id ? 'text-primary-700' : 'text-gray-800'}`}>{m.label}</p>
                    <p className="text-[10px] text-gray-500">{m.desc}</p>
                  </button>
                ))}
              </div>
            </div>

            {/* Optional Notes */}
            <div className="space-y-1">
              <label className="text-xs font-semibold text-gray-700 block">
                Transaction Reference / Notes (Optional)
              </label>
              <input
                type="text"
                value={payNotes}
                onChange={(e) => setPayNotes(e.target.value)}
                placeholder="e.g. UTR / Transaction reference or remarks"
                className="w-full px-3 py-1.5 text-xs border border-gray-200 rounded-lg focus:ring-2 focus:ring-primary-500 focus:outline-none"
              />
            </div>

            {/* Security Guarantee */}
            <div className="flex items-center gap-2 p-2.5 rounded-lg bg-emerald-50 border border-emerald-200/60 text-emerald-800 text-[11px]">
              <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
              <span>256-bit SSL encrypted &bull; Instant settlement with automatic official receipt issuance.</span>
            </div>

            {/* Modal Actions */}
            <div className="flex justify-end gap-2 pt-2 border-t border-gray-100">
              <button
                type="button"
                onClick={() => setSelectedInvoiceForPayment(null)}
                className="px-4 py-2 rounded-lg text-xs font-medium text-gray-600 hover:bg-gray-100 transition-colors"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={payOnlineMutation.isPending || !payAmount || payAmount <= 0}
                onClick={() => {
                  payOnlineMutation.mutate({
                    invoice_id: selectedInvoiceForPayment.id,
                    amount: Number(payAmount),
                    payment_method: payMethod,
                    notes: payNotes.trim() || undefined,
                  })
                }}
                className="btn-primary text-xs flex items-center gap-1.5 shadow-md disabled:opacity-50"
              >
                <CreditCard className="w-3.5 h-3.5" />
                {payOnlineMutation.isPending ? 'Processing Payment...' : `Confirm & Pay ${fmt(payAmount || 0)}`}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* 2. OFFICIAL PRINTABLE FEE RECEIPT VOUCHER MODAL */}
      {selectedReceiptVoucher && (
        <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4 overflow-y-auto">
          <div className="bg-white rounded-2xl max-w-2xl w-full p-6 space-y-5 shadow-2xl border border-slate-100 my-8">
            <div className="flex items-center justify-between pb-3 border-b border-gray-100 print:hidden">
              <div className="flex items-center gap-2">
                <FileSpreadsheet className="w-5 h-5 text-primary-600" />
                <h3 className="text-base font-bold text-gray-900">Official Fee Payment Receipt Voucher</h3>
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => window.print()}
                  className="px-3 py-1.5 rounded-lg text-xs font-bold text-primary-700 bg-primary-50 hover:bg-primary-100 flex items-center gap-1.5 transition-colors"
                >
                  <Printer className="w-3.5 h-3.5" /> Print Receipt
                </button>
                <button
                  type="button"
                  onClick={() => setSelectedReceiptVoucher(null)}
                  className="p-1 rounded-lg text-gray-400 hover:text-gray-600 hover:bg-gray-100 transition-colors"
                >
                  <XCircle className="w-5 h-5" />
                </button>
              </div>
            </div>

            {/* Printable Voucher Paper */}
            <div className="p-6 bg-white border border-slate-200 rounded-xl space-y-5 text-slate-800 shadow-sm print:border-none print:shadow-none print:p-0">
              {/* Institutional Header */}
              <div className="text-center pb-4 border-b border-dashed border-slate-300">
                <h2 className="text-xl font-black tracking-tight text-slate-900 uppercase">
                  {selectedReceiptVoucher.institution?.name || 'PRASHANT ACADEMY COACHING INSTITUTE'}
                </h2>
                <p className="text-xs text-slate-500 mt-0.5">
                  {selectedReceiptVoucher.institution?.tagline || 'Excellence in Coaching & Academic Mentorship'}
                </p>
                <p className="text-[11px] text-slate-500 mt-1">
                  {selectedReceiptVoucher.institution?.address || 'Thane, Maharashtra'} &bull; Tel: {selectedReceiptVoucher.institution?.phone || '9323 023 007'} &bull; Reg No: {selectedReceiptVoucher.institution?.registration_number || 'MH-COACH-2018-0157'}
                </p>
                <div className="inline-block mt-2.5 px-3 py-0.5 rounded-full bg-slate-900 text-white text-[10px] font-bold tracking-widest uppercase">
                  OFFICIAL FEE PAYMENT RECEIPT
                </div>
              </div>

              {/* Receipt Metadata Grid */}
              <div className="grid grid-cols-2 gap-3 text-xs bg-slate-50 p-3 rounded-lg border border-slate-200/70">
                <div>
                  <span className="text-slate-500">Receipt Number:</span>{' '}
                  <span className="font-bold text-slate-900">{selectedReceiptVoucher.receipt_number}</span>
                </div>
                <div className="text-right">
                  <span className="text-slate-500">Receipt Date:</span>{' '}
                  <span className="font-bold text-slate-900">{selectedReceiptVoucher.payment_date}</span>
                </div>
                <div>
                  <span className="text-slate-500">Payment Mode:</span>{' '}
                  <span className="font-semibold uppercase text-slate-800">{selectedReceiptVoucher.payment_method?.replace(/_/g, ' ')}</span>
                </div>
                <div className="text-right">
                  <span className="text-slate-500">Txn Ref / UTR:</span>{' '}
                  <span className="font-mono text-slate-800">{selectedReceiptVoucher.transaction_reference}</span>
                </div>
              </div>

              {/* Student Demographics */}
              <div className="grid grid-cols-2 gap-y-1.5 text-xs border-b border-dashed border-slate-200 pb-3">
                <div>
                  <span className="text-slate-500">Student Name:</span>{' '}
                  <span className="font-bold text-slate-900">{selectedReceiptVoucher.student?.full_name}</span>
                </div>
                <div className="text-right">
                  <span className="text-slate-500">Admission No:</span>{' '}
                  <span className="font-bold text-slate-900">{selectedReceiptVoucher.student?.admission_number}</span>
                </div>
                <div>
                  <span className="text-slate-500">Standard / Div:</span>{' '}
                  <span className="font-semibold text-slate-800">
                    {selectedReceiptVoucher.student?.standard} &bull; Div {selectedReceiptVoucher.student?.division} (Roll: {selectedReceiptVoucher.student?.roll_number})
                  </span>
                </div>
                <div className="text-right">
                  <span className="text-slate-500">Academic Year:</span>{' '}
                  <span className="font-semibold text-slate-800">{selectedReceiptVoucher.student?.academic_year}</span>
                </div>
              </div>

              {/* Fee Allocation Table */}
              <div className="space-y-1.5">
                <table className="w-full text-xs">
                  <thead>
                    <tr className="border-b border-slate-300 text-slate-500 text-left font-semibold">
                      <th className="py-1.5">#</th>
                      <th className="py-1.5">Invoice / Description</th>
                      <th className="py-1.5 text-right">Amount (₹)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {selectedReceiptVoucher.allocations?.map((al: any, idx: number) => (
                      <tr key={idx}>
                        <td className="py-2 text-slate-500">{idx + 1}</td>
                        <td className="py-2 font-medium text-slate-800">
                          {al.invoice_number ? `Fee Invoice ${al.invoice_number}` : `Invoice #${al.invoice_id}`}
                        </td>
                        <td className="py-2 text-right font-bold text-slate-900">{fmt(Number(al.amount || 0))}</td>
                      </tr>
                    ))}
                    {(!selectedReceiptVoucher.allocations || selectedReceiptVoucher.allocations.length === 0) && (
                      <tr>
                        <td className="py-2 text-slate-500">1</td>
                        <td className="py-2 font-medium text-slate-800">Coaching Institute Fee Installment</td>
                        <td className="py-2 text-right font-bold text-slate-900">{fmt(Number(selectedReceiptVoucher.amount || 0))}</td>
                      </tr>
                    )}
                  </tbody>
                  <tfoot>
                    <tr className="border-t-2 border-slate-900 font-bold text-sm">
                      <td colSpan={2} className="py-2">Total Amount Received:</td>
                      <td className="py-2 text-right text-primary-700">{fmt(Number(selectedReceiptVoucher.amount || 0))}</td>
                    </tr>
                  </tfoot>
                </table>
              </div>

              {/* In Words & Authorization */}
              <div className="space-y-4 pt-2">
                <div className="p-2.5 rounded bg-slate-50 text-xs border border-slate-200/60">
                  <span className="text-slate-500 font-medium">Amount in Words:</span>{' '}
                  <span className="font-bold text-slate-800 italic">{numberToWordsINR(Number(selectedReceiptVoucher.amount || 0))}</span>
                </div>

                <div className="flex items-end justify-between pt-6 text-[11px] text-slate-500">
                  <div>
                    <p className="font-mono text-[10px]">Generated: {selectedReceiptVoucher.generated_at}</p>
                    <p>Status: <span className="font-bold text-emerald-600 uppercase">{selectedReceiptVoucher.status || 'VALID'}</span></p>
                  </div>
                  <div className="text-right">
                    <div className="border-b border-slate-400 w-36 mb-1"></div>
                    <p className="font-bold text-slate-800">Authorized Signatory</p>
                    <p className="text-[10px]">Institute Administration</p>
                  </div>
                </div>
              </div>
            </div>

            {/* Modal Close Button */}
            <div className="flex justify-end pt-2 border-t border-gray-100 print:hidden">
              <button
                type="button"
                onClick={() => setSelectedReceiptVoucher(null)}
                className="px-4 py-2 rounded-lg text-xs font-medium text-gray-600 hover:bg-gray-100 transition-colors"
              >
                Close Receipt
              </button>
            </div>
          </div>
        </div>
      )}

      {/* 3. OFFICIAL MULTI-CURRICULUM EXAMINATION REPORT CARD DOSSIER MODAL */}
      {selectedReportCardExamId && (
        <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4 overflow-y-auto">
          <div className="bg-white rounded-2xl max-w-3xl w-full p-6 space-y-5 shadow-2xl border border-slate-100 my-8">
            <div className="flex items-center justify-between pb-3 border-b border-gray-100 print:hidden">
              <div className="flex items-center gap-2">
                <Award className="w-5 h-5 text-primary-600" />
                <h3 className="text-base font-bold text-gray-900">Official Student Examination Report Card</h3>
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => window.print()}
                  className="px-3 py-1.5 rounded-lg text-xs font-bold text-primary-700 bg-primary-50 hover:bg-primary-100 flex items-center gap-1.5 transition-colors"
                >
                  <Printer className="w-3.5 h-3.5" /> Print Report Card
                </button>
                <button
                  type="button"
                  onClick={() => setSelectedReportCardExamId(null)}
                  className="p-1 rounded-lg text-gray-400 hover:text-gray-600 hover:bg-gray-100 transition-colors"
                >
                  <XCircle className="w-5 h-5" />
                </button>
              </div>
            </div>

            {loadingReportCardDetail ? (
              <div className="p-12 text-center text-slate-500 space-y-2">
                <RefreshCw className="w-6 h-6 animate-spin mx-auto text-primary-600" />
                <p className="text-xs font-medium">Compiling official examination dossier...</p>
              </div>
            ) : !activeReportCardDetail ? (
              <div className="p-8 text-center text-slate-500">
                <p className="text-sm">Unable to load report card details for this examination.</p>
              </div>
            ) : (
              <div className="p-6 bg-white border border-slate-200 rounded-xl space-y-5 text-slate-800 shadow-sm print:border-none print:shadow-none print:p-0">
                {/* Header */}
                <div className="text-center pb-4 border-b border-dashed border-slate-300">
                  <h2 className="text-xl font-black tracking-tight text-slate-900 uppercase">
                    {activeReportCardDetail.institution?.name || 'PRASHANT ACADEMY COACHING INSTITUTE'}
                  </h2>
                  <p className="text-xs text-slate-500 mt-0.5">
                    {activeReportCardDetail.examination?.name} &bull; {activeReportCardDetail.examination?.exam_type || 'Terminal Assessment'}
                  </p>
                  <div className="inline-block mt-2.5 px-3 py-0.5 rounded-full bg-primary-900 text-white text-[10px] font-bold tracking-widest uppercase">
                    ACADEMIC EVALUATION DOSSIER &bull; {reportCardScale.replace(/_/g, ' ')}
                  </div>
                </div>

                {/* Student Demographics Banner */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs bg-slate-50 p-3 rounded-lg border border-slate-200/70">
                  <div>
                    <span className="text-slate-500 block text-[10px]">Student Name</span>
                    <span className="font-bold text-slate-900">{activeReportCardDetail.student?.full_name}</span>
                  </div>
                  <div>
                    <span className="text-slate-500 block text-[10px]">Admission No</span>
                    <span className="font-bold text-slate-900">{activeReportCardDetail.student?.admission_number}</span>
                  </div>
                  <div>
                    <span className="text-slate-500 block text-[10px]">Standard & Division</span>
                    <span className="font-semibold text-slate-800">
                      {activeReportCardDetail.student?.standard_name || (activeReportCardDetail.student as any)?.standard || 'Standard'} - {activeReportCardDetail.student?.division_name || (activeReportCardDetail.student as any)?.division || 'General'}
                    </span>
                  </div>
                  <div>
                    <span className="text-slate-500 block text-[10px]">Roll No / Academic Year</span>
                    <span className="font-semibold text-slate-800">
                      {activeReportCardDetail.student?.roll_number || 'N/A'} &bull; {(activeReportCardDetail.examination as any)?.academic_year || 'Current'}
                    </span>
                  </div>
                </div>

                {/* Performance Summary Cards */}
                <div className="grid grid-cols-2 md:grid-cols-5 gap-2.5 text-center">
                  <div className="p-2.5 rounded-lg bg-slate-100/70 border border-slate-200">
                    <p className="text-[10px] text-slate-500 font-semibold uppercase">Total Marks</p>
                    <p className="text-sm font-black text-slate-900 mt-0.5">
                      {activeReportCardDetail.summary?.total_obtained} <span className="text-xs text-slate-400 font-normal">/ {activeReportCardDetail.summary?.total_max_marks}</span>
                    </p>
                  </div>
                  <div className="p-2.5 rounded-lg bg-slate-100/70 border border-slate-200">
                    <p className="text-[10px] text-slate-500 font-semibold uppercase">Percentage</p>
                    <p className="text-sm font-black text-primary-700 mt-0.5">
                      {activeReportCardDetail.summary?.percentage}%
                    </p>
                  </div>
                  <div className="p-2.5 rounded-lg bg-slate-100/70 border border-slate-200">
                    <p className="text-[10px] text-slate-500 font-semibold uppercase">Overall Grade</p>
                    <p className="text-sm font-black text-emerald-700 mt-0.5">
                      {activeReportCardDetail.summary?.grade || 'N/A'}
                    </p>
                  </div>
                  <div className="p-2.5 rounded-lg bg-slate-100/70 border border-slate-200">
                    <p className="text-[10px] text-slate-500 font-semibold uppercase">GPA</p>
                    <p className="text-sm font-black text-purple-700 mt-0.5">
                      {activeReportCardDetail.summary?.gpa ?? 'N/A'}
                    </p>
                  </div>
                  <div className="p-2.5 rounded-lg bg-slate-100/70 border border-slate-200 col-span-2 md:col-span-1">
                    <p className="text-[10px] text-slate-500 font-semibold uppercase">Result</p>
                    <p className="text-sm font-black text-emerald-600 mt-0.5 uppercase">
                      {activeReportCardDetail.summary?.result || 'Passed'}
                    </p>
                  </div>
                </div>

                {/* Subject-Wise Marks Breakdown Table */}
                <div className="space-y-1.5 overflow-x-auto">
                  <table className="w-full text-xs">
                    <thead>
                      <tr className="border-b-2 border-slate-300 text-slate-600 text-left font-bold bg-slate-50">
                        <th className="py-2 px-2.5">#</th>
                        <th className="py-2 px-2.5">Subject</th>
                        <th className="py-2 px-2.5 text-center">Max Marks</th>
                        <th className="py-2 px-2.5 text-center">Min Passing</th>
                        <th className="py-2 px-2.5 text-center">Obtained</th>
                        <th className="py-2 px-2.5 text-center">Percent</th>
                        <th className="py-2 px-2.5 text-center">Grade</th>
                        <th className="py-2 px-2.5">Teacher Remarks</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {activeReportCardDetail.subjects?.map((sub: any, idx: number) => {
                        const marksNum = Number(sub.marks_obtained || 0)
                        const maxNum = Number(sub.max_marks || 100)
                        const pct = Math.round((marksNum / maxNum) * 100)
                        return (
                          <tr key={idx} className="hover:bg-slate-50/50">
                            <td className="py-2 px-2.5 text-slate-500">{idx + 1}</td>
                            <td className="py-2 px-2.5 font-bold text-slate-900">{sub.subject_name}</td>
                            <td className="py-2 px-2.5 text-center text-slate-600">{sub.max_marks}</td>
                            <td className="py-2 px-2.5 text-center text-slate-500">{sub.passing_marks || 35}</td>
                            <td className="py-2 px-2.5 text-center font-bold text-slate-900">{sub.marks_obtained}</td>
                            <td className="py-2 px-2.5 text-center font-semibold text-slate-700">{pct}%</td>
                            <td className="py-2 px-2.5 text-center font-black text-primary-700">{sub.grade || 'A'}</td>
                            <td className="py-2 px-2.5 text-slate-600 italic text-[11px]">{sub.remarks || 'Satisfactory progress'}</td>
                          </tr>
                        )
                      })}
                    </tbody>
                  </table>
                </div>

                {/* Qualitative Evaluation & Signatures */}
                <div className="space-y-4 pt-2">
                  <div className="p-3 rounded-lg bg-slate-50 text-xs border border-slate-200/70 space-y-1">
                    <p className="font-bold text-slate-800">Faculty & Mentorship Remarks:</p>
                    <p className="text-slate-600 italic">
                      "{(activeReportCardDetail.summary as any)?.remarks || (activeReportCardDetail as any)?.teacher_remarks || 'Commendable dedication and consistent intellectual curiosity across all subjects.'}"
                    </p>
                  </div>

                  <div className="flex items-end justify-between pt-8 text-[11px] text-slate-500">
                    <div className="text-center">
                      <div className="border-b border-slate-400 w-32 mb-1 mx-auto"></div>
                      <p className="font-bold text-slate-800">Class Mentor</p>
                    </div>
                    <div className="text-center">
                      <div className="border-b border-slate-400 w-32 mb-1 mx-auto"></div>
                      <p className="font-bold text-slate-800">Exam Controller</p>
                    </div>
                    <div className="text-center">
                      <div className="border-b border-slate-400 w-36 mb-1 mx-auto"></div>
                      <p className="font-bold text-slate-800">Director / Principal</p>
                    </div>
                  </div>
                </div>
              </div>
            )}

            {/* Modal Close Action */}
            <div className="flex justify-end pt-2 border-t border-gray-100 print:hidden">
              <button
                type="button"
                onClick={() => setSelectedReportCardExamId(null)}
                className="px-4 py-2 rounded-lg text-xs font-medium text-gray-600 hover:bg-gray-100 transition-colors"
              >
                Close Report Card
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ─── Student In-App Video Lecture Stream Player ─── */}
      <Modal
        isOpen={!!selectedVideoPlayback}
        onClose={() => setSelectedVideoPlayback(null)}
        title={selectedVideoPlayback?.title || 'Classroom Video Lecture'}
      >
        <div className="space-y-3">
          {selectedVideoPlayback && (
            <>
              <div className="rounded-xl overflow-hidden bg-black shadow-inner">
                <video
                  src={selectedVideoPlayback.file_url}
                  controls
                  autoPlay
                  className="w-full max-h-[65vh] object-contain mx-auto"
                />
              </div>
              <div className="flex items-center justify-between text-xs text-gray-600 pt-1">
                <div>
                  <span className="font-semibold text-gray-900">{selectedVideoPlayback.standard_name}</span>
                  {selectedVideoPlayback.subject_name && ` • ${selectedVideoPlayback.subject_name}`}
                  <span className="ml-2 px-2 py-0.5 rounded-full text-[10px] font-bold bg-rose-100 text-rose-800">
                    {selectedVideoPlayback.file_type}
                  </span>
                </div>
                <div className="font-mono text-[11px] text-gray-500">
                  {(selectedVideoPlayback.file_size_bytes / (1024 * 1024)).toFixed(1)} MB
                </div>
              </div>
              {selectedVideoPlayback.description && (
                <p className="text-xs text-gray-500 bg-gray-50 p-2.5 rounded-lg border border-gray-200">
                  {selectedVideoPlayback.description}
                </p>
              )}
              <div className="flex justify-end gap-2 pt-2 border-t border-gray-100">
                <a
                  href={selectedVideoPlayback.file_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  download
                  className="px-3 py-1.5 rounded-lg text-xs font-medium border border-gray-300 text-gray-700 hover:bg-gray-50 inline-flex items-center gap-1.5"
                >
                  <Download className="w-3.5 h-3.5" /> Download
                </a>
                <button
                  type="button"
                  onClick={() => setSelectedVideoPlayback(null)}
                  className="px-4 py-1.5 rounded-lg text-xs font-bold bg-primary-600 text-white hover:bg-primary-700"
                >
                  Done
                </button>
              </div>
            </>
          )}
        </div>
      </Modal>

      <LibraryReaderModal
        item={activeLibraryReaderItem}
        policies={libraryPoliciesData}
        onClose={() => setActiveLibraryReaderItem(null)}
        onProgressUpdated={() => void refetchMaterials()}
        onAskDoubt={(citation) => {
          if (navigator?.clipboard) void navigator.clipboard.writeText(citation)
          toast.success(`Doubt citation copied — paste into Batch Doubt Chat! (${citation})`)
        }}
      />
    </div>
  )
}


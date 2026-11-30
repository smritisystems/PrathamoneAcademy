/**
 * @file        Courses.tsx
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
 * @created     2026-11-03
 * @updated     2026-11-30
 *
 * @description Enterprise Study Materials & Digital Content management hub comprising 8 dedicated workspaces, live database persistence, and Rule 010 View-First governance.
 */

import React, { useState, useMemo, useEffect } from 'react'
import { Link, useNavigate, useLocation, useInRouterContext, MemoryRouter } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  BookOpen, FileText, Download, Plus, Search, Filter, Trash2, Edit,
  Clock, CheckCircle, ExternalLink, FileQuestion, BookMarked, Layers,
  Sparkles, Check, AlertCircle, X, GraduationCap, ChevronRight, Hash,
  Library, UploadCloud, Video, Settings, Save, Lock, LockOpen, Eye,
  Printer, CheckCircle2, Shield, AlertTriangle, PlayCircle, FolderOpen,
  BarChart3, ClipboardList, Users, Headphones
} from 'lucide-react'
import toast from 'react-hot-toast'

import { libraryApi, standardsApi, subjectsApi, divisionsApi } from '../api/endpoints'
import type { StudyMaterialItem, Standard, AcademicSubject as Subject, Division, LibraryScopeEntry, LibraryPolicies } from '../types'
import { useAuthStore } from '../store/authStore'
import { useEditModeStore } from '../store/editModeStore'
import { useEnvironmentStore } from '../store/environmentStore'
import { EditModeBar, LockedButton, LockedIconButton, DeleteConfirmationModal, SortableHeader, TableSortSelect, TableSortOption, ContextualHelpButton } from '../components/common'
import { useTableSort } from '../hooks/useTableSort'
import Modal from '../components/Modal'
import LibraryReaderModal from '../components/library/LibraryReaderModal'

export type CoursesTab =
  | 'overview'
  | 'repository'
  | 'upload'
  | 'notes'
  | 'question-banks'
  | 'video-lectures'
  | 'syllabi'
  | 'settings'

interface TabInfo {
  id: CoursesTab
  label: string
  route: string
  icon: React.ComponentType<{ className?: string }>
}

const COURSES_TABS: TabInfo[] = [
  { id: 'overview', label: 'Overview', route: '/library/overview', icon: BookOpen },
  { id: 'repository', label: 'Master Library', route: '/library/repository', icon: Library },
  { id: 'upload', label: 'Upload Content', route: '/library/upload', icon: UploadCloud },
  { id: 'notes', label: 'Chapter Notes', route: '/library/notes', icon: FileText },
  { id: 'question-banks', label: 'Question Banks & PYQs', route: '/library/question-banks', icon: FileQuestion },
  { id: 'video-lectures', label: 'Video & Audio', route: '/library/video-lectures', icon: Video },
  { id: 'syllabi', label: 'Playlists & Syllabi', route: '/library/syllabi', icon: Sparkles },
  { id: 'settings', label: 'Storage Policies', route: '/library/settings', icon: Settings },
]

interface ProgramItem {
  id: string
  name: string
  category: 'School Board' | 'Competitive Exam' | 'Foundation'
  target: string
  duration: string
  subjects: string[]
  standardsCovered: string
}

const COACHING_PROGRAMS: ProgramItem[] = [
  {
    id: 'cbse-11-12',
    name: 'CBSE Senior Secondary (Class 11 & 12)',
    category: 'School Board',
    target: 'CBSE Board Exams + Entrance Foundations',
    duration: '2 Years',
    subjects: ['Physics', 'Chemistry', 'Mathematics', 'Biology'],
    standardsCovered: 'Standard 11, Standard 12',
  },
  {
    id: 'state-11-12',
    name: 'Maharashtra State Board HSC (11th & 12th)',
    category: 'School Board',
    target: 'State Board Exams + MHT-CET',
    duration: '2 Years',
    subjects: ['Physics', 'Chemistry', 'Mathematics', 'Biology'],
    standardsCovered: 'Standard 11, Standard 12',
  },
  {
    id: 'jee-main-adv',
    name: 'IIT-JEE Target (Main & Advanced)',
    category: 'Competitive Exam',
    target: 'IITs, NITs, IIITs Engineering Entrance',
    duration: '2 Years Intensive',
    subjects: ['Advanced Physics', 'Physical & Organic Chemistry', 'Higher Mathematics'],
    standardsCovered: 'Standard 11 & 12 Coaching',
  },
  {
    id: 'neet-ug',
    name: 'NEET-UG Medical Entrance Intensive',
    category: 'Competitive Exam',
    target: 'AIIMS, Govt Medical Colleges Entrance',
    duration: '2 Years Intensive',
    subjects: ['Botany', 'Zoology', 'Physics', 'Chemistry'],
    standardsCovered: 'Standard 11 & 12 Coaching',
  },
  {
    id: 'secondary-8-10',
    name: 'Secondary Board Excellence (Class 8–10)',
    category: 'School Board',
    target: 'CBSE / ICSE / SSC 10th Board Exams',
    duration: '1 Year per Standard',
    subjects: ['Mathematics', 'Science', 'English', 'Social Science'],
    standardsCovered: 'Standard 8, 9, 10',
  },
  {
    id: 'olympiad-foundation',
    name: 'Junior Science & Math Olympiad Foundation',
    category: 'Foundation',
    target: 'NTSE, Homi Bhabha, Mathematics Olympiad',
    duration: '1 Year Program',
    subjects: ['Logical Reasoning', 'Advanced Math', 'Experimental Science'],
    standardsCovered: 'Standard 6 to 9',
  },
]

function CoursesContent() {
  const navigate = useNavigate()
  const location = useLocation()
  const queryClient = useQueryClient()
  const { selectedInstitutionId } = useAuthStore()
  const isTrainingMode = useEnvironmentStore((s) => s.isTrainingMode)

  const editScope = 'academic:study_materials'
  const isEditMode = useEditModeStore((s) => !!s.scopes[editScope])

  // Synchronize Tab with Route (/library/* or /courses/*)
  const getTabFromPath = (path: string): CoursesTab => {
    if (path.includes('/repository')) return 'repository'
    if (path.includes('/upload')) return 'upload'
    if (path.includes('/notes')) return 'notes'
    if (path.includes('/question-banks')) return 'question-banks'
    if (path.includes('/video-lectures')) return 'video-lectures'
    if (path.includes('/syllabi')) return 'syllabi'
    if (path.includes('/settings')) return 'settings'
    return 'overview'
  }

  const [activeTab, setActiveTab] = useState<CoursesTab>(() => getTabFromPath(location.pathname))

  useEffect(() => {
    const tabFromPath = getTabFromPath(location.pathname)
    if (tabFromPath !== activeTab) {
      setActiveTab(tabFromPath)
    }
  }, [location.pathname])

  const handleTabChange = (tabId: CoursesTab, targetRoute: string) => {
    setActiveTab(tabId)
    navigate(targetRoute)
  }

  // Search & Filters for Repository & Workspaces
  const [searchQuery, setSearchQuery] = useState('')
  const [selectedStandardId, setSelectedStandardId] = useState<number | undefined>(undefined)
  const [selectedSubjectId, setSelectedSubjectId] = useState<number | undefined>(undefined)
  const [selectedFileType, setSelectedFileType] = useState<string>('All')
  const [selectedProgramCat, setSelectedProgramCat] = useState<string>('all')

  // Modals state
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [editingMaterial, setEditingMaterial] = useState<StudyMaterialItem | null>(null)
  const [materialToDelete, setMaterialToDelete] = useState<StudyMaterialItem | null>(null)
  const [previewMaterial, setPreviewMaterial] = useState<StudyMaterialItem | null>(null)
  const [engagementItemId, setEngagementItemId] = useState<number | null>(null)
  const [homeworkAssignItem, setHomeworkAssignItem] = useState<StudyMaterialItem | null>(null)
  const [hwDueDate, setHwDueDate] = useState<string>(() => new Date(Date.now() + 3 * 86400000).toISOString().slice(0, 10))
  const [hwInstructions, setHwInstructions] = useState<string>('')
  const [showCollectionModal, setShowCollectionModal] = useState<boolean>(false)
  const [colTitle, setColTitle] = useState<string>('')
  const [colType, setColType] = useState<string>('playlist')
  const [colExamTrack, setColExamTrack] = useState<string>('')

  // Upload Form state
  const [uploadMode, setUploadMode] = useState<'file' | 'link'>('file')
  const [selectedUploadFile, setSelectedUploadFile] = useState<File | null>(null)
  const [formStandardId, setFormStandardId] = useState<number | ''>('')
  const [formSubjectId, setFormSubjectId] = useState<number | ''>('')
  const [formDivisionId, setFormDivisionId] = useState<number | ''>('')
  const [formTitle, setFormTitle] = useState('')
  const [formDescription, setFormDescription] = useState('')
  const [formFileType, setFormFileType] = useState('Notes')
  const [formResourceKind, setFormResourceKind] = useState('notes')
  const [formChapterTag, setFormChapterTag] = useState('')
  const [formExamTrack, setFormExamTrack] = useState('')
  const [formAllowDownload, setFormAllowDownload] = useState(true)
  const [formExtraScopes, setFormExtraScopes] = useState<LibraryScopeEntry[]>([])
  const [formFileUrl, setFormFileUrl] = useState('')
  const [formFileSizeKB, setFormFileSizeKB] = useState<number>(1850)

  // Persisted Institutional Settings State
  const [maxUploadSizeMB, setMaxUploadSizeMB] = useState<number>(50)
  const [allowOfflineDownload, setAllowOfflineDownload] = useState<boolean>(true)
  const [enableWatermarking, setEnableWatermarking] = useState<boolean>(true)
  const [enableAnnotations, setEnableAnnotations] = useState<boolean>(true)
  const [storageProvider, setStorageProvider] = useState<string>('local')

  // ─── Data Queries ───────────────────────────────────────────────────────────

  // 1. Unified Digital Library Analytics Ribbon
  const { data: libraryAnalytics } = useQuery({
    queryKey: ['library', 'analytics', selectedInstitutionId],
    queryFn: async () => (await libraryApi.getAnalyticsSummary()).data,
    staleTime: 2 * 60 * 1000,
    placeholderData: (prev) => prev,
  })

  // 2. Unified Digital Library List
  const { data: materialsData, isLoading: isMaterialsLoading } = useQuery({
    queryKey: [
      'library',
      'items',
      selectedInstitutionId,
      selectedStandardId,
      selectedSubjectId,
      selectedFileType,
      searchQuery,
    ],
    queryFn: async () => {
      const subjFilter = resolveSubjectSelection(selectedSubjectId, false)
      const res = await libraryApi.listItems({
        standard_id: selectedStandardId,
        ...subjFilter,
        resource_kind: selectedFileType !== 'All' ? selectedFileType : undefined,
        search: searchQuery.trim() || undefined,
        limit: 120,
      })
      return res.data
    },
    staleTime: 60 * 1000,
    placeholderData: (prev) => prev,
  })

  // 3. Curated Library Collections & Playlists
  const { data: collectionsData } = useQuery({
    queryKey: ['library', 'collections', selectedInstitutionId],
    queryFn: async () => (await libraryApi.listCollections()).data,
    staleTime: 2 * 60 * 1000,
  })

  // 4. Persisted Library Storage Policies (InstitutionSetting)
  const { data: policiesData } = useQuery({
    queryKey: ['library', 'policies', selectedInstitutionId],
    queryFn: async () => (await libraryApi.getPolicies()).data.policies,
    staleTime: 5 * 60 * 1000,
  })

  useEffect(() => {
    if (policiesData) {
      setMaxUploadSizeMB(policiesData.max_upload_mb ?? 50)
      setAllowOfflineDownload(policiesData.allow_offline_download ?? true)
      setEnableWatermarking(policiesData.enable_pdf_watermark ?? true)
      setEnableAnnotations(policiesData.enable_student_annotations ?? true)
    }
  }, [policiesData])

  // 5. Item Cohort Engagement Detail
  const { data: engagementDetail, isLoading: loadingEngagement } = useQuery({
    queryKey: ['library', 'engagement', engagementItemId],
    queryFn: async () => (engagementItemId ? (await libraryApi.getItemEngagement(engagementItemId)).data : null),
    enabled: Boolean(engagementItemId),
  })

  const MATERIAL_SORT_OPTIONS: TableSortOption[] = [
    { key: 'title', label: 'Material Title' },
    { key: 'standard_name', label: 'Class / Standard' },
    { key: 'subject_name', label: 'Subject' },
    { key: 'file_type', label: 'Resource Type' },
    { key: 'file_size', label: 'File Size', type: 'number' as const },
    { key: 'created_at', label: 'Published Date', type: 'date' as const, defaultDirection: 'desc' as const },
  ]

  const materialsList = materialsData?.items ?? []
  const {
    sortedData: sortedMaterials,
    sortKey: materialSortKey,
    sortDirection: materialSortDirection,
    requestSort: requestMaterialSort,
    setSort: setMaterialSort,
    clearSort: clearMaterialSort,
  } = useTableSort(materialsList, {
    initialKey: 'created_at',
    initialDirection: 'desc',
    initialType: 'date',
  })

  // 3. Standards, Subjects, Divisions (Cached Masters)
  const { data: standards = [] } = useQuery({
    queryKey: ['standards', selectedInstitutionId],
    queryFn: async () => (await standardsApi.list(selectedInstitutionId ?? undefined)).data,
    staleTime: 10 * 60 * 1000,
    placeholderData: (prev) => prev,
  })

  const { data: subjects = [] } = useQuery({
    queryKey: ['subjects', selectedInstitutionId],
    queryFn: async () => (await subjectsApi.list()).data,
    staleTime: 10 * 60 * 1000,
    placeholderData: (prev) => prev,
  })

  const { data: divisions = [] } = useQuery({
    queryKey: ['divisions', selectedInstitutionId],
    queryFn: async () => (await divisionsApi.list(selectedInstitutionId ?? undefined)).data,
    staleTime: 10 * 60 * 1000,
    placeholderData: (prev) => prev,
  })

  const { data: formStandardSubjects = [] } = useQuery({
    queryKey: ['subjects-by-standard', formStandardId],
    queryFn: async () => formStandardId ? (await subjectsApi.list({ standard_id: formStandardId })).data : [],
    enabled: Boolean(formStandardId),
    staleTime: 5 * 60 * 1000,
    placeholderData: (prev) => prev,
  })

  const filteredFormSubjects = useMemo(() => {
    if (!formStandardId) return subjects
    return formStandardSubjects.length > 0 ? formStandardSubjects : subjects
  }, [subjects, formStandardId, formStandardSubjects])

  const filteredFormDivisions = useMemo(() => {
    if (!formStandardId) return divisions
    return divisions.filter((d: Division) => d.standard_id === formStandardId)
  }, [divisions, formStandardId])

  const resolveSubjectSelection = (
    rawId: number | '' | undefined,
    preferStandardSubjects: boolean = false,
  ): { subject_id?: number; canonical_subject_id?: number } => {
    if (!rawId) return {}
    const idNum = Number(rawId)
    const pool = preferStandardSubjects
      ? [...filteredFormSubjects, ...subjects]
      : [...subjects, ...filteredFormSubjects]
    const match = pool.find((s: Subject) => s.id === idNum)
    if (!match) return { subject_id: idNum }
    const isCanonicalOnly =
      match.canonical_subject_id != null &&
      match.standard_id == null &&
      match.id === match.canonical_subject_id
    if (isCanonicalOnly) {
      return { canonical_subject_id: match.canonical_subject_id! }
    }
    return {
      subject_id: match.id,
      ...(match.canonical_subject_id != null ? { canonical_subject_id: match.canonical_subject_id } : {}),
    }
  }

  // ─── Mutations ──────────────────────────────────────────────────────────────

  const saveMutation = useMutation({
    mutationFn: async () => {
      if (!formTitle.trim()) {
        throw new Error('Please enter a Resource Title.')
      }

      const resolvedSubject = resolveSubjectSelection(formSubjectId, true)

      if (editingMaterial) {
        return (
          await libraryApi.updateItem(editingMaterial.id, {
            standard_id: formStandardId ? Number(formStandardId) : null,
            subject_id: formSubjectId ? (resolvedSubject.subject_id ?? null) : null,
            canonical_subject_id: formSubjectId ? (resolvedSubject.canonical_subject_id ?? null) : null,
            division_id: formDivisionId ? Number(formDivisionId) : null,
            title: formTitle.trim(),
            description: formDescription.trim() || undefined,
            file_type: formFileType,
            resource_kind: formResourceKind,
            chapter_tag: formChapterTag.trim() || undefined,
            exam_track: formExamTrack.trim() || undefined,
            allow_download: formAllowDownload,
            scopes: formExtraScopes,
            ...(editingMaterial.has_binary ? {} : { file_url: formFileUrl.trim() || editingMaterial.file_url }),
          })
        ).data
      }

      if (uploadMode === 'file' && selectedUploadFile) {
        const fd = new FormData()
        fd.append('file', selectedUploadFile)
        fd.append('title', formTitle.trim())
        if (formDescription.trim()) fd.append('description', formDescription.trim())
        if (formStandardId) fd.append('standard_id', String(formStandardId))
        if (resolvedSubject.subject_id != null) fd.append('subject_id', String(resolvedSubject.subject_id))
        if (resolvedSubject.canonical_subject_id != null) {
          fd.append('canonical_subject_id', String(resolvedSubject.canonical_subject_id))
        }
        if (formDivisionId) fd.append('division_id', String(formDivisionId))
        fd.append('file_type', formFileType)
        fd.append('resource_kind', formResourceKind)
        if (formChapterTag.trim()) fd.append('chapter_tag', formChapterTag.trim())
        if (formExamTrack.trim()) fd.append('exam_track', formExamTrack.trim())
        fd.append('allow_download', String(formAllowDownload))
        if (formExtraScopes.length > 0) fd.append('scopes_json', JSON.stringify(formExtraScopes))
        return (await libraryApi.uploadItem(fd)).data
      }

      if (!formFileUrl.trim()) {
        throw new Error('Please select a file to upload or enter an external Resource URL.')
      }
      return (
        await libraryApi.createLinkItem({
          standard_id: formStandardId ? Number(formStandardId) : null,
          subject_id: resolvedSubject.subject_id ?? null,
          canonical_subject_id: resolvedSubject.canonical_subject_id ?? null,
          division_id: formDivisionId ? Number(formDivisionId) : null,
          title: formTitle.trim(),
          description: formDescription.trim() || undefined,
          file_type: formFileType,
          resource_kind: formResourceKind,
          file_url: formFileUrl.trim(),
          chapter_tag: formChapterTag.trim() || undefined,
          exam_track: formExamTrack.trim() || undefined,
          allow_download: formAllowDownload,
          scopes: formExtraScopes,
        })
      ).data
    },
    onSuccess: () => {
      toast.success('Digital Library resource saved cleanly!')
      queryClient.invalidateQueries({ queryKey: ['library'] })
      setSelectedUploadFile(null)
      handleCloseModal()
      if (activeTab === 'upload') {
        navigate('/library/repository')
      }
    },
    onError: (err: any) => {
      toast.error(err.response?.data?.detail || err.message || 'Failed to save library item')
    },
  })

  const deleteMutation = useMutation({
    mutationFn: async (id: number) => (await libraryApi.deleteItem(id)).data,
    onSuccess: (data) => {
      toast.success(data.message || 'Resource deleted cleanly.')
      queryClient.invalidateQueries({ queryKey: ['library'] })
      setMaterialToDelete(null)
    },
    onError: (err: any) => {
      toast.error(err.response?.data?.detail || 'Failed to delete library item')
    },
  })

  const savePoliciesMutation = useMutation({
    mutationFn: async () =>
      (
        await libraryApi.updatePolicies({
          max_upload_mb: maxUploadSizeMB,
          allow_offline_download: allowOfflineDownload,
          enable_pdf_watermark: enableWatermarking,
          enable_student_annotations: enableAnnotations,
        })
      ).data,
    onSuccess: () => {
      toast.success('Institutional Library Policies saved to database.')
      queryClient.invalidateQueries({ queryKey: ['library', 'policies'] })
    },
    onError: (err: any) => {
      toast.error(err.response?.data?.detail || 'Failed to save library policies')
    },
  })

  const createCollectionMutation = useMutation({
    mutationFn: async () => {
      const colSubject = resolveSubjectSelection(selectedSubjectId, false)
      return (
        await libraryApi.createCollection({
          title: colTitle.trim(),
          collection_type: colType,
          exam_track: colExamTrack.trim() || undefined,
          standard_id: selectedStandardId,
          ...colSubject,
        })
      ).data
    },
    onSuccess: () => {
      toast.success('Curated playlist / syllabus pack created.')
      setShowCollectionModal(false)
      setColTitle('')
      setColExamTrack('')
      queryClient.invalidateQueries({ queryKey: ['library', 'collections'] })
    },
    onError: (err: any) => {
      toast.error(err.response?.data?.detail || 'Failed to create playlist')
    },
  })

  const assignHomeworkMutation = useMutation({
    mutationFn: async () => {
      if (!homeworkAssignItem) throw new Error('No resource selected')
      const targetStd = homeworkAssignItem.standard_id || standards[0]?.id
      if (!targetStd) throw new Error('Target Standard missing on item.')
      return (
        await libraryApi.assignReadingHomework(homeworkAssignItem.id, {
          standard_id: Number(targetStd),
          subject_id: homeworkAssignItem.subject_id || subjects[0]?.id,
          division_id: homeworkAssignItem.division_id,
          due_date: hwDueDate,
          instructions: hwInstructions.trim() || undefined,
        })
      ).data
    },
    onSuccess: (res) => {
      toast.success(`Reading Homework ${res.assignment_code} assigned cleanly!`)
      setHomeworkAssignItem(null)
      setHwInstructions('')
    },
    onError: (err: any) => {
      toast.error(err.response?.data?.detail || err.message || 'Failed to assign reading homework')
    },
  })

  // ─── Handlers ──────────────────────────────────────────────────────────────

  const handleOpenAdd = () => {
    if (!isEditMode) {
      toast.error('Locked in View Mode: Enable Edit Mode above to upload or manage library content.')
      return
    }
    setEditingMaterial(null)
    setUploadMode('file')
    setSelectedUploadFile(null)
    setFormStandardId(standards[0]?.id || '')
    setFormSubjectId(subjects[0]?.id || '')
    setFormDivisionId('')
    setFormTitle('')
    setFormDescription('')
    setFormFileType('Notes')
    setFormResourceKind('notes')
    setFormChapterTag('')
    setFormExamTrack('')
    setFormAllowDownload(true)
    setFormExtraScopes([])
    setFormFileUrl('')
    setFormFileSizeKB(1850)
    setIsModalOpen(true)
  }

  const handleOpenEdit = (material: StudyMaterialItem) => {
    if (!isEditMode) {
      toast.error('Locked in View Mode: Enable Edit Mode above to edit library content.')
      return
    }
    setEditingMaterial(material)
    setUploadMode(material.has_binary ? 'file' : 'link')
    setSelectedUploadFile(null)
    setFormStandardId(material.standard_id || '')
    const matchedSubject = [...filteredFormSubjects, ...subjects].find(
      (s: Subject) =>
        (material.subject_id != null && s.id === material.subject_id) ||
        (material.canonical_subject_id != null && s.canonical_subject_id === material.canonical_subject_id),
    )
    setFormSubjectId(matchedSubject?.id ?? material.subject_id ?? material.canonical_subject_id ?? '')
    setFormDivisionId(material.division_id || '')
    setFormTitle(material.title)
    setFormDescription(material.description || '')
    setFormFileType(material.file_type || 'Notes')
    setFormResourceKind(material.resource_kind || 'notes')
    setFormChapterTag(material.chapter_tag || '')
    setFormExamTrack(material.exam_track || '')
    setFormAllowDownload(material.allow_download ?? true)
    setFormExtraScopes(material.scopes || [])
    setFormFileUrl(material.file_url)
    setFormFileSizeKB(Math.round(material.file_size_bytes / 1024) || 1500)
    setIsModalOpen(true)
  }

  const toggleExtraScopeStandard = (stdId: number) => {
    setFormExtraScopes((prev) => {
      const exists = prev.some((s) => s.standard_id === stdId && !s.division_id)
      if (exists) return prev.filter((s) => !(s.standard_id === stdId && !s.division_id))
      return [...prev, { standard_id: stdId }]
    })
  }

  const handleCloseModal = () => {
    setIsModalOpen(false)
    setEditingMaterial(null)
  }

  const formatBytes = (bytes: number) => {
    if (!bytes || bytes === 0) return '0 KB'
    const k = 1024
    const sizes = ['Bytes', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i]
  }

  const getFileTypeBadge = (type: string) => {
    switch (type) {
      case 'Formula Sheet':
        return 'bg-purple-50 text-purple-700 border-purple-200'
      case 'Question Bank':
        return 'bg-amber-50 text-amber-700 border-amber-200'
      case 'Assignment':
        return 'bg-primary-50 text-primary-700 border-blue-200'
      case 'Revision':
        return 'bg-emerald-50 text-emerald-700 border-emerald-200'
      case 'Video Lecture':
        return 'bg-rose-50 text-rose-700 border-rose-200'
      case 'Syllabus':
        return 'bg-indigo-50 text-indigo-700 border-indigo-200'
      default:
        return 'bg-slate-50 text-slate-700 border-slate-200'
    }
  }

  // Filtered materials by type for specialized views
  const notesMaterials = useMemo(
    () =>
      materialsData?.items?.filter(
        (m) => ['notes', 'ebook', 'syllabus', 'slides'].includes((m.resource_kind || '').toLowerCase()) || m.file_type === 'Notes' || m.file_type === 'Revision',
      ) ?? [],
    [materialsData?.items]
  )

  const questionBankMaterials = useMemo(
    () =>
      materialsData?.items?.filter(
        (m) => (m.resource_kind || '').toLowerCase() === 'pyq' || m.file_type === 'Question Bank' || m.file_type === 'Assignment',
      ) ?? [],
    [materialsData?.items]
  )

  const videoLectureMaterials = useMemo(
    () =>
      materialsData?.items?.filter(
        (m) =>
          ['video', 'audio', 'eduboard_recording'].includes((m.resource_kind || '').toLowerCase()) ||
          m.file_type === 'Video' ||
          m.file_type === 'Lecture Recording' ||
          m.file_type === 'Video Lecture' ||
          m.file_url.endsWith('.webm') ||
          m.file_url.endsWith('.mp4') ||
          m.file_url.includes('/eduboard/attachments/'),
      ) ?? [],
    [materialsData?.items]
  )

  const [activeVideoPlayer, setActiveVideoPlayer] = useState<StudyMaterialItem | null>(null)

  const filteredPrograms = useMemo(
    () =>
      selectedProgramCat === 'all'
        ? COACHING_PROGRAMS
        : COACHING_PROGRAMS.filter((c) => c.category === selectedProgramCat),
    [selectedProgramCat]
  )

  // Metadata for workspaces
  const tabMetadata: Record<
    CoursesTab,
    {
      title: string
      subtitle: string
      primaryActionLabel?: string
      primaryActionIcon?: React.ComponentType<{ className?: string }>
      primaryActionTarget?: string
      requiresEditMode?: boolean
    }
  > = {
    overview: {
      title: 'Digital Library & Study Materials',
      subtitle: 'Unified eBooks, chapter notes, PYQs, lecture streams, curated playlists, and batch read analytics.',
      primaryActionLabel: 'Upload Resource',
      primaryActionIcon: UploadCloud,
      primaryActionTarget: '/library/upload',
      requiresEditMode: true,
    },
    repository: {
      title: 'Master Library Explorer',
      subtitle: 'Full-text searchable repository with multi-batch mapping, PDF reader, and cohort telemetry.',
      primaryActionLabel: 'Upload Resource',
      primaryActionIcon: UploadCloud,
      primaryActionTarget: '/library/upload',
      requiresEditMode: true,
    },
    upload: {
      title: 'Upload & Multi-Batch Mapping',
      subtitle: 'Upload PDFs, videos, or audio once and share across multiple standards/batches (Rule 011).',
      primaryActionLabel: 'Publish to Library',
      primaryActionIcon: CheckCircle2,
      requiresEditMode: true,
    },
    notes: {
      title: 'eBooks, Chapter Notes & Formula Guides',
      subtitle: 'Interactive PDF reader with page resume sync, bookmarks, and personal study highlights.',
      primaryActionLabel: 'Upload Notes',
      primaryActionIcon: UploadCloud,
      primaryActionTarget: '/library/upload',
      requiresEditMode: true,
    },
    'question-banks': {
      title: 'Question Banks, DPPs & PYQ Archives',
      subtitle: 'Exam-track Previous Year Questions synced seamlessly with Examinations Question Papers.',
      primaryActionLabel: 'Upload PYQ / Bank',
      primaryActionIcon: UploadCloud,
      primaryActionTarget: '/library/upload',
      requiresEditMode: true,
    },
    'video-lectures': {
      title: 'Recorded Lectures & Audio Revision',
      subtitle: 'HTTP 206 seekable video/audio streams and published EduBoard classroom sessions.',
      primaryActionLabel: 'Register Lecture',
      primaryActionIcon: Video,
      primaryActionTarget: '/library/upload',
      requiresEditMode: true,
    },
    syllabi: {
      title: 'Curated Playlists & Curriculum Syllabi',
      subtitle: 'Sequenced chapter packs combining slides, videos, practice sheets, and test blueprints.',
      primaryActionLabel: 'Create Playlist / Pack',
      primaryActionIcon: Sparkles,
      requiresEditMode: true,
    },
    settings: {
      title: 'Storage, Offline & Watermark Policies',
      subtitle: 'Persisted institute governance for upload limits, PDF student watermarks, and offline caching.',
      primaryActionLabel: 'Save Storage Policies',
      primaryActionIcon: Save,
      requiresEditMode: true,
    },
  }

  const currentTabInfo = tabMetadata[activeTab]

  return (
    <div className="space-y-4">
      {/* ─── Training Mode Notice ───────────────────────────────────────────── */}
      {isTrainingMode && (
        <div className="flex items-center gap-3 p-3 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-700 text-xs font-semibold shadow-xs">
          <AlertCircle className="w-4 h-4 text-amber-600 flex-shrink-0" />
          <div className="flex-1">
            <span className="font-bold uppercase tracking-wider mr-2 text-amber-800">Training Mode Active:</span>
            <span>All uploads and study materials are isolated to the training environment. Production digital content is protected.</span>
          </div>
        </div>
      )}

      {/* ─── Global View-First & Scoped Edit Mode Governance Bar ──────────── */}
      <EditModeBar scope={editScope} title="Digital Library & Study Materials" />

      {/* ─── Compact Rule 014 Workspace Command Deck (<=72px) ──────────────── */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 bg-white px-4 py-3 rounded-2xl border border-slate-200/80 shadow-2xs">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-600 to-blue-700 text-white flex items-center justify-center shadow-sm flex-shrink-0">
            <BookOpen className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-base md:text-lg font-black text-slate-900 tracking-tight leading-tight">
              {currentTabInfo.title}
            </h1>
            <p className="text-xs text-slate-500 font-medium leading-tight mt-0.5">
              {currentTabInfo.subtitle}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 flex-wrap">
          <ContextualHelpButton moduleKey="courses" variant="pill" label="Library Help" />
          {currentTabInfo.primaryActionLabel && (
            <>
              {currentTabInfo.requiresEditMode && !isEditMode ? (
                <button
                  type="button"
                  onClick={() => toast.error('Locked in View Mode: Enable Edit Mode above to perform this action.')}
                  className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-bold bg-slate-100 text-slate-400 border border-slate-200 cursor-not-allowed transition-colors"
                  title="Locked in View Mode: Enable Edit Mode above to perform this action"
                >
                  <Lock className="w-3.5 h-3.5 text-slate-400" />
                  <span>{currentTabInfo.primaryActionLabel}</span>
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() => {
                    if (currentTabInfo.primaryActionTarget) {
                      navigate(currentTabInfo.primaryActionTarget)
                    } else if (activeTab === 'upload') {
                      saveMutation.mutate()
                    } else if (activeTab === 'settings') {
                      savePoliciesMutation.mutate()
                    } else if (activeTab === 'syllabi') {
                      setShowCollectionModal(true)
                    } else {
                      handleOpenAdd()
                    }
                  }}
                  className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-bold bg-primary-600 hover:bg-primary-700 text-white shadow-xs transition-all active:scale-95"
                >
                  {currentTabInfo.primaryActionIcon && (
                    <currentTabInfo.primaryActionIcon className="w-3.5 h-3.5" />
                  )}
                  <span>{currentTabInfo.primaryActionLabel}</span>
                </button>
              )}
            </>
          )}

          <Link
            to="/academic"
            className="inline-flex items-center gap-1.5 px-3 py-2 bg-slate-50 hover:bg-slate-100 text-slate-700 border border-slate-200/90 text-xs font-semibold rounded-xl transition-colors"
          >
            <Layers className="w-3.5 h-3.5 text-slate-500" />
            <span>Academic Structure</span>
          </Link>
        </div>
      </div>

      {/* ─── Single-Surface Telemetry KPI Ribbon (Rule 014 <=44px) ────────────── */}
      <div className="h-11 px-4 rounded-xl bg-white border border-slate-200/80 shadow-2xs flex items-center justify-between gap-4 overflow-x-auto text-xs">
        <div className="flex items-center gap-5 whitespace-nowrap">
          <div className="flex items-center gap-1.5">
            <span className="text-slate-500 font-medium">Total Resources:</span>
            <span className="font-mono font-bold text-slate-900">{libraryAnalytics?.total_items ?? materialsData?.total ?? 0}</span>
          </div>
          <span className="w-px h-4 bg-slate-200" />
          <div className="flex items-center gap-1.5">
            <span className="text-slate-500 font-medium">Curated Packs:</span>
            <span className="font-mono font-bold text-indigo-700">{libraryAnalytics?.total_collections ?? collectionsData?.collections?.length ?? 0}</span>
          </div>
          <span className="w-px h-4 bg-slate-200" />
          <div className="flex items-center gap-1.5">
            <span className="text-slate-500 font-medium">Cohort Read Avg:</span>
            <span className="font-mono font-bold text-emerald-700">{libraryAnalytics?.avg_completion_pct ?? 0}%</span>
          </div>
          <span className="w-px h-4 bg-slate-200" />
          <div className="flex items-center gap-1.5">
            <span className="text-slate-500 font-medium">Deduplicated Storage:</span>
            <span className="font-mono font-bold text-amber-700">{formatBytes(libraryAnalytics?.storage_used_bytes ?? 0)}</span>
          </div>
        </div>
        <span className="text-[10px] font-mono font-semibold text-slate-400 hidden sm:inline">
          PRATHAM_DATA_ROOT · {enableWatermarking ? 'WATERMARK ON' : 'WATERMARK OFF'}
        </span>
      </div>

      {/* ─── 8 Dedicated Submenu Workspace Navigation Tabs ─────────────────── */}
      <div className="flex border-b border-slate-200 overflow-x-auto custom-scrollbar gap-1">
        {COURSES_TABS.map((tab) => {
          const isActive = activeTab === tab.id
          const Icon = tab.icon
          return (
            <button
              key={tab.id}
              onClick={() => handleTabChange(tab.id, tab.route)}
              className={`flex items-center gap-2 px-4 py-2.5 text-xs font-bold border-b-2 whitespace-nowrap transition-all ${
                isActive
                  ? 'border-primary-600 text-primary-600 bg-primary-50/50'
                  : 'border-transparent text-slate-500 hover:text-slate-800 hover:border-slate-300'
              }`}
            >
              <Icon className="w-4 h-4 flex-shrink-0" />
              <span>{tab.label}</span>
              {tab.id === 'repository' && (
                <span className="px-1.5 py-0.2 rounded-full text-[10px] bg-slate-100 text-slate-600 font-semibold">
                  {materialsData?.total ?? 0}
                </span>
              )}
            </button>
          )
        })}
      </div>

      {/* ─── TAB 1: OVERVIEW & DASHBOARD ────────────────────────────────────── */}
      {activeTab === 'overview' && (
        <div className="space-y-4 animate-fade-in">
          {/* Quick Access Workspace Cards */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div
              onClick={() => handleTabChange('repository', '/library/repository')}
              className="bg-white p-4 rounded-xl border border-slate-200 hover:border-primary-400 shadow-2xs transition-all cursor-pointer group hover:shadow-sm"
            >
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-lg bg-blue-50 text-blue-600 flex items-center justify-center group-hover:bg-blue-600 group-hover:text-white transition-colors">
                  <Library className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-xs font-bold text-slate-800">Master Library</h3>
                  <p className="text-[11px] text-slate-500">Full-text search & PDF reader</p>
                </div>
              </div>
            </div>

            <div
              onClick={() => handleTabChange('upload', '/library/upload')}
              className="bg-white p-4 rounded-xl border border-slate-200 hover:border-primary-400 shadow-2xs transition-all cursor-pointer group hover:shadow-sm"
            >
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-lg bg-emerald-50 text-emerald-600 flex items-center justify-center group-hover:bg-emerald-600 group-hover:text-white transition-colors">
                  <UploadCloud className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-xs font-bold text-slate-800">Upload Content</h3>
                  <p className="text-[11px] text-slate-500">Upload once, map multi-batch</p>
                </div>
              </div>
            </div>

            <div
              onClick={() => handleTabChange('question-banks', '/library/question-banks')}
              className="bg-white p-4 rounded-xl border border-slate-200 hover:border-primary-400 shadow-2xs transition-all cursor-pointer group hover:shadow-sm"
            >
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-lg bg-amber-50 text-amber-600 flex items-center justify-center group-hover:bg-amber-600 group-hover:text-white transition-colors">
                  <FileQuestion className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-xs font-bold text-slate-800">Question Banks & PYQs</h3>
                  <p className="text-[11px] text-slate-500">Synced with Examinations</p>
                </div>
              </div>
            </div>

            <div
              onClick={() => handleTabChange('syllabi', '/library/syllabi')}
              className="bg-white p-4 rounded-xl border border-slate-200 hover:border-primary-400 shadow-2xs transition-all cursor-pointer group hover:shadow-sm"
            >
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-lg bg-purple-50 text-purple-600 flex items-center justify-center group-hover:bg-purple-600 group-hover:text-white transition-colors">
                  <Sparkles className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-xs font-bold text-slate-800">Curated Playlists</h3>
                  <p className="text-[11px] text-slate-500">Sequenced chapter packs</p>
                </div>
              </div>
            </div>
          </div>

          {/* Recent Uploads Table */}
          <div className="bg-white rounded-xl border border-slate-200/80 shadow-2xs overflow-hidden">
            <div className="px-5 py-4 border-b border-slate-100 flex items-center justify-between">
              <div>
                <h3 className="text-sm font-bold text-slate-800">Recently Published Study Materials</h3>
                <p className="text-xs text-slate-500 mt-0.5">Live database entries available to enrolled students</p>
              </div>
              <button
                type="button"
                onClick={() => handleTabChange('repository', '/courses/repository')}
                className="text-xs font-bold text-primary-600 hover:text-primary-700 flex items-center gap-1"
              >
                <span>View Full Library</span>
                <ChevronRight className="w-3.5 h-3.5" />
              </button>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-200/80 text-slate-500 font-semibold uppercase tracking-wider text-[11px]">
                    <th className="py-3 px-4">Title & Topic</th>
                    <th className="py-3 px-4">Standard & Subject</th>
                    <th className="py-3 px-4">Type</th>
                    <th className="py-3 px-4">Size</th>
                    <th className="py-3 px-4">Published</th>
                    <th className="py-3 px-4 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {isMaterialsLoading && (
                    <tr>
                      <td colSpan={6} className="py-10 text-center text-slate-400">
                        Loading study materials library…
                      </td>
                    </tr>
                  )}
                  {!isMaterialsLoading && (!materialsData?.items || materialsData.items.length === 0) && (
                    <tr>
                      <td colSpan={6} className="py-10 text-center text-slate-400">
                        No study materials found in database.
                      </td>
                    </tr>
                  )}
                  {materialsData?.items?.slice(0, 5).map((mat) => (
                    <tr key={mat.id} className="hover:bg-slate-50/70 transition">
                      <td className="py-3 px-4 font-bold text-slate-900">
                        <div className="flex items-center gap-2">
                          <BookOpen className="w-4 h-4 text-primary-600 flex-shrink-0" />
                          <span>{mat.title}</span>
                        </div>
                      </td>
                      <td className="py-3 px-4">
                        <span className="font-semibold text-slate-800">{mat.standard_name}</span>
                        <span className="text-slate-400 mx-1">•</span>
                        <span className="text-slate-600">{mat.subject_name}</span>
                      </td>
                      <td className="py-3 px-4">
                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-bold border ${getFileTypeBadge(
                            mat.file_type
                          )}`}
                        >
                          {mat.file_type}
                        </span>
                      </td>
                      <td className="py-3 px-4 font-mono text-slate-600">{formatBytes(mat.file_size_bytes)}</td>
                      <td className="py-3 px-4 text-slate-500">{new Date(mat.created_at).toLocaleDateString()}</td>
                      <td className="py-3 px-4 text-right">
                        <div className="flex items-center justify-end gap-1.5">
                          <button
                            type="button"
                            onClick={() => setPreviewMaterial(mat)}
                            className="p-1.5 rounded-lg text-primary-600 hover:bg-primary-50 transition"
                            title="Preview Content"
                          >
                            <Eye className="w-4 h-4" />
                          </button>
                          <a
                            href={mat.file_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="p-1.5 rounded-lg text-slate-500 hover:bg-slate-100 transition"
                            title="Open Link"
                          >
                            <ExternalLink className="w-4 h-4" />
                          </a>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* ─── TAB 2: MASTER REPOSITORY ───────────────────────────────────────── */}
      {activeTab === 'repository' && (
        <div className="space-y-4 animate-fade-in">
          {/* Filters Bar */}
          <div className="bg-white p-4 rounded-xl border border-slate-200/80 shadow-2xs flex flex-col md:flex-row md:items-center justify-between gap-3 flex-wrap">
            <div className="flex items-center gap-2 flex-1 min-w-[240px]">
              <div className="relative flex-1">
                <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
                <input
                  type="text"
                  placeholder="Search materials by title or topic..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full pl-9 pr-3 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-xs font-medium text-slate-800 outline-hidden focus:ring-2 focus:ring-primary-500"
                />
              </div>
            </div>

            <div className="flex items-center gap-2 flex-wrap">
              {/* Standard Filter */}
              <select
                value={selectedStandardId ?? ''}
                onChange={(e) => setSelectedStandardId(e.target.value ? Number(e.target.value) : undefined)}
                className="px-3 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-xs font-medium text-slate-700 outline-hidden focus:ring-2 focus:ring-primary-500"
              >
                <option value="">All Standards</option>
                {standards.map((s: Standard) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </select>

              {/* Subject Filter */}
              <select
                value={selectedSubjectId ?? ''}
                onChange={(e) => setSelectedSubjectId(e.target.value ? Number(e.target.value) : undefined)}
                className="px-3 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-xs font-medium text-slate-700 outline-hidden focus:ring-2 focus:ring-primary-500"
              >
                <option value="">All Subjects</option>
                {subjects.map((s: Subject) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </select>

              {/* File Type Filter */}
              <select
                value={selectedFileType}
                onChange={(e) => setSelectedFileType(e.target.value)}
                className="px-3 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-xs font-medium text-slate-700 outline-hidden focus:ring-2 focus:ring-primary-500"
              >
                <option value="All">All Resource Types</option>
                <option value="Notes">Chapter Notes</option>
                <option value="Question Bank">Question Bank / DPP</option>
                <option value="Formula Sheet">Formula Sheet</option>
                <option value="Assignment">Assignment</option>
                <option value="Revision">Revision Pack</option>
                <option value="Video Lecture">Video Lecture</option>
                <option value="Syllabus">Curriculum Syllabus</option>
              </select>

              {/* Sort Selection Control */}
              <TableSortSelect
                options={MATERIAL_SORT_OPTIONS}
                currentSortKey={materialSortKey}
                currentDirection={materialSortDirection}
                onSortChange={(key, dir) => {
                  const opt = MATERIAL_SORT_OPTIONS.find((o) => o.key === key)
                  setMaterialSort(key, dir, undefined, opt?.type || 'auto')
                }}
                onClear={clearMaterialSort}
                placeholder="Sort Materials..."
              />
            </div>
          </div>

          {/* Master Table */}
          <div className="bg-white rounded-xl border border-slate-200/80 shadow-2xs overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-200/80 text-slate-500 font-semibold uppercase tracking-wider text-[11px]">
                    <SortableHeader
                      columnKey="title"
                      label="Title & Topic"
                      currentSortKey={materialSortKey}
                      currentDirection={materialSortDirection}
                      onSort={requestMaterialSort}
                    />
                    <SortableHeader
                      columnKey="standard_name"
                      label="Class & Division"
                      currentSortKey={materialSortKey}
                      currentDirection={materialSortDirection}
                      onSort={requestMaterialSort}
                    />
                    <SortableHeader
                      columnKey="subject_name"
                      label="Subject"
                      currentSortKey={materialSortKey}
                      currentDirection={materialSortDirection}
                      onSort={requestMaterialSort}
                    />
                    <SortableHeader
                      columnKey="file_type"
                      label="Resource Type"
                      currentSortKey={materialSortKey}
                      currentDirection={materialSortDirection}
                      onSort={requestMaterialSort}
                    />
                    <SortableHeader
                      columnKey="file_size"
                      label="File Size"
                      currentSortKey={materialSortKey}
                      currentDirection={materialSortDirection}
                      onSort={requestMaterialSort}
                      sortType="number"
                    />
                    <SortableHeader
                      columnKey="created_at"
                      label="Published Date"
                      currentSortKey={materialSortKey}
                      currentDirection={materialSortDirection}
                      onSort={requestMaterialSort}
                      sortType="date"
                    />
                    <th className="py-3 px-4 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {isMaterialsLoading && (
                    <tr>
                      <td colSpan={7} className="py-12 text-center text-slate-400">
                        Loading study materials library…
                      </td>
                    </tr>
                  )}
                  {!isMaterialsLoading && (!sortedMaterials || sortedMaterials.length === 0) && (
                    <tr>
                      <td colSpan={7} className="py-12 text-center text-slate-400">
                        No materials found matching criteria.
                      </td>
                    </tr>
                  )}
                  {sortedMaterials.map((mat) => (
                    <tr key={mat.id} className="hover:bg-slate-50/70 transition">
                      <td className="py-3 px-4 font-bold text-slate-900">
                        <div className="flex items-center gap-2">
                          <BookOpen className="w-4 h-4 text-primary-600 flex-shrink-0" />
                          <span>{mat.title}</span>
                        </div>
                        {mat.description && (
                          <p className="text-[11px] font-normal text-slate-500 mt-0.5 truncate max-w-xs">
                            {mat.description}
                          </p>
                        )}
                      </td>
                      <td className="py-3 px-4">
                        <span className="font-semibold text-slate-800">{mat.standard_name}</span>
                        {mat.division_name && (
                          <span className="ml-1 text-[10px] px-1.5 py-0.5 rounded bg-slate-100 text-slate-600 font-semibold">
                            Div {mat.division_name}
                          </span>
                        )}
                      </td>
                      <td className="py-3 px-4 font-semibold text-slate-700">{mat.subject_name}</td>
                      <td className="py-3 px-4">
                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-bold border ${getFileTypeBadge(
                            mat.file_type
                          )}`}
                        >
                          {mat.file_type}
                        </span>
                      </td>
                      <td className="py-3 px-4 font-mono text-slate-600">{formatBytes(mat.file_size_bytes)}</td>
                      <td className="py-3 px-4 text-slate-500">{new Date(mat.created_at).toLocaleDateString()}</td>
                      <td className="py-3 px-4 text-right">
                        <div className="flex items-center justify-end gap-1">
                          <button
                            type="button"
                            onClick={() => setPreviewMaterial(mat)}
                            className="p-1.5 rounded-lg text-primary-600 hover:bg-primary-50 transition"
                            title="Open In-App Reader"
                          >
                            <Eye className="w-4 h-4" />
                          </button>
                          <button
                            type="button"
                            onClick={() => setEngagementItemId(mat.id)}
                            className="p-1.5 rounded-lg text-emerald-600 hover:bg-emerald-50 transition"
                            title="Cohort Read Analytics"
                          >
                            <BarChart3 className="w-4 h-4" />
                          </button>
                          <LockedIconButton
                            isEditMode={isEditMode}
                            onClick={() => setHomeworkAssignItem(mat)}
                            icon={ClipboardList}
                            title="Assign Reading Homework"
                            className="p-1.5 text-indigo-600 hover:bg-indigo-50 rounded-lg transition-colors"
                          />

                          <LockedIconButton
                            isEditMode={isEditMode}
                            onClick={() => handleOpenEdit(mat)}
                            icon={Edit}
                            title="Edit Material & Multi-Scopes"
                            className="p-1.5 text-slate-500 hover:text-primary-600 hover:bg-primary-50 rounded-lg transition-colors"
                          />

                          <LockedIconButton
                            isEditMode={isEditMode}
                            onClick={() => setMaterialToDelete(mat)}
                            icon={Trash2}
                            title="Delete Material"
                            className="p-1.5 text-slate-400 hover:text-rose-600 hover:bg-rose-50 rounded-lg transition-colors"
                          />
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* ─── TAB 3: UPLOAD CONTENT & FILE REGISTRATION ───────────────────────── */}
      {activeTab === 'upload' && (
        <div className="card p-6 bg-white border border-slate-200 rounded-2xl shadow-xs space-y-6 max-w-4xl mx-auto animate-fade-in">
          {!isEditMode && (
            <div className="flex items-center gap-2.5 p-3 rounded-xl bg-amber-50 border border-amber-200 text-amber-800 text-xs font-semibold">
              <Lock className="w-4 h-4 text-amber-600 flex-shrink-0" />
              <span>View Mode Active: Enable Edit Mode above to submit new study material uploads.</span>
            </div>
          )}

          <form
            id="course-upload-form"
            onSubmit={(e) => {
              e.preventDefault()
              if (!isEditMode) {
                toast.error('Locked in View Mode: Enable Edit Mode to upload.')
                return
              }
              saveMutation.mutate()
            }}
            className="space-y-6"
          >
            <div>
              <h3 className="text-sm font-bold text-slate-800 border-b border-slate-200 pb-2 mb-4">
                1. Academic Mapping Details
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Standard / Class *</label>
                  <select
                    disabled={!isEditMode}
                    value={formStandardId}
                    onChange={(e) => {
                      const val = e.target.value ? Number(e.target.value) : ''
                      setFormStandardId(val)
                      setFormSubjectId('')
                      setFormDivisionId('')
                    }}
                    className="input text-xs"
                    required
                  >
                    <option value="">Select Standard</option>
                    {standards.map((s: Standard) => (
                      <option key={s.id} value={s.id}>
                        {s.name}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Subject *</label>
                  <select
                    disabled={!isEditMode || !formStandardId}
                    value={formSubjectId}
                    onChange={(e) => setFormSubjectId(e.target.value ? Number(e.target.value) : '')}
                    className="input text-xs"
                    required
                  >
                    <option value="">Select Subject</option>
                    {filteredFormSubjects.map((s: Subject) => (
                      <option key={s.id} value={s.id}>
                        {s.name}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Division (Optional)</label>
                  <select
                    disabled={!isEditMode || !formStandardId}
                    value={formDivisionId}
                    onChange={(e) => setFormDivisionId(e.target.value ? Number(e.target.value) : '')}
                    className="input text-xs"
                  >
                    <option value="">All Divisions</option>
                    {filteredFormDivisions.map((d: Division) => (
                      <option key={d.id} value={d.id}>
                        Division {d.name}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            </div>

            <div>
              <h3 className="text-sm font-bold text-slate-800 border-b border-slate-200 pb-2 mb-4">
                2. Resource Content & File Metadata
              </h3>
              <div className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Resource Title *</label>
                    <input
                      type="text"
                      disabled={!isEditMode}
                      value={formTitle}
                      onChange={(e) => setFormTitle(e.target.value)}
                      className="input text-xs"
                      placeholder="e.g. Thermodynamics & Heat Transfer Complete Handout"
                      required
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Resource Type *</label>
                    <select
                      disabled={!isEditMode}
                      value={formFileType}
                      onChange={(e) => setFormFileType(e.target.value)}
                      className="input text-xs"
                    >
                      <option value="Notes">Chapter Notes & Handouts</option>
                      <option value="Question Bank">Question Bank / DPP</option>
                      <option value="Formula Sheet">Formula Handbook / Cheat Sheet</option>
                      <option value="Assignment">Graded Assignment</option>
                      <option value="Revision">Revision Pack / Summary</option>
                      <option value="Video Lecture">Video Lecture Reference</option>
                      <option value="Syllabus">Curriculum Syllabus Document</option>
                    </select>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Library Resource Kind</label>
                    <select
                      disabled={!isEditMode}
                      value={formResourceKind}
                      onChange={(e) => setFormResourceKind(e.target.value)}
                      className="input text-xs"
                    >
                      <option value="notes">Chapter Notes</option>
                      <option value="ebook">Textbook / eBook</option>
                      <option value="pyq">PYQ / Question Paper</option>
                      <option value="slides">Slides / Presentation</option>
                      <option value="video">Video Lecture</option>
                      <option value="audio">Audio Revision</option>
                      <option value="syllabus">Curriculum Syllabus</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Chapter / Unit Tag</label>
                    <input
                      type="text"
                      disabled={!isEditMode}
                      value={formChapterTag}
                      onChange={(e) => setFormChapterTag(e.target.value)}
                      className="input text-xs"
                      placeholder="e.g. Ch.3 Electrostatics"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Exam Track</label>
                    <input
                      type="text"
                      disabled={!isEditMode}
                      value={formExamTrack}
                      onChange={(e) => setFormExamTrack(e.target.value)}
                      className="input text-xs"
                      placeholder="e.g. JEE Main / NEET / HSC"
                    />
                  </div>
                </div>

                {/* Upload Mode Switcher: Binary File Upload vs External Link */}
                <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-3">
                  <div className="flex items-center justify-between flex-wrap gap-2">
                    <div className="flex items-center gap-1.5 bg-white p-1 rounded-lg border border-slate-200 text-xs font-bold">
                      <button
                        type="button"
                        onClick={() => setUploadMode('file')}
                        className={`px-3 py-1 rounded-md transition ${uploadMode === 'file' ? 'bg-primary-600 text-white' : 'text-slate-600'}`}
                      >
                        Upload File (PDF / Video / Audio)
                      </button>
                      <button
                        type="button"
                        onClick={() => setUploadMode('link')}
                        className={`px-3 py-1 rounded-md transition ${uploadMode === 'link' ? 'bg-primary-600 text-white' : 'text-slate-600'}`}
                      >
                        External Resource URL
                      </button>
                    </div>
                    <label className="flex items-center gap-2 text-xs font-semibold text-slate-700 cursor-pointer">
                      <input
                        type="checkbox"
                        disabled={!isEditMode}
                        checked={formAllowDownload}
                        onChange={(e) => setFormAllowDownload(e.target.checked)}
                      />
                      <span>Allow Student Offline Download</span>
                    </label>
                  </div>

                  {uploadMode === 'file' ? (
                    <div>
                      <input
                        type="file"
                        disabled={!isEditMode}
                        accept=".pdf,.mp4,.webm,.mp3,.m4a,.wav,.png,.jpg,.jpeg,.ppt,.pptx,.doc,.docx"
                        onChange={(e) => {
                          const f = e.target.files?.[0] || null
                          setSelectedUploadFile(f)
                          if (f && !formTitle.trim()) {
                            setFormTitle(f.name.replace(/\.[^.]+$/, ''))
                          }
                        }}
                        className="block w-full text-xs text-slate-600 file:mr-3 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-xs file:font-bold file:bg-primary-50 file:text-primary-700 hover:file:bg-primary-100"
                      />
                      <p className="text-[11px] text-slate-500 mt-1">
                        {selectedUploadFile
                          ? `Selected: ${selectedUploadFile.name} (${(selectedUploadFile.size / 1024 / 1024).toFixed(2)} MB) — SHA-256 deduplicated into PRATHAM_DATA_ROOT`
                          : `Max configured upload size: ${maxUploadSizeMB} MB · Auto cover thumbnail & PDF full-text search`}
                      </p>
                    </div>
                  ) : (
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                      <div className="md:col-span-2">
                        <label className="block text-xs font-semibold text-slate-700 mb-1">Resource URL</label>
                        <input
                          type="text"
                          disabled={!isEditMode}
                          value={formFileUrl}
                          onChange={(e) => setFormFileUrl(e.target.value)}
                          className="input text-xs font-mono"
                          placeholder="e.g. https://cdn.example.com/physics_ch3_handout.pdf"
                        />
                      </div>
                      <div>
                        <label className="block text-xs font-semibold text-slate-700 mb-1">Estimated Size (KB)</label>
                        <input
                          type="number"
                          disabled={!isEditMode}
                          value={formFileSizeKB}
                          onChange={(e) => setFormFileSizeKB(Number(e.target.value))}
                          className="input text-xs font-mono"
                          min={10}
                          max={102400}
                        />
                      </div>
                    </div>
                  )}
                </div>

                {/* Rule 011 Multi-Standard / Cross-Batch Mapping */}
                {standards.length > 0 && (
                  <div className="p-3 rounded-xl bg-indigo-50/40 border border-indigo-200/60 space-y-2">
                    <span className="block text-[11px] font-bold text-indigo-900">
                      Also Map to Additional Standards (Rule 011 Zero-Duplicate Sharing)
                    </span>
                    <div className="flex flex-wrap gap-2">
                      {standards
                        .filter((s: Standard) => s.id !== formStandardId)
                        .map((s: Standard) => {
                          const checked = formExtraScopes.some((sc) => sc.standard_id === s.id)
                          return (
                            <label
                              key={s.id}
                              className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-[11px] font-semibold border cursor-pointer ${
                                checked ? 'bg-indigo-600 text-white border-indigo-600' : 'bg-white text-slate-700 border-slate-200'
                              }`}
                            >
                              <input
                                type="checkbox"
                                className="hidden"
                                disabled={!isEditMode}
                                checked={checked}
                                onChange={() => toggleExtraScopeStandard(s.id)}
                              />
                              <span>{s.name}</span>
                            </label>
                          )
                        })}
                    </div>
                  </div>
                )}

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Description & Key Topics Covered</label>
                  <textarea
                    disabled={!isEditMode}
                    value={formDescription}
                    onChange={(e) => setFormDescription(e.target.value)}
                    className="input text-xs h-24"
                    placeholder="Enter summary, topics covered, target exam relevance, and homework problem set references..."
                  />
                </div>
              </div>
            </div>

            <div className="flex items-center justify-end gap-3 pt-4 border-t border-slate-200">
              <button
                type="button"
                onClick={() => navigate('/courses/repository')}
                className="px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-100 rounded-xl"
              >
                Cancel
              </button>
              {isEditMode ? (
                <button
                  type="submit"
                  disabled={saveMutation.isPending}
                  className="btn-primary flex items-center gap-2 px-5 py-2.5 text-xs font-bold rounded-xl shadow-xs"
                >
                  <CheckCircle2 className="w-4 h-4" />
                  <span>{saveMutation.isPending ? 'Publishing Content...' : 'Publish Study Material'}</span>
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() => toast.error('Locked in View Mode: Enable Edit Mode to submit.')}
                  className="inline-flex items-center gap-2 px-5 py-2.5 text-xs font-bold bg-slate-100 text-slate-400 border border-slate-200 rounded-xl cursor-not-allowed"
                >
                  <Lock className="w-4 h-4 text-slate-400" />
                  <span>Publish Material (Locked)</span>
                </button>
              )}
            </div>
          </form>
        </div>
      )}

      {/* ─── TAB 4: CHAPTER NOTES & HANDOUTS ─────────────────────────────────── */}
      {activeTab === 'notes' && (
        <div className="space-y-4 animate-fade-in">
          <div className="bg-white p-4 rounded-xl border border-slate-200/80 shadow-2xs flex items-center justify-between">
            <div>
              <h3 className="text-sm font-bold text-slate-800">Chapter Handouts & Theoretical Reference Guides</h3>
              <p className="text-xs text-slate-500 mt-0.5">
                Filtered library of {notesMaterials.length} theory booklets and revision guides
              </p>
            </div>
            <button
              type="button"
              onClick={() => handleTabChange('upload', '/courses/upload')}
              className="btn-primary text-xs py-1.5 px-3 rounded-lg flex items-center gap-1.5"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>Upload Notes</span>
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {notesMaterials.length === 0 ? (
              <div className="col-span-full bg-white p-10 rounded-xl border border-slate-200 text-center text-slate-400">
                No chapter notes currently found in the library.
              </div>
            ) : (
              notesMaterials.map((item) => (
                <div key={item.id} className="bg-white p-4 rounded-2xl border border-slate-200/90 shadow-2xs space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-indigo-50 text-indigo-700">
                      {item.standard_name}
                    </span>
                    <span className="text-[10px] font-mono text-slate-400">{formatBytes(item.file_size_bytes)}</span>
                  </div>
                  <div>
                    <h4 className="text-xs font-bold text-slate-900 line-clamp-1">{item.title}</h4>
                    <p className="text-[11px] font-semibold text-primary-600 mt-0.5">{item.subject_name}</p>
                    {item.description && (
                      <p className="text-[11px] text-slate-500 mt-1 line-clamp-2">{item.description}</p>
                    )}
                  </div>
                  <div className="flex items-center justify-between pt-2 border-t border-slate-100 text-[11px]">
                    <span className="text-slate-400">{new Date(item.created_at).toLocaleDateString()}</span>
                    <div className="flex items-center gap-1.5">
                      <button
                        type="button"
                        onClick={() => setPreviewMaterial(item)}
                        className="p-1 rounded text-primary-600 hover:bg-primary-50"
                        title="Preview"
                      >
                        <Eye className="w-3.5 h-3.5" />
                      </button>
                      <a
                        href={item.file_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="p-1 rounded text-slate-600 hover:bg-slate-100"
                        title="Download / Open"
                      >
                        <Download className="w-3.5 h-3.5" />
                      </a>
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* ─── TAB 5: QUESTION BANKS & DPPS ────────────────────────────────────── */}
      {activeTab === 'question-banks' && (
        <div className="space-y-4 animate-fade-in">
          <div className="bg-white p-4 rounded-xl border border-slate-200/80 shadow-2xs flex items-center justify-between">
            <div>
              <h3 className="text-sm font-bold text-slate-800">Daily Practice Problems (DPP) & Question Banks</h3>
              <p className="text-xs text-slate-500 mt-0.5">
                Targeted problem sheets, previous year solutions, and mock test papers
              </p>
            </div>
            <button
              type="button"
              onClick={() => handleTabChange('upload', '/courses/upload')}
              className="btn-primary text-xs py-1.5 px-3 rounded-lg flex items-center gap-1.5"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>Upload Question Bank</span>
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {questionBankMaterials.length === 0 ? (
              <div className="col-span-full bg-white p-10 rounded-xl border border-slate-200 text-center text-slate-400">
                No question banks or DPP sheets currently registered.
              </div>
            ) : (
              questionBankMaterials.map((item) => (
                <div key={item.id} className="bg-white p-4 rounded-2xl border border-slate-200/90 shadow-2xs space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-50 text-amber-700">
                      {item.file_type}
                    </span>
                    <span className="text-[10px] font-mono text-slate-400">{formatBytes(item.file_size_bytes)}</span>
                  </div>
                  <div>
                    <h4 className="text-xs font-bold text-slate-900 line-clamp-1">{item.title}</h4>
                    <p className="text-[11px] font-semibold text-primary-600 mt-0.5">
                      {item.standard_name} • {item.subject_name}
                    </p>
                    {item.description && (
                      <p className="text-[11px] text-slate-500 mt-1 line-clamp-2">{item.description}</p>
                    )}
                  </div>
                  <div className="flex items-center justify-between pt-2 border-t border-slate-100 text-[11px]">
                    <span className="text-slate-400">Target: JEE / NEET / Boards</span>
                    <div className="flex items-center gap-1.5">
                      <button
                        type="button"
                        onClick={() => setPreviewMaterial(item)}
                        className="p-1 rounded text-primary-600 hover:bg-primary-50"
                        title="Preview"
                      >
                        <Eye className="w-3.5 h-3.5" />
                      </button>
                      <a
                        href={item.file_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="p-1 rounded text-slate-600 hover:bg-slate-100"
                        title="Download / Open"
                      >
                        <Download className="w-3.5 h-3.5" />
                      </a>
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* ─── TAB 6: VIDEO LECTURES & DIGITAL STREAM ──────────────────────────── */}
      {activeTab === 'video-lectures' && (
        <div className="space-y-4 animate-fade-in">
          <div className="bg-white p-4 rounded-xl border border-slate-200/80 shadow-2xs flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="text-sm font-bold text-slate-800">Recorded Video Lectures & Stream References</h3>
              <p className="text-xs text-slate-500 mt-0.5">
                Classroom recordings from EduBoard, animated visual demonstrations, and video solutions
              </p>
            </div>
            <div className="flex items-center gap-2">
              <Link
                to="/eduboard"
                className="btn-primary text-xs py-1.5 px-3 rounded-lg flex items-center gap-1.5"
              >
                <Video className="w-3.5 h-3.5" />
                <span>Launch EduBoard Recorder</span>
              </Link>
              <button
                type="button"
                onClick={() => handleTabChange('upload', '/courses/upload')}
                className="btn-secondary text-xs py-1.5 px-3 rounded-lg flex items-center gap-1.5"
              >
                <UploadCloud className="w-3.5 h-3.5" />
                <span>Register External Video</span>
              </button>
            </div>
          </div>

          {videoLectureMaterials.length === 0 ? (
            <div className="bg-white p-12 rounded-2xl border border-dashed border-slate-300 text-center space-y-3">
              <Video className="w-12 h-12 text-slate-300 mx-auto" />
              <h4 className="text-sm font-bold text-slate-800">No Recorded Video Lectures Yet</h4>
              <p className="text-xs text-slate-500 max-w-md mx-auto">
                Record live classroom lectures in PrathamOne EduBoard with AI acoustic auto-tuning (AGC + Noise Cut),
                or register video recordings directly into the repository.
              </p>
              <div className="flex items-center justify-center gap-2 pt-2">
                <Link
                  to="/eduboard"
                  className="btn-primary text-xs py-2 px-4 rounded-lg inline-flex items-center gap-1.5"
                >
                  <Video className="w-4 h-4" />
                  <span>Launch EduBoard to Record</span>
                </Link>
                <button
                  type="button"
                  onClick={() => handleTabChange('upload', '/courses/upload')}
                  className="btn-secondary text-xs py-2 px-3 rounded-lg inline-flex items-center gap-1.5"
                >
                  <UploadCloud className="w-4 h-4" />
                  <span>Upload Existing Video</span>
                </button>
              </div>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {videoLectureMaterials.map((vid) => (
                <div key={vid.id} className="bg-white rounded-2xl border border-slate-200 overflow-hidden shadow-2xs hover:shadow-md transition-shadow">
                  <div
                    onClick={() => setActiveVideoPlayer(vid)}
                    className="h-36 bg-slate-900 relative flex items-center justify-center text-white cursor-pointer group"
                  >
                    <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-black/20 to-transparent pointer-events-none" />
                    <PlayCircle className="w-14 h-14 text-white/80 group-hover:text-white group-hover:scale-110 transition-transform z-10" />
                    <span className="absolute top-2 left-2 px-2 py-0.5 rounded-full bg-rose-600/90 text-white text-[10px] font-bold uppercase tracking-wider z-10">
                      {vid.file_type}
                    </span>
                    <span className="absolute bottom-2 right-2 px-2 py-0.5 rounded bg-black/80 text-[10px] font-mono font-bold text-slate-200 z-10">
                      {formatBytes(vid.file_size_bytes)}
                    </span>
                  </div>
                  <div className="p-4 space-y-2">
                    <div className="flex items-center justify-between text-[10px]">
                      <span className="font-semibold text-primary-600">{vid.subject_name || 'Subject'}</span>
                      <span className="text-slate-400">{vid.standard_name || 'All Standards'}</span>
                    </div>
                    <h4 className="text-xs font-bold text-slate-900 line-clamp-1" title={vid.title}>
                      {vid.title}
                    </h4>
                    {vid.description && (
                      <p className="text-[11px] text-slate-500 line-clamp-2">{vid.description}</p>
                    )}
                    <div className="pt-2 border-t border-slate-100 flex items-center justify-between">
                      <span className="text-[10px] text-slate-400 font-medium">
                        {vid.created_at ? new Date(vid.created_at).toLocaleDateString() : 'Lecture Capture'}
                      </span>
                      <div className="flex items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => setActiveVideoPlayer(vid)}
                          className="text-xs font-bold text-primary-600 hover:text-primary-700 flex items-center gap-1 px-2.5 py-1 rounded-md bg-primary-50 hover:bg-primary-100"
                        >
                          <PlayCircle className="w-3.5 h-3.5" />
                          <span>Watch</span>
                        </button>
                        <a
                          href={vid.file_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          download
                          className="p-1 rounded text-slate-500 hover:text-slate-700 hover:bg-slate-100"
                          title="Download Video File"
                        >
                          <Download className="w-3.5 h-3.5" />
                        </a>
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* ─── TAB 7: CURATED PLAYLISTS & SYLLABUS PACKS ────────────────────────── */}
      {activeTab === 'syllabi' && (
        <div className="space-y-5 animate-fade-in">
          <div className="bg-white p-4 rounded-xl border border-slate-200/80 shadow-2xs flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="text-sm font-bold text-slate-800">Curated Chapter Playlists & PYQ Bundles</h3>
              <p className="text-xs text-slate-500 mt-0.5">
                Database-persisted sequences grouping eBooks, videos, notes, and practice tests per batch
              </p>
            </div>
            <LockedButton
              isEditMode={isEditMode}
              onClick={() => setShowCollectionModal(true)}
              icon={Plus}
              className="btn-primary text-xs py-1.5 px-3 rounded-xl inline-flex items-center gap-1.5 font-bold"
            >
              <span>Create Playlist / Pack</span>
            </LockedButton>
          </div>

          {(collectionsData?.collections?.length || 0) > 0 && (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {collectionsData?.collections.map((col) => (
                <div key={col.id} className="bg-white p-4 rounded-2xl border border-indigo-200/70 shadow-2xs space-y-3 flex flex-col justify-between">
                  <div>
                    <div className="flex items-center justify-between text-[10px]">
                      <span className="px-2 py-0.5 rounded bg-indigo-50 text-indigo-700 font-bold uppercase">
                        {col.collection_type}
                      </span>
                      <span className="font-mono text-slate-500">{col.item_count} item(s)</span>
                    </div>
                    <h4 className="text-sm font-black text-slate-900 mt-2">{col.title}</h4>
                    {col.description && <p className="text-xs text-slate-500 mt-1">{col.description}</p>}
                  </div>
                  <div className="space-y-1.5 pt-2 border-t border-slate-100">
                    {col.items.map((ci) => (
                      <div key={ci.id} className="flex items-center justify-between gap-2 text-xs bg-slate-50 px-2.5 py-1.5 rounded-lg">
                        <span className="truncate font-medium text-slate-700">
                          {ci.sequence_order}. {ci.title}
                        </span>
                        <div className="flex items-center gap-1.5 flex-shrink-0">
                          <span className="text-[10px] font-mono uppercase text-slate-400">{ci.resource_kind}</span>
                          {isEditMode && (
                            <button
                              type="button"
                              onClick={async () => {
                                await libraryApi.removeCollectionItem(col.id, ci.material_id)
                                queryClient.invalidateQueries({ queryKey: ['library', 'collections'] })
                                toast.success('Removed from playlist')
                              }}
                              className="text-slate-400 hover:text-rose-600"
                              title="Remove from playlist"
                            >
                              <X className="w-3 h-3" />
                            </button>
                          )}
                        </div>
                      </div>
                    ))}
                    {isEditMode && (materialsData?.items?.length || 0) > 0 && (
                      <select
                        defaultValue=""
                        onChange={async (e) => {
                          const matId = Number(e.target.value)
                          if (!matId) return
                          await libraryApi.addCollectionItem(col.id, {
                            material_id: matId,
                            sequence_order: col.items.length + 1,
                          })
                          e.target.value = ''
                          queryClient.invalidateQueries({ queryKey: ['library', 'collections'] })
                          toast.success('Added resource to playlist')
                        }}
                        className="w-full mt-1 px-2 py-1 rounded-lg border border-dashed border-indigo-300 bg-indigo-50/40 text-[11px] font-semibold text-indigo-700"
                      >
                        <option value="">+ Add resource to playlist...</option>
                        {materialsData?.items
                          .filter((m) => !col.items.some((ci) => ci.material_id === m.id))
                          .map((m) => (
                            <option key={m.id} value={m.id}>
                              {m.title} ({m.resource_kind || m.file_type})
                            </option>
                          ))}
                      </select>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* Category Filter for Coaching Syllabus Tracks */}
          <div className="bg-white p-4 rounded-xl border border-slate-200/80 shadow-2xs flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="text-sm font-bold text-slate-800">Institute Academic Curriculum Streams</h3>
              <p className="text-xs text-slate-500 mt-0.5">
                Structured 1-year and 2-year competitive and board examination tracks
              </p>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-xs font-semibold text-slate-500">Category:</span>
              <select
                value={selectedProgramCat}
                onChange={(e) => setSelectedProgramCat(e.target.value)}
                className="px-3 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-xs font-medium text-slate-700 outline-hidden focus:ring-2 focus:ring-primary-500"
              >
                <option value="all">All Categories</option>
                <option value="School Board">School Board Tracks</option>
                <option value="Competitive Exam">Competitive Entrance (JEE / NEET)</option>
                <option value="Foundation">Olympiad & Foundation</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {filteredPrograms.map((prog) => (
              <div
                key={prog.id}
                className="bg-white p-5 rounded-2xl border border-slate-200/80 shadow-2xs flex flex-col justify-between hover:shadow-xs transition"
              >
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <span
                      className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                        prog.category === 'Competitive Exam'
                          ? 'bg-rose-50 text-rose-700 border border-rose-200'
                          : prog.category === 'Foundation'
                          ? 'bg-purple-50 text-purple-700 border border-purple-200'
                          : 'bg-blue-50 text-blue-700 border border-blue-200'
                      }`}
                    >
                      {prog.category}
                    </span>
                    <span className="text-xs font-bold text-slate-500">{prog.duration}</span>
                  </div>

                  <div>
                    <h3 className="text-sm font-black text-slate-900 tracking-tight">{prog.name}</h3>
                    <p className="text-xs font-medium text-slate-500 mt-1">{prog.target}</p>
                  </div>

                  <div className="pt-2 border-t border-slate-100 space-y-1.5">
                    <span className="text-[11px] font-semibold text-slate-400 block uppercase tracking-wider">
                      Subjects Covered
                    </span>
                    <div className="flex flex-wrap gap-1.5">
                      {prog.subjects.map((sub, i) => (
                        <span key={i} className="px-2 py-0.5 bg-slate-50 text-slate-700 text-xs rounded-md font-medium">
                          {sub}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>

                <div className="pt-4 mt-4 border-t border-slate-100 flex items-center justify-between text-xs">
                  <span className="text-slate-500 font-medium">{prog.standardsCovered}</span>
                  <button
                    type="button"
                    onClick={() => handleTabChange('repository', '/courses/repository')}
                    className="font-bold text-primary-600 hover:text-primary-700 flex items-center gap-1"
                  >
                    <span>View Notes</span>
                    <ChevronRight className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ─── TAB 8: STORAGE POLICIES & QUOTAS ────────────────────────────────── */}
      {activeTab === 'settings' && (
        <div className="card p-6 bg-white border border-slate-200 rounded-2xl shadow-xs max-w-3xl mx-auto space-y-6 animate-fade-in">
          <div>
            <h3 className="text-sm font-bold text-slate-800 border-b border-slate-200 pb-2 mb-4">
              Digital Content & Storage Policies
            </h3>
            <div className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Maximum Single File Upload Size (MB)
                </label>
                <input
                  type="number"
                  disabled={!isEditMode}
                  value={maxUploadSizeMB}
                  onChange={(e) => setMaxUploadSizeMB(Number(e.target.value))}
                  className="input text-xs w-48 font-mono"
                  min={5}
                  max={250}
                />
                <p className="text-[11px] text-slate-500 mt-1">Recommended limit for PDF and media uploads: 50 MB</p>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Cloud Storage Provider</label>
                <select
                  disabled={!isEditMode}
                  value={storageProvider}
                  onChange={(e) => setStorageProvider(e.target.value)}
                  className="input text-xs w-64"
                >
                  <option value="gcs">Google Cloud Storage (GCS)</option>
                  <option value="s3">Amazon S3 / MinIO</option>
                  <option value="local">Local Institute Server Storage</option>
                </select>
              </div>

              <div className="pt-2 border-t border-slate-100 space-y-3">
                <label className="flex items-center gap-2.5 cursor-pointer">
                  <input
                    type="checkbox"
                    disabled={!isEditMode}
                    checked={enableWatermarking}
                    onChange={(e) => setEnableWatermarking(e.target.checked)}
                    className="checkbox"
                  />
                  <div>
                    <p className="text-xs font-bold text-slate-800">Dynamic Student Watermarking</p>
                    <p className="text-[11px] text-slate-500">
                      Stamp student enrollment number and phone number onto downloaded PDFs to prevent unauthorized piracy.
                    </p>
                  </div>
                </label>

                <label className="flex items-center gap-2.5 cursor-pointer">
                  <input
                    type="checkbox"
                    disabled={!isEditMode}
                    checked={allowOfflineDownload}
                    onChange={(e) => setAllowOfflineDownload(e.target.checked)}
                    className="checkbox"
                  />
                  <div>
                    <p className="text-xs font-bold text-slate-800">Allow Offline Document Downloads (IndexedDB Study Packs)</p>
                    <p className="text-[11px] text-slate-500">
                      Enable enrolled students to save PDFs/notes into scoped offline packs (automatically purged on logout).
                    </p>
                  </div>
                </label>

                <label className="flex items-center gap-2.5 cursor-pointer">
                  <input
                    type="checkbox"
                    disabled={!isEditMode}
                    checked={enableAnnotations}
                    onChange={(e) => setEnableAnnotations(e.target.checked)}
                    className="checkbox"
                  />
                  <div>
                    <p className="text-xs font-bold text-slate-800">Enable Student Notes & Bookmarks in Reader</p>
                    <p className="text-[11px] text-slate-500">
                      Allow students to attach personal revision notes and page bookmarks inside Digital Library Reader.
                    </p>
                  </div>
                </label>
              </div>
            </div>
          </div>

          <div className="flex items-center justify-end pt-4 border-t border-slate-200">
            {isEditMode ? (
              <button
                type="button"
                disabled={savePoliciesMutation.isPending}
                onClick={() => savePoliciesMutation.mutate()}
                className="btn-primary flex items-center gap-2 px-5 py-2.5 text-xs font-bold rounded-xl shadow-xs"
              >
                <Save className="w-4 h-4" />
                <span>{savePoliciesMutation.isPending ? 'Saving...' : 'Save Storage Policies'}</span>
              </button>
            ) : (
              <button
                type="button"
                onClick={() => toast.error('Locked in View Mode: Enable Edit Mode to save settings.')}
                className="inline-flex items-center gap-2 px-5 py-2.5 text-xs font-bold bg-slate-100 text-slate-400 border border-slate-200 rounded-xl cursor-not-allowed"
              >
                <Lock className="w-4 h-4 text-slate-400" />
                <span>Save Storage Policies (Locked)</span>
              </button>
            )}
          </div>
        </div>
      )}

      {/* ─── SHARED MODALS ───────────────────────────────────────────────────── */}

      {/* Add / Edit Material Modal */}
      {isModalOpen && (
        <Modal
          isOpen={isModalOpen}
          onClose={handleCloseModal}
          title={editingMaterial ? 'Edit Study Material' : 'Upload Study Material'}
        >
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Standard / Class *</label>
                <select
                  value={formStandardId}
                  onChange={(e) => {
                    const val = e.target.value ? Number(e.target.value) : ''
                    setFormStandardId(val)
                    setFormSubjectId('')
                    setFormDivisionId('')
                  }}
                  className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs font-medium text-slate-800 outline-hidden focus:ring-2 focus:ring-primary-500"
                >
                  <option value="">Select Standard</option>
                  {standards.map((s: Standard) => (
                    <option key={s.id} value={s.id}>
                      {s.name}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Subject *</label>
                <select
                  value={formSubjectId}
                  onChange={(e) => setFormSubjectId(e.target.value ? Number(e.target.value) : '')}
                  disabled={!formStandardId}
                  className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs font-medium text-slate-800 outline-hidden focus:ring-2 focus:ring-primary-500 disabled:opacity-50"
                >
                  <option value="">Select Subject</option>
                  {filteredFormSubjects.map((s: Subject) => (
                    <option key={s.id} value={s.id}>
                      {s.name}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Division (Optional)</label>
              <select
                value={formDivisionId}
                onChange={(e) => setFormDivisionId(e.target.value ? Number(e.target.value) : '')}
                disabled={!formStandardId}
                className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs font-medium text-slate-800 outline-hidden focus:ring-2 focus:ring-primary-500 disabled:opacity-50"
              >
                <option value="">All Divisions</option>
                {filteredFormDivisions.map((d: Division) => (
                  <option key={d.id} value={d.id}>
                    Division {d.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Title *</label>
              <input
                type="text"
                placeholder="e.g. Chapter 4 - Chemical Kinetics Handout"
                value={formTitle}
                onChange={(e) => setFormTitle(e.target.value)}
                className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs font-medium text-slate-800 outline-hidden focus:ring-2 focus:ring-primary-500"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Resource Kind</label>
                <select
                  value={formResourceKind}
                  onChange={(e) => setFormResourceKind(e.target.value)}
                  className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs font-medium text-slate-800 outline-hidden focus:ring-2 focus:ring-primary-500"
                >
                  <option value="notes">Chapter Notes</option>
                  <option value="ebook">Textbook / eBook</option>
                  <option value="pyq">PYQ / Question Bank</option>
                  <option value="slides">Slides / PPT</option>
                  <option value="video">Video Lecture</option>
                  <option value="audio">Audio Revision</option>
                  <option value="syllabus">Curriculum Syllabus</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Exam Track (Optional)</label>
                <input
                  type="text"
                  placeholder="e.g. JEE Main / NEET / HSC"
                  value={formExamTrack}
                  onChange={(e) => setFormExamTrack(e.target.value)}
                  className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs font-medium text-slate-800 outline-hidden focus:ring-2 focus:ring-primary-500"
                />
              </div>
            </div>

            {!editingMaterial && (
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Select File (PDF / Media) or Enter URL Below</label>
                <input
                  type="file"
                  accept=".pdf,.mp4,.webm,.mp3,.m4a,.wav,.png,.jpg,.jpeg,.ppt,.pptx,.doc,.docx"
                  onChange={(e) => {
                    const f = e.target.files?.[0] || null
                    setSelectedUploadFile(f)
                    if (f) {
                      setUploadMode('file')
                      if (!formTitle.trim()) setFormTitle(f.name.replace(/\.[^.]+$/, ''))
                    }
                  }}
                  className="block w-full text-xs text-slate-600 file:mr-2 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-bold file:bg-primary-50 file:text-primary-700"
                />
              </div>
            )}

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">External Link / Stream URL (Optional if File Uploaded)</label>
              <input
                type="text"
                placeholder="e.g. https://cdn.example.com/chem_ch4.pdf"
                value={formFileUrl}
                onChange={(e) => {
                  setFormFileUrl(e.target.value)
                  if (!selectedUploadFile) setUploadMode('link')
                }}
                disabled={Boolean(editingMaterial?.has_binary)}
                className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs font-medium text-slate-800 outline-hidden focus:ring-2 focus:ring-primary-500 font-mono disabled:opacity-60"
              />
            </div>

            {standards.length > 0 && (
              <div>
                <span className="block text-[11px] font-semibold text-slate-600 mb-1">
                  Share to Additional Standards (Rule 011 Zero-Duplicate Sharing)
                </span>
                <div className="flex flex-wrap gap-1.5">
                  {standards
                    .filter((s: Standard) => s.id !== formStandardId)
                    .map((s: Standard) => {
                      const active = formExtraScopes.some((sc) => sc.standard_id === s.id)
                      return (
                        <button
                          key={s.id}
                          type="button"
                          onClick={() => toggleExtraScopeStandard(s.id)}
                          className={`px-2 py-1 rounded text-[11px] font-semibold border ${
                            active ? 'bg-indigo-600 text-white border-indigo-600' : 'bg-slate-50 text-slate-600 border-slate-200'
                          }`}
                        >
                          {s.name}
                        </button>
                      )
                    })}
                </div>
              </div>
            )}

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Description (Optional)</label>
              <textarea
                placeholder="Brief summary of topics covered in this material..."
                value={formDescription}
                onChange={(e) => setFormDescription(e.target.value)}
                className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs font-medium text-slate-800 outline-hidden focus:ring-2 focus:ring-primary-500 h-20"
              />
            </div>

            <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
              <button
                type="button"
                onClick={handleCloseModal}
                className="px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-100 rounded-xl"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={() => saveMutation.mutate()}
                disabled={saveMutation.isPending}
                className="px-4 py-2 text-xs font-bold bg-primary-600 hover:bg-primary-700 text-white rounded-xl shadow-xs transition"
              >
                {saveMutation.isPending ? 'Saving...' : editingMaterial ? 'Save Changes' : 'Upload Material'}
              </button>
            </div>
          </div>
        </Modal>
      )}

      {/* Delete Confirmation Modal */}
      {materialToDelete && (
        <DeleteConfirmationModal
          isOpen={!!materialToDelete}
          onClose={() => setMaterialToDelete(null)}
          onConfirm={() => deleteMutation.mutate(materialToDelete.id)}
          scope={editScope}
          entityType="Study Material"
          entityName={materialToDelete.title}
          entityId={materialToDelete.id}
          isLoading={deleteMutation.isPending}
        />
      )}

      {/* Unified In-App CSP-Safe Reader (PDF + Audio/Video + Notes + Bookmarks) */}
      <LibraryReaderModal
        item={previewMaterial}
        policies={policiesData}
        onClose={() => setPreviewMaterial(null)}
        onProgressUpdated={() => void queryClient.invalidateQueries({ queryKey: ['library'] })}
      />

      {/* Cohort Engagement Radar Modal */}
      {engagementItemId !== null && (
        <Modal
          isOpen={engagementItemId !== null}
          onClose={() => setEngagementItemId(null)}
          title="Cohort Reading & Completion Analytics"
        >
          {loadingEngagement || !engagementDetail ? (
            <p className="text-xs text-slate-500 py-8 text-center">Loading batch engagement telemetry…</p>
          ) : (
            <div className="space-y-4">
              <div className="grid grid-cols-3 gap-2 text-center">
                <div className="p-2.5 rounded-xl bg-slate-50 border border-slate-200">
                  <span className="text-[10px] text-slate-500 block">Target Students</span>
                  <span className="text-base font-black text-slate-900 font-mono">{engagementDetail.total_target_students}</span>
                </div>
                <div className="p-2.5 rounded-xl bg-emerald-50 border border-emerald-200">
                  <span className="text-[10px] text-emerald-700 block">Opened / Read</span>
                  <span className="text-base font-black text-emerald-800 font-mono">{engagementDetail.opened_count} ({engagementDetail.read_rate_pct}%)</span>
                </div>
                <div className="p-2.5 rounded-xl bg-rose-50 border border-rose-200">
                  <span className="text-[10px] text-rose-700 block">Unread</span>
                  <span className="text-base font-black text-rose-800 font-mono">{engagementDetail.unread_count}</span>
                </div>
              </div>

              {engagementDetail.unread.length > 0 && (
                <div>
                  <h4 className="text-xs font-bold text-slate-800 mb-1.5">Unread Students ({engagementDetail.unread.length})</h4>
                  <div className="max-h-36 overflow-y-auto space-y-1">
                    {engagementDetail.unread.map((u) => (
                      <div key={u.student_id} className="text-xs px-2.5 py-1 rounded bg-slate-50 flex justify-between">
                        <span className="font-medium text-slate-700">{u.name}</span>
                        <span className="font-mono text-[11px] text-slate-400">{u.admission_number}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </Modal>
      )}

      {/* 1-Click Assign Reading Homework Modal */}
      {homeworkAssignItem && (
        <Modal
          isOpen={!!homeworkAssignItem}
          onClose={() => setHomeworkAssignItem(null)}
          title={`Assign Reading Homework: ${homeworkAssignItem.title}`}
        >
          <div className="space-y-4">
            <p className="text-xs text-slate-600">
              Creates a published <strong>reading_assignment</strong> in Homework linked directly to this Library resource.
            </p>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Due Date</label>
              <input
                type="date"
                value={hwDueDate}
                onChange={(e) => setHwDueDate(e.target.value)}
                className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Reading Instructions</label>
              <textarea
                value={hwInstructions}
                onChange={(e) => setHwInstructions(e.target.value)}
                placeholder="e.g. Read pages 12–28 carefully and note key formulas before Thursday's quiz."
                className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs h-20"
              />
            </div>
            <div className="flex justify-end gap-2 pt-2 border-t border-slate-100">
              <button
                type="button"
                onClick={() => setHomeworkAssignItem(null)}
                className="px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-100 rounded-xl"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={assignHomeworkMutation.isPending}
                onClick={() => assignHomeworkMutation.mutate()}
                className="btn-primary text-xs px-4 py-2 rounded-xl font-bold"
              >
                {assignHomeworkMutation.isPending ? 'Assigning...' : 'Assign Reading Homework'}
              </button>
            </div>
          </div>
        </Modal>
      )}

      {/* Create Playlist / Collection Modal */}
      {showCollectionModal && (
        <Modal
          isOpen={showCollectionModal}
          onClose={() => setShowCollectionModal(false)}
          title="Create Curated Playlist / Chapter Pack"
        >
          <div className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Playlist / Pack Title *</label>
              <input
                type="text"
                value={colTitle}
                onChange={(e) => setColTitle(e.target.value)}
                placeholder="e.g. Rotational Mechanics Master Pack"
                className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs"
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Collection Type</label>
                <select
                  value={colType}
                  onChange={(e) => setColType(e.target.value)}
                  className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs"
                >
                  <option value="playlist">Lecture & Study Playlist</option>
                  <option value="chapter_pack">Chapter Pack</option>
                  <option value="pyq_bundle">PYQ Test Bundle</option>
                  <option value="syllabus_unit">Syllabus Unit</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Exam Track (Optional)</label>
                <input
                  type="text"
                  value={colExamTrack}
                  onChange={(e) => setColExamTrack(e.target.value)}
                  placeholder="e.g. JEE Advanced / NEET"
                  className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs"
                />
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-2 border-t border-slate-100">
              <button
                type="button"
                onClick={() => setShowCollectionModal(false)}
                className="px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-100 rounded-xl"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={!colTitle.trim() || createCollectionMutation.isPending}
                onClick={() => createCollectionMutation.mutate()}
                className="btn-primary text-xs px-4 py-2 rounded-xl font-bold"
              >
                {createCollectionMutation.isPending ? 'Creating...' : 'Create Pack'}
              </button>
            </div>
          </div>
        </Modal>
      )}

      {/* ─── Video Lecture In-App Stream Player Modal ─── */}
      <Modal
        isOpen={!!activeVideoPlayer}
        onClose={() => setActiveVideoPlayer(null)}
        title={activeVideoPlayer?.title || 'Lecture Video Player'}
      >
        <div className="space-y-3">
          {activeVideoPlayer && (
            <>
              <div className="rounded-xl overflow-hidden bg-black shadow-inner">
                <video
                  src={activeVideoPlayer.file_url}
                  controls
                  autoPlay
                  className="w-full max-h-[65vh] object-contain mx-auto"
                />
              </div>
              <div className="flex items-center justify-between text-xs text-slate-600 pt-1">
                <div>
                  <span className="font-semibold text-slate-900">{activeVideoPlayer.standard_name}</span>
                  {activeVideoPlayer.subject_name && ` • ${activeVideoPlayer.subject_name}`}
                  <span className="ml-2 px-2 py-0.5 rounded-full text-[10px] font-bold bg-rose-100 text-rose-800">
                    {activeVideoPlayer.file_type}
                  </span>
                </div>
                <div className="font-mono text-[11px] text-slate-500">
                  {formatBytes(activeVideoPlayer.file_size_bytes)}
                </div>
              </div>
              {activeVideoPlayer.description && (
                <p className="text-xs text-slate-500 bg-slate-50 p-2.5 rounded-lg border border-slate-200">
                  {activeVideoPlayer.description}
                </p>
              )}
              <div className="flex justify-end gap-2 pt-2 border-t border-slate-100">
                <a
                  href={activeVideoPlayer.file_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  download
                  className="btn-secondary text-xs py-1.5 px-3 rounded-lg inline-flex items-center gap-1.5"
                >
                  <Download className="w-3.5 h-3.5" /> Download File
                </a>
                <button
                  type="button"
                  onClick={() => setActiveVideoPlayer(null)}
                  className="btn-primary text-xs py-1.5 px-3 rounded-lg"
                >
                  Close
                </button>
              </div>
            </>
          )}
        </div>
      </Modal>
    </div>
  )
}

export default function CoursesPage() {
  const inRouter = useInRouterContext()
  if (!inRouter) {
    return (
      <MemoryRouter initialEntries={['/courses']}>
        <CoursesContent />
      </MemoryRouter>
    )
  }
  return <CoursesContent />
}

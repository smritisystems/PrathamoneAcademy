/**
 * @file        LibraryReaderModal.tsx
 * @project     PrathamOne Academy Coaching Institute Management System
 * @module      frontend.components.library
 *
 * @author      Jawahar R. Mallah
 * @organization Smritisys & AITDL Networks
 * @client      Prashant Academy Coaching Institute
 * @copyright   Copyright (c) 2026 PrathamOne EduOS
 * @license     Proprietary
 *
 * @version     1.0.0
 * @created     2026-11-29
 * @updated     2026-11-29
 *
 * @description CSP-safe in-app Digital Library Reader (pdfjs-dist canvas renderer, HTML5 video/audio playback, resume sync, bookmarks, personal/class annotations, IndexedDB offline caching, Ask-Doubt citation, and Watermarked PDF download).
 */

import React, { useEffect, useMemo, useRef, useState } from 'react'
import * as pdfjsLib from 'pdfjs-dist'
import {
  Bookmark,
  BookOpen,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Download,
  ExternalLink,
  HardDrive,
  MessageSquarePlus,
  Moon,
  Plus,
  Send,
  Sparkles,
  StickyNote,
  Sun,
  Trash2,
  X,
  ZoomIn,
  ZoomOut,
} from 'lucide-react'
import toast from 'react-hot-toast'

import { libraryApi } from '../../api/endpoints'
import type {
  LibraryAnnotation,
  LibraryBookmark,
  LibraryPolicies,
  StudyMaterialItem,
} from '../../types'
import { useAuthStore } from '../../store/authStore'
import { useEnvironmentStore } from '../../store/environmentStore'
import {
  loadLibraryOfflinePack,
  removeLibraryOfflinePack,
  saveLibraryOfflinePack,
} from '../../utils/libraryOfflineCache'

if (typeof window !== 'undefined' && pdfjsLib.GlobalWorkerOptions) {
  pdfjsLib.GlobalWorkerOptions.workerSrc = new URL(
    'pdfjs-dist/build/pdf.worker.min.mjs',
    import.meta.url,
  ).toString()
}

interface LibraryReaderModalProps {
  item: StudyMaterialItem | null
  policies?: LibraryPolicies | null
  onClose: () => void
  onAskDoubt?: (citation: string, item: StudyMaterialItem) => void
  onProgressUpdated?: () => void
}

export default function LibraryReaderModal({
  item,
  policies,
  onClose,
  onAskDoubt,
  onProgressUpdated,
}: LibraryReaderModalProps) {
  const { user } = useAuthStore()
  const { dataEnvironment } = useEnvironmentStore()

  const canvasRef = useRef<HTMLCanvasElement | null>(null)
  const pdfDocRef = useRef<any>(null)
  const openedAtRef = useRef<number>(Date.now())

  const [readerTheme, setReaderTheme] = useState<'day' | 'sepia' | 'night'>('day')
  const [zoom, setZoom] = useState<number>(1.25)
  const [currentPage, setCurrentPage] = useState<number>(1)
  const [totalPages, setTotalPages] = useState<number>(1)
  const [loadingPdf, setLoadingPdf] = useState<boolean>(false)
  const [mediaObjectUrl, setMediaObjectUrl] = useState<string | null>(null)
  const [isCachedOffline, setIsCachedOffline] = useState<boolean>(false)

  const [bookmarks, setBookmarks] = useState<LibraryBookmark[]>([])
  const [annotations, setAnnotations] = useState<LibraryAnnotation[]>([])
  const [sideTab, setSideTab] = useState<'notes' | 'bookmarks'>('notes')
  const [bookmarkLabel, setBookmarkLabel] = useState<string>('')
  const [noteText, setNoteText] = useState<string>('')
  const [shareNoteWithClass, setShareNoteWithClass] = useState<boolean>(false)
  const [downloading, setDownloading] = useState<boolean>(false)

  const isStaff = useMemo(() => {
    const r = (user?.role || '').toLowerCase()
    return ['superadmin', 'super_admin', 'sysadmin', 'admin', 'principal', 'coordinator', 'teacher', 'staff'].includes(r)
  }, [user])

  const offlineScope = useMemo(
    () => ({
      institutionId: user?.institution_id || item?.institution_id || 1,
      dataEnvironment: dataEnvironment || 'PRODUCTION',
      userId: user?.id || 0,
      materialId: item?.id || 0,
    }),
    [user?.institution_id, user?.id, item?.institution_id, item?.id, dataEnvironment],
  )

  const isPdfResource = useMemo(() => {
    if (!item) return false
    const mime = (item.mime_type || '').toLowerCase()
    const url = (item.file_url || '').toLowerCase()
    return Boolean(item.has_binary && (mime.includes('pdf') || (item.original_filename || '').toLowerCase().endsWith('.pdf') || item.page_count)) || url.endsWith('.pdf')
  }, [item])

  const isVideoResource = useMemo(() => {
    if (!item) return false
    const mime = (item.mime_type || '').toLowerCase()
    const kind = (item.resource_kind || '').toLowerCase()
    const url = (item.file_url || '').toLowerCase()
    return kind === 'video' || kind === 'eduboard_recording' || mime.startsWith('video/') || url.endsWith('.mp4') || url.endsWith('.webm')
  }, [item])

  const isAudioResource = useMemo(() => {
    if (!item) return false
    const mime = (item.mime_type || '').toLowerCase()
    const kind = (item.resource_kind || '').toLowerCase()
    const url = (item.file_url || '').toLowerCase()
    return kind === 'audio' || mime.startsWith('audio/') || url.endsWith('.mp3') || url.endsWith('.m4a')
  }, [item])

  // Load detail (bookmarks, annotations, resume progress) and binary stream / offline cache
  useEffect(() => {
    if (!item) return
    let cancelled = false
    let localObjUrl: string | null = null
    openedAtRef.current = Date.now()
    setBookmarks([])
    setAnnotations([])
    setCurrentPage(item.progress?.last_page || 1)
    setTotalPages(item.page_count || 1)

    const loadAll = async () => {
      try {
        const detailRes = await libraryApi.getItemDetail(item.id)
        if (!cancelled && detailRes.data) {
          setBookmarks(detailRes.data.bookmarks || [])
          setAnnotations(detailRes.data.annotations || [])
          if (detailRes.data.item?.progress?.last_page) {
            setCurrentPage(detailRes.data.item.progress.last_page)
          }
        }
      } catch {
        // Offline or external item fallback
      }

      const offlineRec = await loadLibraryOfflinePack(offlineScope)
      if (!cancelled) {
        setIsCachedOffline(Boolean(offlineRec))
      }

      if (isPdfResource) {
        setLoadingPdf(true)
        try {
          let buf: ArrayBuffer
          if (offlineRec) {
            buf = await offlineRec.blob.arrayBuffer()
          } else {
            const res = await libraryApi.fetchStreamBlob(item.id, false)
            buf = await res.data.arrayBuffer()
          }
          const pdf = await pdfjsLib.getDocument({ data: new Uint8Array(buf) }).promise
          if (!cancelled) {
            pdfDocRef.current = pdf
            setTotalPages(pdf.numPages || 1)
            setCurrentPage((prev) => Math.min(Math.max(1, prev), pdf.numPages || 1))
          }
        } catch {
          if (!cancelled) {
            pdfDocRef.current = null
          }
        } finally {
          if (!cancelled) setLoadingPdf(false)
        }
      } else if ((isVideoResource || isAudioResource) && item.has_binary) {
        try {
          if (offlineRec) {
            localObjUrl = URL.createObjectURL(offlineRec.blob)
            if (!cancelled) setMediaObjectUrl(localObjUrl)
          } else {
            setMediaObjectUrl(item.stream_url || item.file_url)
          }
        } catch {
          if (!cancelled) setMediaObjectUrl(item.stream_url || item.file_url)
        }
      } else {
        setMediaObjectUrl(item.file_url)
      }
    }

    void loadAll()
    return () => {
      cancelled = true
      pdfDocRef.current = null
      if (localObjUrl) URL.revokeObjectURL(localObjUrl)
    }
  }, [item, offlineScope, isPdfResource, isVideoResource, isAudioResource])

  // Render active PDF page onto canvas
  useEffect(() => {
    if (!item || !isPdfResource || !pdfDocRef.current || !canvasRef.current) return
    let cancelled = false
    let renderTask: any = null

    const drawPage = async () => {
      try {
        const page = await pdfDocRef.current.getPage(currentPage)
        if (cancelled || !canvasRef.current) return
        const viewport = page.getViewport({ scale: zoom })
        const canvas = canvasRef.current
        const ctx = canvas.getContext('2d')
        if (!ctx) return
        canvas.width = viewport.width
        canvas.height = viewport.height
        renderTask = page.render({ canvasContext: ctx, viewport })
        await renderTask.promise
      } catch {
        // Ignore cancelled page draws
      }
    }

    void drawPage()
    return () => {
      cancelled = true
      if (renderTask?.cancel) renderTask.cancel()
    }
  }, [item, isPdfResource, currentPage, zoom, loadingPdf])

  const syncProgress = async (pageNo: number, secondsPos: number = 0) => {
    if (!item) return
    const pct = totalPages > 0 ? Math.min(100, (pageNo / totalPages) * 100) : 100
    const elapsedSec = Math.max(0, Math.min(3600, Math.round((Date.now() - openedAtRef.current) / 1000)))
    openedAtRef.current = Date.now()
    try {
      await libraryApi.upsertProgress(item.id, {
        last_page: pageNo,
        last_position_seconds: Math.round(secondsPos),
        completion_pct: pct,
        delta_time_seconds: elapsedSec,
      })
      onProgressUpdated?.()
    } catch {
      // Non-fatal in offline view
    }
  }

  if (!item) return null

  const themeBg =
    readerTheme === 'night'
      ? 'bg-slate-950 text-slate-100'
      : readerTheme === 'sepia'
      ? 'bg-[#f6efd9] text-stone-900'
      : 'bg-slate-100 text-slate-900'

  const handlePageMove = (nextPage: number) => {
    const bounded = Math.min(Math.max(1, nextPage), totalPages)
    setCurrentPage(bounded)
    void syncProgress(bounded, 0)
  }

  const handleToggleOfflineCache = async () => {
    if (isCachedOffline) {
      await removeLibraryOfflinePack(offlineScope)
      setIsCachedOffline(false)
      toast.success('Removed from offline study pack.')
      return
    }
    if (!item.has_binary) {
      toast.error('Only uploaded files can be saved offline.')
      return
    }
    if (policies && !policies.allow_offline_download && !isStaff) {
      toast.error('Offline downloads are disabled by institute policy.')
      return
    }
    try {
      const res = await libraryApi.fetchStreamBlob(item.id, true)
      await saveLibraryOfflinePack(offlineScope, {
        title: item.title,
        mimeType: item.mime_type || 'application/pdf',
        blob: res.data,
      })
      setIsCachedOffline(true)
      toast.success('Saved to scoped offline study pack (auto-cleared on logout).')
    } catch {
      toast.error('Failed to cache study material offline.')
    }
  }

  const handleDownload = async () => {
    if (!item.has_binary) {
      window.open(item.file_url, '_blank', 'noopener,noreferrer')
      return
    }
    setDownloading(true)
    try {
      const res = await libraryApi.fetchStreamBlob(item.id, true)
      const blobUrl = URL.createObjectURL(res.data)
      const a = document.createElement('a')
      a.href = blobUrl
      a.download = item.original_filename || `${item.title}.pdf`
      document.body.appendChild(a)
      a.click()
      a.remove()
      URL.revokeObjectURL(blobUrl)
      toast.success(
        policies?.enable_pdf_watermark && !isStaff
          ? 'Downloaded watermarked copy.'
          : 'Download started.',
      )
    } catch {
      toast.error('Download blocked or unavailable.')
    } finally {
      setDownloading(false)
    }
  }

  const handleAddBookmark = async () => {
    try {
      const res = await libraryApi.createBookmark(item.id, {
        page_number: isPdfResource ? currentPage : undefined,
        label: bookmarkLabel.trim() || `Page ${currentPage}`,
      })
      setBookmarks((prev) => [res.data.bookmark, ...prev])
      setBookmarkLabel('')
      toast.success(`Bookmarked Page ${currentPage}`)
    } catch {
      toast.error('Could not save bookmark.')
    }
  }

  const handleAddNote = async () => {
    if (!noteText.trim()) return
    try {
      const res = await libraryApi.createAnnotation(item.id, {
        page_number: isPdfResource ? currentPage : undefined,
        color: 'amber',
        note_text: noteText.trim(),
        is_shared_with_class: shareNoteWithClass && isStaff,
      })
      setAnnotations((prev) => [res.data.annotation, ...prev])
      setNoteText('')
      toast.success('Study note saved.')
    } catch {
      toast.error('Could not save note.')
    }
  }

  const handleAskDoubtClick = () => {
    const citation = `Ref: "${item.title}" (${item.subject_name || 'Subject'})${
      isPdfResource ? ` — Page ${currentPage}/${totalPages}` : ''
    }`
    if (onAskDoubt) {
      onAskDoubt(citation, item)
      return
    }
    if (navigator?.clipboard) {
      void navigator.clipboard.writeText(citation)
    }
    toast.success(`Copied doubt reference: ${citation}`)
  }

  return (
    <div className="fixed inset-0 z-50 flex flex-col bg-slate-900/95 backdrop-blur-xs">
      {/* Top Reader Toolbar */}
      <div className="h-12 px-4 bg-slate-900 border-b border-slate-800 text-white flex items-center justify-between gap-3 flex-shrink-0">
        <div className="flex items-center gap-3 min-w-0">
          <BookOpen className="w-4 h-4 text-primary-400 flex-shrink-0" />
          <div className="min-w-0">
            <h3 className="text-xs font-bold truncate">{item.title}</h3>
            <p className="text-[10px] text-slate-400 truncate">
              {item.subject_name} · {item.standard_name}
              {item.chapter_tag ? ` · ${item.chapter_tag}` : ''}
            </p>
          </div>
        </div>

        {/* Center PDF Controls */}
        {isPdfResource && (
          <div className="flex items-center gap-1.5 bg-slate-800/90 px-2 py-1 rounded-lg border border-slate-700">
            <button
              type="button"
              onClick={() => handlePageMove(currentPage - 1)}
              disabled={currentPage <= 1}
              className="p-1 rounded hover:bg-slate-700 disabled:opacity-40"
              title="Previous page"
            >
              <ChevronLeft className="w-3.5 h-3.5" />
            </button>
            <span className="text-[11px] font-mono px-2">
              {currentPage} / {totalPages}
            </span>
            <button
              type="button"
              onClick={() => handlePageMove(currentPage + 1)}
              disabled={currentPage >= totalPages}
              className="p-1 rounded hover:bg-slate-700 disabled:opacity-40"
              title="Next page"
            >
              <ChevronRight className="w-3.5 h-3.5" />
            </button>
            <span className="w-px h-4 bg-slate-700 mx-1" />
            <button
              type="button"
              onClick={() => setZoom((z) => Math.max(0.75, Number((z - 0.2).toFixed(2))))}
              className="p-1 rounded hover:bg-slate-700"
              title="Zoom out"
            >
              <ZoomOut className="w-3.5 h-3.5" />
            </button>
            <span className="text-[10px] font-mono w-10 text-center">{Math.round(zoom * 100)}%</span>
            <button
              type="button"
              onClick={() => setZoom((z) => Math.min(2.25, Number((z + 0.2).toFixed(2))))}
              className="p-1 rounded hover:bg-slate-700"
              title="Zoom in"
            >
              <ZoomIn className="w-3.5 h-3.5" />
            </button>
          </div>
        )}

        {/* Right Actions */}
        <div className="flex items-center gap-1.5 flex-shrink-0">
          {isPdfResource && (
            <div className="hidden sm:flex items-center bg-slate-800 rounded-lg p-0.5 border border-slate-700">
              {(['day', 'sepia', 'night'] as const).map((mode) => (
                <button
                  key={mode}
                  type="button"
                  onClick={() => setReaderTheme(mode)}
                  className={`px-2 py-1 rounded text-[10px] font-semibold capitalize transition ${
                    readerTheme === mode ? 'bg-primary-600 text-white' : 'text-slate-300 hover:text-white'
                  }`}
                >
                  {mode === 'day' ? <Sun className="w-3 h-3 inline mr-1" /> : mode === 'night' ? <Moon className="w-3 h-3 inline mr-1" /> : null}
                  {mode}
                </button>
              ))}
            </div>
          )}

          <button
            type="button"
            onClick={handleAskDoubtClick}
            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-[11px] font-bold bg-indigo-600 hover:bg-indigo-500 text-white transition"
            title="Reference this page in Batch Doubt Chat"
          >
            <MessageSquarePlus className="w-3.5 h-3.5" />
            <span className="hidden md:inline">Ask Doubt</span>
          </button>

          {item.has_binary && (
            <button
              type="button"
              onClick={handleToggleOfflineCache}
              className={`inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-[11px] font-semibold border transition ${
                isCachedOffline
                  ? 'bg-emerald-900/60 border-emerald-500/60 text-emerald-200'
                  : 'bg-slate-800 border-slate-700 text-slate-200 hover:bg-slate-700'
              }`}
              title="Cache locally in scoped IndexedDB for offline study"
            >
              <HardDrive className="w-3.5 h-3.5" />
              <span className="hidden md:inline">{isCachedOffline ? 'Saved Offline' : 'Save Offline'}</span>
            </button>
          )}

          <button
            type="button"
            onClick={handleDownload}
            disabled={downloading}
            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-[11px] font-semibold bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-100"
          >
            <Download className="w-3.5 h-3.5" />
            <span className="hidden md:inline">{downloading ? 'Preparing...' : 'Download'}</span>
          </button>

          <button
            type="button"
            onClick={() => {
              void syncProgress(currentPage, 0)
              onClose()
            }}
            className="p-1.5 rounded-lg bg-slate-800 hover:bg-rose-600 text-slate-200 transition"
            title="Close reader"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Main Split Reader Workspace */}
      <div className="flex-1 flex min-h-0 overflow-hidden">
        {/* Document / Media Surface */}
        <div className={`flex-1 overflow-auto p-6 flex flex-col items-center justify-start ${themeBg}`}>
          {isPdfResource ? (
            loadingPdf ? (
              <div className="my-auto text-center space-y-2">
                <Sparkles className="w-6 h-6 animate-pulse mx-auto text-primary-600" />
                <p className="text-xs font-semibold">Loading PDF Document...</p>
              </div>
            ) : pdfDocRef.current ? (
              <div className={`shadow-2xl rounded-lg overflow-hidden border border-black/10 ${readerTheme === 'night' ? 'invert hue-rotate-180' : ''}`}>
                <canvas ref={canvasRef} className="block max-w-full" />
              </div>
            ) : (
              <div className="my-auto max-w-md text-center space-y-3 p-6 bg-white/90 text-slate-800 rounded-2xl border border-slate-200">
                <p className="text-sm font-bold">In-App Canvas Preview Unavailable</p>
                <p className="text-xs text-slate-500">
                  This document appears to be an external reference or non-streamable PDF.
                </p>
                <button
                  type="button"
                  onClick={handleDownload}
                  className="btn-primary text-xs px-4 py-2 rounded-xl inline-flex items-center gap-1.5"
                >
                  <ExternalLink className="w-3.5 h-3.5" /> Open / Download Document
                </button>
              </div>
            )
          ) : isVideoResource && mediaObjectUrl ? (
            <div className="w-full max-w-4xl my-auto bg-black rounded-2xl overflow-hidden shadow-2xl">
              <video
                src={mediaObjectUrl}
                controls
                className="w-full max-h-[75vh]"
                onEnded={() => void syncProgress(1, item.duration_seconds || 0)}
              />
            </div>
          ) : isAudioResource && mediaObjectUrl ? (
            <div className="w-full max-w-lg my-auto bg-white text-slate-900 p-6 rounded-2xl shadow-xl space-y-4">
              <p className="text-sm font-bold">{item.title}</p>
              <audio
                src={mediaObjectUrl}
                controls
                className="w-full"
                onEnded={() => void syncProgress(1, item.duration_seconds || 0)}
              />
            </div>
          ) : (
            <div className="my-auto max-w-md text-center space-y-3 p-6 bg-white text-slate-800 rounded-2xl shadow-lg">
              <p className="text-sm font-bold">{item.title}</p>
              <p className="text-xs text-slate-500">{item.description || 'External digital resource link'}</p>
              <a
                href={item.file_url}
                target="_blank"
                rel="noopener noreferrer"
                className="btn-primary text-xs px-4 py-2 rounded-xl inline-flex items-center gap-1.5"
              >
                <ExternalLink className="w-3.5 h-3.5" /> Launch Resource
              </a>
            </div>
          )}
        </div>

        {/* Study Notes & Bookmarks Side Drawer */}
        <div className="w-80 bg-white border-l border-slate-200 flex flex-col flex-shrink-0 text-slate-800">
          <div className="flex border-b border-slate-200 text-xs font-bold">
            <button
              type="button"
              onClick={() => setSideTab('notes')}
              className={`flex-1 py-2.5 flex items-center justify-center gap-1.5 border-b-2 ${
                sideTab === 'notes' ? 'border-primary-600 text-primary-700 bg-primary-50/40' : 'border-transparent text-slate-500'
              }`}
            >
              <StickyNote className="w-3.5 h-3.5" /> Notes ({annotations.length})
            </button>
            <button
              type="button"
              onClick={() => setSideTab('bookmarks')}
              className={`flex-1 py-2.5 flex items-center justify-center gap-1.5 border-b-2 ${
                sideTab === 'bookmarks' ? 'border-primary-600 text-primary-700 bg-primary-50/40' : 'border-transparent text-slate-500'
              }`}
            >
              <Bookmark className="w-3.5 h-3.5" /> Bookmarks ({bookmarks.length})
            </button>
          </div>

          {sideTab === 'notes' ? (
            <div className="flex-1 flex flex-col min-h-0 p-3 gap-3">
              <div className="space-y-2 pb-3 border-b border-slate-100">
                <textarea
                  value={noteText}
                  onChange={(e) => setNoteText(e.target.value)}
                  placeholder={`Write study note for Page ${currentPage}...`}
                  className="w-full p-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs h-20 outline-hidden focus:ring-2 focus:ring-primary-500"
                />
                {isStaff && (
                  <label className="flex items-center gap-2 text-[11px] text-slate-600">
                    <input
                      type="checkbox"
                      checked={shareNoteWithClass}
                      onChange={(e) => setShareNoteWithClass(e.target.checked)}
                    />
                    <span>Share class tip with students</span>
                  </label>
                )}
                <button
                  type="button"
                  onClick={handleAddNote}
                  disabled={!noteText.trim()}
                  className="w-full py-1.5 rounded-lg bg-primary-600 hover:bg-primary-700 disabled:opacity-50 text-white text-xs font-bold flex items-center justify-center gap-1.5"
                >
                  <Send className="w-3 h-3" /> Save Page Note
                </button>
              </div>
              <div className="flex-1 overflow-y-auto space-y-2 custom-scrollbar">
                {annotations.length === 0 ? (
                  <p className="text-[11px] text-slate-400 text-center py-6">No notes on this resource yet.</p>
                ) : (
                  annotations.map((ann) => (
                    <div key={ann.id} className="p-2.5 rounded-xl bg-amber-50/60 border border-amber-200/70 space-y-1">
                      <div className="flex items-center justify-between text-[10px] font-bold text-amber-800">
                        <button
                          type="button"
                          onClick={() => ann.page_number && handlePageMove(ann.page_number)}
                          className="hover:underline font-mono"
                        >
                          {ann.page_number ? `Page ${ann.page_number}` : 'Note'}
                          {ann.is_shared_with_class ? ' · Faculty Shared' : ''}
                        </button>
                        {ann.is_mine && (
                          <button
                            type="button"
                            onClick={async () => {
                              await libraryApi.deleteAnnotation(item.id, ann.id)
                              setAnnotations((prev) => prev.filter((x) => x.id !== ann.id))
                            }}
                            className="text-slate-400 hover:text-rose-600"
                          >
                            <Trash2 className="w-3 h-3" />
                          </button>
                        )}
                      </div>
                      <p className="text-xs text-slate-700 whitespace-pre-wrap">{ann.note_text}</p>
                    </div>
                  ))
                )}
              </div>
            </div>
          ) : (
            <div className="flex-1 flex flex-col min-h-0 p-3 gap-3">
              <div className="flex gap-1.5 pb-3 border-b border-slate-100">
                <input
                  type="text"
                  value={bookmarkLabel}
                  onChange={(e) => setBookmarkLabel(e.target.value)}
                  placeholder={`Bookmark Page ${currentPage}`}
                  className="flex-1 px-2.5 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-xs"
                />
                <button
                  type="button"
                  onClick={handleAddBookmark}
                  className="px-2.5 py-1.5 rounded-lg bg-primary-600 text-white text-xs font-bold flex items-center gap-1"
                >
                  <Plus className="w-3.5 h-3.5" /> Add
                </button>
              </div>
              <div className="flex-1 overflow-y-auto space-y-2 custom-scrollbar">
                {bookmarks.length === 0 ? (
                  <p className="text-[11px] text-slate-400 text-center py-6">No bookmarks yet.</p>
                ) : (
                  bookmarks.map((bm) => (
                    <div
                      key={bm.id}
                      className="p-2.5 rounded-xl border border-slate-200 bg-slate-50 flex items-center justify-between gap-2"
                    >
                      <button
                        type="button"
                        onClick={() => bm.page_number && handlePageMove(bm.page_number)}
                        className="text-left min-w-0 flex-1"
                      >
                        <p className="text-xs font-bold text-slate-800 truncate">{bm.label}</p>
                        {bm.page_number && (
                          <p className="text-[10px] font-mono text-primary-600">Jump to Page {bm.page_number}</p>
                        )}
                      </button>
                      <button
                        type="button"
                        onClick={async () => {
                          await libraryApi.deleteBookmark(item.id, bm.id)
                          setBookmarks((prev) => prev.filter((x) => x.id !== bm.id))
                        }}
                        className="text-slate-400 hover:text-rose-600"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}

          {/* Mark Completed Footer */}
          <div className="p-3 border-t border-slate-200 bg-slate-50 flex items-center justify-between text-[11px]">
            <span className="text-slate-500 font-mono">
              Progress: {Math.round(Math.max(item.progress?.completion_pct || 0, totalPages > 0 ? (currentPage / totalPages) * 100 : 100))}%
            </span>
            <button
              type="button"
              onClick={() => {
                void libraryApi
                  .upsertProgress(item.id, { last_page: totalPages, completion_pct: 100, is_completed: true })
                  .then(() => {
                    toast.success('Marked resource as completed!')
                    onProgressUpdated?.()
                  })
              }}
              className="inline-flex items-center gap-1 text-emerald-700 font-bold hover:underline"
            >
              <CheckCircle2 className="w-3.5 h-3.5" /> Mark Complete
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}

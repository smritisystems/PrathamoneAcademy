/**
 * @file        libraryOfflineCache.ts
 * @project     PrathamOne Academy Coaching Institute Management System
 * @module      frontend.src.utils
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
 * @description Scoped IndexedDB offline study-pack store for Digital Library resources (keyed by institution, environment, user, and material ID) with automatic cleanup on prashant-logout.
 */

const DB_NAME = 'prathamone_library_offline_v1'
const STORE_NAME = 'offline_resources'
const DB_VERSION = 1

export interface LibraryOfflineScope {
  institutionId: number | string
  dataEnvironment: string
  userId: number | string
  materialId: number | string
}

export interface LibraryOfflineRecord extends LibraryOfflineScope {
  key: string
  title: string
  mimeType: string
  fileSizeBytes: number
  blob: Blob
  savedAt: string
}

const memoryFallback = new Map<string, LibraryOfflineRecord>()

export function buildLibraryOfflineKey(scope: LibraryOfflineScope): string {
  const inst = String(scope.institutionId || 1)
  const env = String(scope.dataEnvironment || 'PRODUCTION').toUpperCase()
  const usr = String(scope.userId || 0)
  const mat = String(scope.materialId || 0)
  return `inst:${inst}|env:${env}|usr:${usr}|mat:${mat}`
}

function hasIndexedDb(): boolean {
  return typeof window !== 'undefined' && typeof window.indexedDB !== 'undefined'
}

function openOfflineDb(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const req = window.indexedDB.open(DB_NAME, DB_VERSION)
    req.onupgradeneeded = () => {
      const db = req.result
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        const store = db.createObjectStore(STORE_NAME, { keyPath: 'key' })
        store.createIndex('userId', 'userId', { unique: false })
      }
    }
    req.onsuccess = () => resolve(req.result)
    req.onerror = () => reject(req.error || new Error('Failed to open Digital Library IndexedDB store'))
  })
}

export async function saveLibraryOfflinePack(
  scope: LibraryOfflineScope,
  payload: { title: string; mimeType: string; blob: Blob },
): Promise<LibraryOfflineRecord> {
  const key = buildLibraryOfflineKey(scope)
  const record: LibraryOfflineRecord = {
    ...scope,
    key,
    title: payload.title,
    mimeType: payload.mimeType || 'application/pdf',
    fileSizeBytes: payload.blob.size,
    blob: payload.blob,
    savedAt: new Date().toISOString(),
  }

  memoryFallback.set(key, record)
  if (!hasIndexedDb()) return record

  try {
    const db = await openOfflineDb()
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readwrite')
      tx.objectStore(STORE_NAME).put(record)
      tx.oncomplete = () => resolve()
      tx.onerror = () => reject(tx.error)
    })
    db.close()
  } catch {
    // Fallback remains in memoryFallback
  }
  return record
}

export async function loadLibraryOfflinePack(scope: LibraryOfflineScope): Promise<LibraryOfflineRecord | null> {
  const key = buildLibraryOfflineKey(scope)
  const match = (rec?: LibraryOfflineRecord | null): LibraryOfflineRecord | null => {
    if (!rec) return null
    if (
      String(rec.institutionId) !== String(scope.institutionId) ||
      String(rec.dataEnvironment).toUpperCase() !== String(scope.dataEnvironment).toUpperCase() ||
      String(rec.userId) !== String(scope.userId) ||
      String(rec.materialId) !== String(scope.materialId)
    ) {
      return null
    }
    return rec
  }

  if (!hasIndexedDb()) return match(memoryFallback.get(key))

  try {
    const db = await openOfflineDb()
    const rec = await new Promise<LibraryOfflineRecord | null>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readonly')
      const req = tx.objectStore(STORE_NAME).get(key)
      req.onsuccess = () => resolve((req.result as LibraryOfflineRecord) || null)
      req.onerror = () => reject(req.error)
    })
    db.close()
    return match(rec || memoryFallback.get(key))
  } catch {
    return match(memoryFallback.get(key))
  }
}

export async function removeLibraryOfflinePack(scope: LibraryOfflineScope): Promise<void> {
  const key = buildLibraryOfflineKey(scope)
  memoryFallback.delete(key)
  if (!hasIndexedDb()) return
  try {
    const db = await openOfflineDb()
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readwrite')
      tx.objectStore(STORE_NAME).delete(key)
      tx.oncomplete = () => resolve()
      tx.onerror = () => reject(tx.error)
    })
    db.close()
  } catch {
    // Non-fatal
  }
}

export async function clearAllLibraryOfflinePacks(): Promise<void> {
  memoryFallback.clear()
  if (!hasIndexedDb()) return
  try {
    const db = await openOfflineDb()
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readwrite')
      tx.objectStore(STORE_NAME).clear()
      tx.oncomplete = () => resolve()
      tx.onerror = () => reject(tx.error)
    })
    db.close()
  } catch {
    // Non-fatal
  }
}

let libraryLogoutHookRegistered = false

export function registerLibraryOfflineLogoutCleanup(): void {
  if (libraryLogoutHookRegistered || typeof window === 'undefined') return
  libraryLogoutHookRegistered = true
  window.addEventListener('prashant-logout', () => {
    void clearAllLibraryOfflinePacks()
  })
}

registerLibraryOfflineLogoutCleanup()

import { ref } from 'vue'

const STORE_KEY = 'ai-pr-data'
const MAX_ITEMS = 20

const items = ref([])
const fullCache = {}

function load() {
  try {
    const raw = localStorage.getItem(STORE_KEY)
    if (!raw) return
    const data = JSON.parse(raw)
    items.value = data.items || []
    Object.assign(fullCache, data.results || {})
  } catch (e) {
    console.error('[history] load failed:', e)
  }
}

function save() {
  try {
    const data = {
      items: items.value.map(item => ({ ...item })), // strip Vue reactivity
      results: { ...fullCache },
    }
    const json = JSON.stringify(data)
    localStorage.setItem(STORE_KEY, json)
    console.log('[history] saved', items.value.length, 'items, size:', json.length)
  } catch (e) {
    console.error('[history] save failed:', e)
  }
}

// Initialize on module load
load()

export function useHistory() {
  function add(meta, fullResult) {
    const id = Date.now()
    const entry = {
      id,
      timestamp: new Date().toISOString(),
      prUrl: meta.prUrl || '',
      prTitle: meta.prTitle || '',
      author: meta.author || '',
      skillId: meta.skillId || 'general_review',
      issuesCount: meta.issuesCount || 0,
      criticalCount: meta.criticalCount || 0,
      highCount: meta.highCount || 0,
      riskScore: meta.riskScore || 0,
    }
    items.value.unshift(entry)
    if (fullResult) {
      fullCache[id] = fullResult
      console.log('[history] cached full result for', id, 'keys:', Object.keys(fullResult))
    }
    // Trim
    if (items.value.length > MAX_ITEMS) {
      const removed = items.value.splice(MAX_ITEMS)
      for (const r of removed) delete fullCache[r.id]
    }
    save()
  }

  function remove(id) {
    items.value = items.value.filter(i => i.id !== id)
    delete fullCache[id]
    save()
  }

  function clear() {
    items.value = []
    for (const k of Object.keys(fullCache)) delete fullCache[k]
    save()
  }

  function getFullResult(id) {
    const cached = fullCache[id]
    if (cached) {
      console.log('[history] loaded full result:', id, 'issues:', cached.issues?.length)
      return cached
    }
    console.log('[history] no full result for:', id)
    return null
  }

  return { items, add, remove, clear, getFullResult }
}

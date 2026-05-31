import { ref, readonly } from 'vue'

export function useReview() {
  const analyzing = ref(false)
  const progress = ref({ stage: '', message: '', percent: 0 })
  const prInfo = ref(null)
  const issues = ref([])
  const summary = ref(null)
  const overall = ref(null)
  const completed = ref(false)
  const stats = ref(null)
  const error = ref(null)
  const errorTrace = ref(null)

  let eventSource = null
  let accumulatedIssues = []
  let onComplete = null

  function registerComplete(cb) {
    onComplete = cb
  }

  function start(req) {
    reset()
    analyzing.value = true

    const body = {
      pr_url: req.prUrl,
      api_key: req.apiKey,
      provider: req.provider,
      model: req.model,
      skill_id: req.skillId,
      api_base: req.apiBase || '',
      github_token: req.githubToken || '',
    }

    fetch('/api/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }).then(response => {
      if (!response.ok) {
        return response.json().then(e => {
          throw new Error(e.detail || `HTTP ${response.status}`)
        })
      }

      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      function process() {
        reader.read().then(({ done, value }) => {
          if (done) return

          buffer += decoder.decode(value, { stream: true })
          const lines = buffer.split('\n')
          buffer = lines.pop() || ''

          let eventType = ''
          for (const line of lines) {
            if (line.startsWith('event: ')) {
              eventType = line.slice(7).trim()
            } else if (line.startsWith('data: ')) {
              handleEvent(eventType, line.slice(6))
              eventType = ''
            }
          }
          process()
        }).catch(err => {
          error.value = err.message
          analyzing.value = false
        })
      }
      process()
    }).catch(err => {
      error.value = err.message
      analyzing.value = false
    })
  }

  function handleEvent(type, data) {
    try {
      const payload = JSON.parse(data)

      switch (type) {
        case 'progress':
          progress.value = payload
          break
        case 'pr_info':
          prInfo.value = payload
          break
        case 'issue':
          const exists = accumulatedIssues.find(i =>
            i.file === payload.file && i.title === payload.title
          )
          if (!exists) {
            accumulatedIssues.push(payload)
            issues.value = [...accumulatedIssues].sort(severityOrder)
          } else {
            Object.assign(exists, payload)
            issues.value = [...accumulatedIssues].sort(severityOrder)
          }
          break
        case 'summary':
          summary.value = payload
          break
        case 'overall':
          overall.value = payload
          break
        case 'complete':
          stats.value = payload
          completed.value = true
          analyzing.value = false
          if (onComplete) onComplete()
          break
        case 'error':
          error.value = payload.message
          errorTrace.value = payload.trace || null
          analyzing.value = false
          break
      }
    } catch (e) {
      // ignore parse errors on partial messages
    }
  }

  function severityOrder(a, b) {
    const order = { critical: 0, high: 1, medium: 2, low: 3, info: 4 }
    return (order[a.severity] ?? 99) - (order[b.severity] ?? 99)
  }

  function reset() {
    if (eventSource) { eventSource.close(); eventSource = null }
    analyzing.value = false
    progress.value = { stage: '', message: '', percent: 0 }
    prInfo.value = null
    issues.value = []
    accumulatedIssues = []
    summary.value = null
    overall.value = null
    completed.value = false
    stats.value = null
    error.value = null
    errorTrace.value = null
  }

  function cancel() {
    if (eventSource) { eventSource.close(); eventSource = null }
    analyzing.value = false
  }

  function loadResult(data) {
    console.log('[loadResult] called, data keys:', Object.keys(data || {}))
    if (!data || !data.prInfo) {
      console.warn('[loadResult] invalid data, prInfo missing')
      return
    }
    analyzing.value = false
    error.value = null
    prInfo.value = data.prInfo
    summary.value = data.summary || null
    overall.value = data.overall || null
    stats.value = data.stats || null
    if (data.issues && Array.isArray(data.issues)) {
      accumulatedIssues = [...data.issues]
      issues.value = [...data.issues].sort(severityOrder)
      console.log('[loadResult] loaded', issues.value.length, 'issues')
    }
    completed.value = true
    console.log('[loadResult] done: prInfo=', !!prInfo.value, 'completed=', completed.value, 'issues=', issues.value.length)
  }

  function snapshot() {
    const data = {
      prInfo: prInfo.value,
      summary: summary.value,
      overall: overall.value,
      stats: stats.value,
      issues: issues.value,
      error: error.value,
    }
    console.log('[snapshot] issues count:', data.issues?.length, 'prInfo:', !!data.prInfo, 'overall:', !!data.overall)
    return data
  }

  return {
    analyzing: readonly(analyzing),
    progress: readonly(progress),
    prInfo: readonly(prInfo),
    issues: readonly(issues),
    summary: readonly(summary),
    overall: readonly(overall),
    completed: readonly(completed),
    stats: readonly(stats),
    error: readonly(error),
    errorTrace: readonly(errorTrace),
    start,
    reset,
    cancel,
    loadResult,
    snapshot,
    registerComplete,
  }
}

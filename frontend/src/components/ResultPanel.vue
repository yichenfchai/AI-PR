<template>
  <div>
    <!-- Error -->
    <div v-if="error" class="error-banner">
      <strong>Error:</strong> {{ error }}
      <details v-if="errorTrace" style="margin-top:8px">
        <summary style="cursor:pointer;font-size:0.8rem">Trace</summary>
        <pre style="font-size:0.72rem;white-space:pre-wrap;margin-top:4px">{{ errorTrace }}</pre>
      </details>
    </div>

    <!-- Progress -->
    <div v-if="analyzing" class="card">
      <div style="display:flex;align-items:center;gap:10px;margin-bottom:8px">
        <span class="spinner"></span>
        <span style="font-weight:500">{{ progress.message }}</span>
      </div>
      <div class="progress-bar">
        <div class="progress-fill" :style="{ width: progress.percent + '%' }"></div>
      </div>
      <button class="btn btn-sm" style="margin-top:10px;background:var(--border);color:var(--text-dim)" @click="$emit('cancel')">Cancel</button>
    </div>

    <!-- Results (only show after PR info arrives) -->
    <template v-if="prInfo && !analyzing && completed">
      <!-- Header + Stats -->
      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:16px">
          <div>
            <h2 style="font-size:1.1rem;margin-bottom:6px">{{ prInfo.title }}</h2>
            <div style="font-size:0.82rem;color:var(--text-dim)">
              <span>{{ prInfo.author }}</span> ·
              <span>{{ prInfo.branch }}</span> ·
              <a :href="prInfo.url" target="_blank" style="color:var(--accent);text-decoration:none">View on GitHub ↗</a>
            </div>
          </div>
          <div v-if="overall" class="risk-gauge">
            <div :class="['risk-circle', riskClass]">{{ overall.risk_score ?? '?' }}</div>
            <div class="risk-label">Risk Score</div>
          </div>
        </div>

        <!-- Stats -->
        <div class="stats-row" style="margin-top:12px">
          <div class="stat">
            <div class="stat-value">{{ prInfo.stats.files }}</div>
            <div class="stat-label">Files Changed</div>
          </div>
          <div class="stat">
            <div class="stat-value" style="color:var(--green)">+{{ prInfo.stats.additions }}</div>
            <div class="stat-label">Additions</div>
          </div>
          <div class="stat">
            <div class="stat-value" style="color:var(--red)">-{{ prInfo.stats.deletions }}</div>
            <div class="stat-label">Deletions</div>
          </div>
          <div class="stat">
            <div class="stat-value" :class="issues.length > 0 ? 'high' : 'ok'">{{ issues.length }}</div>
            <div class="stat-label">Issues Found</div>
          </div>
        </div>
      </div>

      <!-- Summary -->
      <div v-if="summary" class="card">
        <div class="card-title">Summary</div>
        <p style="font-size:0.9rem;line-height:1.6">{{ summary.summary }}</p>
        <div v-if="summary.impact" style="margin-top:10px">
          <span style="font-size:0.8rem;color:var(--text-muted)">Impact: </span>
          <span :class="['issue-badge', 'badge-' + impactSeverity]" style="font-size:0.72rem">{{ summary.impact?.toUpperCase() }}</span>
        </div>
        <p v-if="summary.key_risk" style="font-size:0.82rem;color:var(--orange);margin-top:8px">
          ⚠ Key Risk: {{ summary.key_risk }}
        </p>
      </div>

      <!-- Tabs -->
      <div class="tabs">
        <button :class="['tab', { active: tab === 'issues' }]" @click="tab = 'issues'">
          Issues ({{ issues.length }})
        </button>
        <button :class="['tab', { active: tab === 'suggestions' }]" @click="tab = 'suggestions'">
          Suggestions
        </button>
        <button :class="['tab', { active: tab === 'assessment' }]" @click="tab = 'assessment'">
          Assessment
        </button>
      </div>

      <!-- Issues Tab -->
      <div v-if="tab === 'issues'">
        <div v-if="issues.length === 0" class="empty-state">
          <div class="icon">🎉</div>
          <p>No issues found! This PR looks clean.</p>
        </div>
        <IssueCard v-for="(issue, idx) in issues" :key="idx" :issue="issue" :index="idx + 1" />
      </div>

      <!-- Suggestions Tab -->
      <div v-if="tab === 'suggestions' && overall">
        <div class="card">
          <ul style="padding-left:20px;font-size:0.9rem;line-height:2">
            <li v-for="(s, i) in overall.suggestions || []" :key="i">{{ s }}</li>
          </ul>
          <div v-if="(overall.suggestions || []).length === 0" style="text-align:center;padding:20px;color:var(--text-muted)">
            No specific suggestions.
          </div>
        </div>
      </div>

      <!-- Assessment Tab -->
      <div v-if="tab === 'assessment' && overall">
        <div class="card" v-if="overall.quality_comment">
          <div class="card-title">Quality Assessment</div>
          <p style="font-size:0.9rem;line-height:1.6">{{ overall.quality_comment }}</p>
        </div>
        <div class="card" v-if="overall.positive_notes">
          <div class="card-title">👍 Positive</div>
          <p style="font-size:0.9rem;line-height:1.6">{{ overall.positive_notes }}</p>
        </div>
        <div class="card" v-if="overall.recommended_action">
          <div class="card-title">Recommendation</div>
          <span :class="['issue-badge', actionBadge]" style="font-size:0.82rem">
            {{ actionLabel }}
          </span>
        </div>
        <div class="card" v-if="overall.compliance_notes">
          <div class="card-title">Compliance</div>
          <p style="font-size:0.85rem;line-height:1.6;color:var(--orange)">{{ overall.compliance_notes }}</p>
        </div>
      </div>

      <!-- Top Issues -->
      <div v-if="overall?.top_issues?.length" class="card">
        <div class="card-title">Top Issues Summary</div>
        <ol style="padding-left:20px;font-size:0.88rem;line-height:2.2">
          <li v-for="(t, i) in overall.top_issues" :key="i">{{ t }}</li>
        </ol>
      </div>

      <div style="text-align:center;padding:12px 0">
        <button class="btn btn-sm" style="background:var(--border);color:var(--text-dim)" @click="$emit('reset')">
          ← New Review
        </button>
      </div>
    </template>

    <!-- Empty state when no review started -->
    <div v-if="!prInfo && !analyzing && !error" class="empty-state" style="padding-top:100px">
      <div class="icon">📋</div>
      <p>Enter a GitHub PR URL and start a review</p>
      <p style="font-size:0.82rem;color:var(--text-muted)">Results will appear here in real-time</p>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import IssueCard from './IssueCard.vue'

const props = defineProps({
  analyzing: Boolean,
  progress: Object,
  prInfo: Object,
  issues: Array,
  summary: Object,
  overall: Object,
  completed: Boolean,
  stats: Object,
  error: String,
  errorTrace: String,
})

defineEmits(['cancel', 'reset'])

const tab = ref('issues')

const riskClass = computed(() => {
  const s = props.overall?.risk_score ?? 0
  if (s >= 8) return 'risk-critical'
  if (s >= 6) return 'risk-high'
  if (s >= 4) return 'risk-medium'
  return 'risk-low'
})

const impactSeverity = computed(() => {
  const m = { low: 'low', medium: 'medium', high: 'high' }
  return m[props.summary?.impact] || 'medium'
})

const actionBadge = computed(() => {
  const m = { approve: 'badge-low', request_changes: 'badge-high', comment: 'badge-medium' }
  return m[props.overall?.recommended_action] || 'badge-info'
})

const actionLabel = computed(() => {
  const m = { approve: '✅ Approve', request_changes: '❌ Request Changes', comment: '💬 Comment' }
  return m[props.overall?.recommended_action] || props.overall?.recommended_action
})
</script>

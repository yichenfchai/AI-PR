<template>
  <div :class="['issue-card', 'severity-' + issue.severity]">
    <div class="issue-header">
      <span class="issue-title">{{ index }}. {{ issue.title }}</span>
      <span :class="['issue-badge', 'badge-' + issue.severity]">{{ issue.severity }}</span>
    </div>

    <div class="issue-meta">
      <span v-if="issue.file">📁 {{ issue.file }}{{ issue.line ? ':' + issue.line : '' }}</span>
      <span>🏷 {{ issue.category }}</span>
      <span>🤖 {{ issue.source === 'static' ? t('issue.static') : t('issue.ai') }}</span>
      <span v-if="issue.cwe">CWE: {{ issue.cwe }}</span>
    </div>

    <div v-if="issue.description" class="issue-desc">{{ issue.description }}</div>

    <div v-if="issue.suggestion" class="issue-suggestion">💡 {{ issue.suggestion }}</div>

    <div v-if="issue.codeSnippet">
      <div class="code-label">{{ t('issue.code') }}</div>
      <div class="code-block">{{ issue.codeSnippet }}</div>
    </div>

    <div v-if="issue.optimizedCode && issue.codeSnippet" style="margin-top:12px">
      <div style="display:flex;gap:16px">
        <div class="code-label">{{ t('issue.before') }}</div>
        <div class="code-label after">{{ t('issue.after') }}</div>
      </div>
      <div class="diff-grid">
        <div class="code-block" style="border-left:2px solid var(--red)">{{ issue.codeSnippet }}</div>
        <div class="code-block" style="border-left:2px solid var(--green)">{{ issue.optimizedCode }}</div>
      </div>
    </div>

    <div v-for="(val, key) in extraFields" :key="key" style="margin-top:6px">
      <span style="font-size:0.72rem;color:var(--text-muted);text-transform:uppercase">{{ key }}: </span>
      <span style="font-size:0.82rem" v-if="typeof val === 'string'">{{ val }}</span>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({ issue: Object, index: Number, t: Function })

const knownKeys = ['file', 'line', 'severity', 'category', 'title', 'description', 'suggestion', 'codeSnippet', 'source', 'optimizedCode', 'cwe']

const extraFields = computed(() => {
  const extra = {}
  for (const [k, v] of Object.entries(props.issue)) {
    if (!knownKeys.includes(k) && v !== null && v !== undefined && v !== '') extra[k] = v
  }
  return extra
})
</script>

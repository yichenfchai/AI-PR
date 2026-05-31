<template>
  <div :class="['issue-card', 'severity-' + issue.severity]">
    <div class="issue-header">
      <span class="issue-title">{{ index }}. {{ issue.title }}</span>
      <span :class="['issue-badge', 'badge-' + issue.severity]">{{ issue.severity }}</span>
    </div>

    <div class="issue-meta">
      <span v-if="issue.file">📁 {{ issue.file }}{{ issue.line ? ':' + issue.line : '' }}</span>
      <span>🏷 {{ issue.category }}</span>
      <span>🤖 {{ issue.source === 'static' ? 'Static Rule' : 'AI' }}</span>
      <span v-if="issue.cwe">CWE: {{ issue.cwe }}</span>
    </div>

    <div v-if="issue.description" class="issue-desc">
      {{ issue.description }}
    </div>

    <div v-if="issue.suggestion" class="issue-suggestion">
      💡 {{ issue.suggestion }}
    </div>

    <!-- Code snippet -->
    <div v-if="issue.codeSnippet">
      <div class="code-label">Code</div>
      <div class="code-block">{{ issue.codeSnippet }}</div>
    </div>

    <!-- Optimized code (diff view) -->
    <div v-if="issue.optimizedCode && issue.codeSnippet">
      <div style="margin-top: 12px">
        <div class="code-label">Before</div>
        <div class="code-label after" style="display:inline-block;margin-left:16px">After</div>
      </div>
      <div class="diff-grid">
        <div class="code-block" style="border-left:2px solid var(--red);border-left-width:2px">{{ issue.codeSnippet }}</div>
        <div class="code-block" style="border-left:2px solid var(--green);border-left-width:2px">{{ issue.optimizedCode }}</div>
      </div>
    </div>

    <!-- Extra fields (dynamic from skill schema) -->
    <div v-for="(val, key) in extraFields" :key="key" style="margin-top:6px">
      <span style="font-size:0.72rem;color:var(--text-muted);text-transform:uppercase">{{ key }}: </span>
      <span style="font-size:0.82rem" v-if="typeof val === 'string'">{{ val }}</span>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  issue: Object,
  index: Number,
})

const knownKeys = ['file', 'line', 'severity', 'category', 'title', 'description', 'suggestion', 'codeSnippet', 'source', 'optimizedCode', 'cwe']

const extraFields = computed(() => {
  const extra = {}
  for (const [k, v] of Object.entries(props.issue)) {
    if (!knownKeys.includes(k) && v !== null && v !== undefined && v !== '') {
      extra[k] = v
    }
  }
  return extra
})
</script>

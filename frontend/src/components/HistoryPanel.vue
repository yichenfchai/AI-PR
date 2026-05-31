<template>
  <div class="card" style="margin-bottom:8px">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px">
      <span class="card-title" style="margin-bottom:0">{{ t('history.title') }}</span>
      <button v-if="items.length" class="btn btn-sm" style="background:var(--border);color:var(--text-dim);font-size:0.7rem" @click="$emit('clearAll')">
        {{ t('history.clear') }}
      </button>
    </div>
    <div v-if="items.length === 0" class="empty-state" style="padding:20px">
      <p style="font-size:0.8rem">{{ t('history.empty') }}</p>
    </div>
    <div v-else style="max-height:300px;overflow-y:auto">
      <div
        v-for="(item, idx) in items"
        :key="item.id"
        class="history-item"
        :style="{ animationDelay: (idx * 0.03) + 's' }"
        @click="$emit('select', item)"
      >
        <div style="flex:1;min-width:0">
          <div class="hi-title">{{ item.prTitle || item.prUrl }}</div>
          <div style="font-size:0.7rem;color:var(--text-muted);margin-top:2px">
            {{ formatDate(item.timestamp) }} · {{ item.author }}
          </div>
          <div v-if="item.criticalCount || item.highCount" style="display:flex;gap:6px;margin-top:3px">
            <span v-if="item.criticalCount" class="sev-dot crit">{{ item.criticalCount }}</span>
            <span v-if="item.highCount" class="sev-dot high">{{ item.highCount }}</span>
          </div>
        </div>
        <div class="hi-meta" style="text-align:right">
          <div style="font-size:0.85rem;font-weight:700" :style="{ color: item.riskScore >= 6 ? 'var(--red)' : 'var(--green)' }">{{ item.riskScore }}</div>
          <div style="font-size:0.65rem;color:var(--text-muted)">{{ t('history.risk') }}</div>
        </div>
        <span class="hi-delete" @click.stop="$emit('remove', item.id)">✕</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { useI18n } from '../composables/useI18n.js'
const { t } = useI18n()

defineProps({ items: Array })
defineEmits(['select', 'remove', 'clearAll'])

function formatDate(iso) {
  const d = new Date(iso)
  const now = new Date()
  const diff = now - d
  if (diff < 3600000) return Math.round(diff / 60000) + 'm ago'
  if (diff < 86400000) return Math.round(diff / 3600000) + 'h ago'
  return d.toLocaleDateString()
}
</script>

<style scoped>
.sev-dot {
  display: inline-flex; align-items: center; justify-content: center;
  min-width: 18px; height: 16px; border-radius: 8px;
  font-size: 0.6rem; font-weight: 700; padding: 0 4px;
  color: #fff;
}
.sev-dot.crit { background: var(--critical); }
.sev-dot.high { background: var(--high); }
</style>

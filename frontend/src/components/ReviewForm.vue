<template>
  <div class="card">
    <div class="card-title">Start Review</div>

    <!-- Skill Selection -->
    <div class="form-group">
      <label>Review Skill</label>
      <div class="skill-grid">
        <button
          v-for="s in skills"
          :key="s.id"
          class="skill-option"
          :class="{ active: form.skillId === s.id }"
          @click="form.skillId = s.id"
        >
          <span class="skill-icon">{{ iconMap[s.icon] || '?' }}</span>
          {{ s.name }}
        </button>
      </div>
    </div>

    <!-- Provider -->
    <div class="form-group">
      <label>AI Provider</label>
      <select v-model="form.provider" @change="onProviderChange">
        <option v-for="(info, id) in models" :key="id" :value="id">
          {{ info.label }}
        </option>
      </select>
    </div>

    <!-- Model -->
    <div class="form-group">
      <label>Model</label>
      <select v-model="form.model">
        <option v-for="m in currentModels" :key="m" :value="m">{{ m }}</option>
      </select>
      <div v-if="form.provider === 'openai_compatible' || form.provider === 'ollama'" class="form-group" style="margin-top:8px">
        <input v-model="form.apiBase" :placeholder="providerBasePlaceholder" />
      </div>
    </div>

    <!-- API Key -->
    <div class="form-group">
      <label>API Key</label>
      <input
        v-model="form.apiKey"
        type="password"
        :placeholder="apiKeyPlaceholder"
        autocomplete="off"
      />
    </div>

    <!-- PR URL -->
    <div class="form-group">
      <label>GitHub PR URL</label>
      <input
        v-model="form.prUrl"
        type="url"
        placeholder="https://github.com/owner/repo/pull/123"
      />
    </div>

    <!-- GitHub Token (optional) -->
    <div class="form-group">
      <label>GitHub Token (optional, for private repos)</label>
      <input
        v-model="form.githubToken"
        type="password"
        placeholder="ghp_xxxxx"
        autocomplete="off"
      />
    </div>

    <!-- Submit -->
    <button
      class="btn btn-primary"
      @click="submit"
      :disabled="!canSubmit || analyzing"
    >
      <span v-if="analyzing" class="spinner"></span>
      {{ analyzing ? 'Analyzing...' : 'Start Review' }}
    </button>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onBeforeUnmount } from 'vue'

const emit = defineEmits(['start'])
const props = defineProps({ analyzing: Boolean })

const iconMap = { shield: '🔒', zap: '⚡', eye: '👁', wand: '🪄', code: '💻' }

const skills = ref([])
const models = ref({})

const STORAGE_KEY = 'ai-pr-review-prefs'

const form = reactive({
  skillId: 'general_review',
  provider: 'openai',
  model: 'gpt-4o',
  apiKey: '',
  apiBase: '',
  prUrl: '',
  githubToken: '',
})

const currentModels = computed(() => {
  return models.value[form.provider]?.models || []
})

const providerBasePlaceholder = computed(() => {
  if (form.provider === 'ollama') return 'http://localhost:11434'
  return 'https://your-api-endpoint.com'
})

const apiKeyPlaceholder = computed(() => {
  const m = { openai: 'sk-xxxxx', deepseek: 'sk-xxxxx', glm: 'xxxxx.xxxxx', anthropic: 'sk-ant-xxxxx', ollama: '(optional)', openai_compatible: 'sk-xxxxx' }
  return m[form.provider] || 'API Key'
})

const canSubmit = computed(() => {
  return form.prUrl && form.prUrl.includes('github.com') && (form.apiKey || form.provider === 'ollama')
})

function onProviderChange() {
  const info = models.value[form.provider]
  if (info?.models?.length) {
    form.model = info.models[0]
  }
}

function submit() {
  if (!canSubmit.value) return
  _savePrefs()
  emit('start', { ...form })
}

onMounted(async () => {
  // Load skills
  try {
    const r = await fetch('/api/skills')
    if (r.ok) skills.value = await r.json()
  } catch (e) { /* failed */ }

  // Load models list
  try {
    const r = await fetch('/api/models')
    if (r.ok) models.value = await r.json()
  } catch (e) { /* failed */ }

  // Restore prefs
  _loadPrefs()
})

function _savePrefs() {
  const prefs = {
    skillId: form.skillId, provider: form.provider, model: form.model,
    apiKey: form.apiKey, prUrl: form.prUrl, githubToken: form.githubToken,
  }
  localStorage.setItem(STORAGE_KEY, JSON.stringify(prefs))
}

function _loadPrefs() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return
    const prefs = JSON.parse(raw)
    if (prefs.skillId) form.skillId = prefs.skillId
    if (prefs.provider) form.provider = prefs.provider
    if (prefs.model) form.model = prefs.model
    if (prefs.prUrl) form.prUrl = prefs.prUrl
    if (prefs.githubToken) form.githubToken = prefs.githubToken
    // Don't auto-restore apiKey for security — but we can hint it
  } catch (e) { /* ignore */ }
}
</script>

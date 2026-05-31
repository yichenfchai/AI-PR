<template>
  <div class="card">
    <div class="card-title">{{ t('form.title') }}</div>

    <!-- Skill Selection -->
    <div class="form-group">
      <label>{{ t('form.skill') }}</label>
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
      <label>{{ t('form.provider') }}</label>
      <select v-model="form.provider" @change="onProviderChange">
        <option v-for="(info, id) in models" :key="id" :value="id">
          {{ info.label }}
        </option>
      </select>
    </div>

    <!-- Model -->
    <div class="form-group">
      <label>{{ t('form.model') }}</label>
      <select v-model="form.model">
        <option v-for="m in currentModels" :key="m" :value="m">{{ m }}</option>
      </select>
      <div v-if="form.provider === 'openai_compatible' || form.provider === 'ollama' || form.provider === 'glm' || form.provider === 'deepseek'" class="form-group" style="margin-top:8px">
        <input v-model="form.apiBase" :placeholder="providerBasePlaceholder" />
      </div>
    </div>

    <!-- API Key -->
    <div class="form-group">
      <label>{{ t('form.apiKey') }}</label>
      <input
        v-model="form.apiKey"
        type="password"
        :placeholder="apiKeyPlaceholder"
        autocomplete="off"
      />
    </div>

    <!-- PR URL -->
    <div class="form-group">
      <label>{{ t('form.prUrl') }}</label>
      <input
        v-model="form.prUrl"
        type="url"
        placeholder="https://github.com/owner/repo/pull/123"
      />
    </div>

    <!-- GitHub Token (optional) -->
    <div class="form-group">
      <label>{{ t('form.githubToken') }}</label>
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
      {{ analyzing ? t('form.analyzing') : t('form.start') }}
    </button>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch } from 'vue'

const props = defineProps({ analyzing: Boolean, t: Function, savedApiKey: String })
const emit = defineEmits(['start'])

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

// Auto-fill saved API key from encrypted storage
watch(() => props.savedApiKey, (val) => {
  if (val && !form.apiKey) form.apiKey = val
}, { immediate: true })

const currentModels = computed(() => models.value[form.provider]?.models || [])

// Static fallback if backend is unreachable
const FALLBACK_MODELS = {
  openai: { label: 'OpenAI', default_base: 'https://api.openai.com', models: ['gpt-4o', 'gpt-4o-mini', 'gpt-4-turbo', 'o3-mini'] },
  deepseek: { label: 'DeepSeek', default_base: 'https://api.deepseek.com', models: ['deepseek-chat', 'deepseek-reasoner'] },
  glm: { label: 'ZhipuAI GLM', default_base: 'https://open.bigmodel.cn/api/paas/v4', models: ['glm-4-plus', 'glm-4-flash', 'glm-4-air', 'glm-4-long'] },
  anthropic: { label: 'Anthropic Claude', default_base: 'https://api.anthropic.com', models: ['claude-sonnet-4-20250514', 'claude-3-5-sonnet-20241022'] },
  ollama: { label: 'Ollama (Local)', default_base: 'http://localhost:11434', models: ['llama3.2', 'codellama', 'deepseek-r1', 'qwen2.5'] },
  openai_compatible: { label: 'OpenAI Compatible', default_base: '', models: [] },
}

onMounted(async () => {
  try {
    const r = await fetch('/api/skills')
    if (r.ok) skills.value = await r.json()
    else console.warn('[fetch] /api/skills failed:', r.status)
  } catch (e) { console.warn('[fetch] /api/skills error:', e.message) }

  try {
    const r = await fetch('/api/models')
    if (r.ok) models.value = await r.json()
    else { console.warn('[fetch] /api/models failed:', r.status, 'using fallback'); throw new Error('fallback') }
  } catch (e) {
    console.warn('[fetch] /api/models unreachable, using static fallback')
    models.value = { ...FALLBACK_MODELS }
  }

  _loadPrefs()
})

const providerBasePlaceholder = computed(() => {
  if (form.provider === 'ollama') return 'http://localhost:11434'
  return 'https://your-api-endpoint.com'
})

const apiKeyPlaceholder = computed(() => {
  const m = { openai: 'sk-xxxxx', deepseek: 'sk-xxxxx', glm: 'xxxxx.xxxxx', anthropic: 'sk-ant-xxxxx', ollama: '(optional)', openai_compatible: 'sk-xxxxx' }
  return m[form.provider] || 'API Key'
})

const canSubmit = computed(() => form.prUrl && form.prUrl.includes('github.com') && (form.apiKey || form.provider === 'ollama'))

let _isLoadingPrefs = false

function onProviderChange() {
  const info = models.value[form.provider]
  if (!info?.models?.length) return
  // Only auto-select first model if current one is not valid for this provider
  if (!info.models.includes(form.model)) {
    form.model = info.models[0]
  }
}

// Auto-save prefs on any change (skip during initial load from localStorage)
watch(form, () => {
  if (!_isLoadingPrefs) _savePrefs()
}, { deep: true })

function submit() {
  if (!canSubmit.value) return
  _savePrefs()
  emit('start', { ...form })
}

function _savePrefs() {
  const data = {
    skillId: form.skillId, provider: form.provider, model: form.model,
    apiKey: form.apiKey, prUrl: form.prUrl, githubToken: form.githubToken,
  }
  localStorage.setItem(STORAGE_KEY, JSON.stringify(data))
  console.log('[prefs] saved:', { provider: data.provider, model: data.model, hasApiKey: !!data.apiKey })
}

function _loadPrefs() {
  _isLoadingPrefs = true
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) { console.log('[prefs] no saved prefs found'); _isLoadingPrefs = false; return }
    const prefs = JSON.parse(raw)
    console.log('[prefs] loaded:', { provider: prefs.provider, model: prefs.model, hasApiKey: !!prefs.apiKey, hasToken: !!prefs.githubToken })
    if (prefs.skillId) form.skillId = prefs.skillId
    if (prefs.provider) { form.provider = prefs.provider; onProviderChange() }
    if (prefs.model) form.model = prefs.model
    if (prefs.apiKey) form.apiKey = prefs.apiKey
    if (prefs.apiBase) form.apiBase = prefs.apiBase
    if (prefs.githubToken) form.githubToken = prefs.githubToken
    const lastUrl = localStorage.getItem('ai-pr-last-url')
    if (lastUrl) { form.prUrl = lastUrl; localStorage.removeItem('ai-pr-last-url') }
  } catch (e) {
    console.error('[prefs] load failed:', e)
  }
  _isLoadingPrefs = false
}
</script>

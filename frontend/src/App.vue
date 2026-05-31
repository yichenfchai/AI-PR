<template>
  <div>
    <!-- ============ Login Gate ============ -->
    <div v-if="!isLoggedIn" class="modal-overlay" style="z-index:999">
      <div class="auth-screen">
        <div class="auth-card">
          <div class="auth-header">
            <div class="auth-logo">✦</div>
            <h2>AI PR Review</h2>
            <p>{{ isRegistering ? 'Create an account' : 'Sign in to continue' }}</p>
          </div>

          <form @submit.prevent="handleAuth" style="margin-top:20px">
            <div class="form-group">
              <label>Username</label>
              <input
                v-model="authForm.username"
                autocomplete="username"
                maxlength="30"
                placeholder="Enter username"
                ref="usernameInput"
              />
            </div>
            <div class="form-group">
              <label>Password</label>
              <input
                v-model="authForm.password"
                type="password"
                autocomplete="current-password"
                maxlength="128"
                placeholder="Min 4 characters"
                @keyup.enter="handleAuth"
              />
            </div>

            <p v-if="authError" class="auth-error">{{ authError }}</p>

            <button class="btn btn-primary" type="submit" :disabled="authLoading" style="margin-bottom:10px">
              <span v-if="authLoading" class="spinner" style="margin-right:6px"></span>
              {{ isRegistering ? 'Register & Login' : 'Sign In' }}
            </button>

            <p class="auth-switch">
              {{ isRegistering ? 'Already have an account?' : 'New user?' }}
              <a @click="isRegistering = !isRegistering; authError = ''">
                {{ isRegistering ? 'Sign in' : 'Register' }}
              </a>
            </p>
          </form>
        </div>
      </div>
    </div>

    <!-- ============ Main App ============ -->
    <template v-if="isLoggedIn">
      <HeaderBar
        :sessionExpiry="sessionExpiry"
        :formatTime="formatTime"
        @toggleHistory="showHistory = !showHistory"
        @logout="handleLogout"
      />

      <div class="layout">
        <aside class="sidebar">
          <HistoryPanel
            v-if="showHistory"
            :items="historyItems"
            @select="loadFromHistory"
            @remove="history.remove"
            @clearAll="history.clear"
          />
          <ReviewForm @start="handleStart" :analyzing="analyzing" :t="t" :savedApiKey="savedApiKey" />
        </aside>

        <main class="main">
          <ResultPanel
            :analyzing="analyzing"
            :progress="progress"
            :prInfo="prInfo"
            :issues="issues"
            :summary="summary"
            :overall="overall"
            :completed="completed"
            :stats="stats"
            :error="error"
            :errorTrace="errorTrace"
            :t="t"
            @cancel="handleCancel"
            @reset="handleReset"
          />
        </main>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, nextTick } from 'vue'
import { useReview } from './composables/useReview.js'
import { useHistory } from './composables/useHistory.js'
import { useI18n } from './composables/useI18n.js'
import { useAuth } from './composables/useAuth.js'
import HeaderBar from './components/HeaderBar.vue'
import ReviewForm from './components/ReviewForm.vue'
import ResultPanel from './components/ResultPanel.vue'
import HistoryPanel from './components/HistoryPanel.vue'

const { t } = useI18n()
const history = useHistory()
const {
  login, register, logout, saveApiKey, getApiKey, getUser,
  isLoggedIn, isInitialized, sessionExpiry, formatTime,
} = useAuth()

const {
  analyzing, progress, prInfo, issues, summary,
  overall, completed, stats, error, errorTrace,
  start, reset, cancel, loadResult, snapshot, registerComplete,
} = useReview()

// ---- Auth Gate ----
const isRegistering = ref(false)
const authLoading = ref(false)
const authError = ref('')
const authForm = reactive({ username: '', password: '' })
const usernameInput = ref(null)
const savedApiKey = ref('')
const userPassword = ref('')

async function handleAuth() {
  authError.value = ''
  authLoading.value = true
  try {
    const result = isRegistering.value
      ? await register(authForm.username, authForm.password)
      : await login(authForm.username, authForm.password)

    userPassword.value = authForm.password
    if (result.apiKey) {
      savedApiKey.value = result.apiKey
    }

    authForm.username = ''
    authForm.password = ''
  } catch (e) {
    authError.value = e.message
  } finally {
    authLoading.value = false
  }
}

function handleLogout() {
  logout()
  reset()
  savedApiKey.value = ''
  userPassword.value = ''
  showHistory.value = false
}

// ---- Review ----
const showHistory = ref(false)
const historyItems = history.items
const lastReq = ref(null)

function handleStart(payload) {
  lastReq.value = payload
  showHistory.value = false
  if (payload.apiKey && userPassword.value) {
    saveApiKey(payload.apiKey, userPassword.value)
  }
  start(payload)
}

function handleCancel() { cancel() }
function handleReset() {
  reset()
  lastReq.value = null
}

function loadFromHistory(item) {
  showHistory.value = false
  console.log('[loadFromHistory] loading:', item.id, item.prTitle || item.prUrl)
  const full = history.getFullResult(item.id)
  if (full && full.prInfo) {
    console.log('[loadFromHistory] found full data, injecting...')
    loadResult(full)
    return
  }
  console.log('[loadFromHistory] no cached result for this item')
  if (item.prUrl) {
    localStorage.setItem('ai-pr-last-url', item.prUrl)
  }
}

// Register reliable save callback — fires at the exact moment review completes
registerComplete(() => {
  if (!lastReq.value) return
  const snap = snapshot()
  const critCount = snap.issues?.filter(i => i.severity === 'critical').length || 0
  const highCount = snap.issues?.filter(i => i.severity === 'high').length || 0
  console.log('[registerComplete] saving history, issues:', snap.issues?.length)
  history.add({
    prUrl: lastReq.value.prUrl,
    prTitle: snap.prInfo?.title || '',
    author: snap.prInfo?.author || '',
    skillId: lastReq.value.skillId || 'general_review',
    issuesCount: snap.issues?.length || 0,
    criticalCount: critCount,
    highCount: highCount,
    riskScore: snap.overall?.risk_score || 0,
  }, snap)
})

onMounted(() => {
  nextTick(() => {
    if (!isLoggedIn.value) usernameInput.value?.focus()
  })
})
</script>

<style scoped>
.auth-screen {
  display: flex; align-items: center; justify-content: center;
  min-height: 100vh; padding: 20px;
}
.auth-card {
  background: var(--bg-card); border: 1px solid var(--border);
  border-radius: 12px; padding: 36px 32px;
  width: 100%; max-width: 400px; box-shadow: 0 8px 32px rgba(0,0,0,0.25);
  animation: slideUp 0.5s ease;
}
.auth-header { text-align: center; }
.auth-logo { font-size: 2.5rem; margin-bottom: 8px; color: var(--accent); }
.auth-header h2 { font-size: 1.4rem; margin-bottom: 4px; }
.auth-header p { font-size: 0.85rem; color: var(--text-dim); }
.auth-error {
  background: rgba(248,81,73,0.1); border: 1px solid var(--red);
  border-radius: 6px; padding: 8px 12px; font-size: 0.8rem;
  color: var(--red); margin-bottom: 12px; animation: shake 0.5s ease;
}
.auth-switch { text-align: center; font-size: 0.82rem; color: var(--text-dim); }
.auth-switch a { color: var(--accent); cursor: pointer; text-decoration: none; }
.auth-switch a:hover { text-decoration: underline; }
</style>

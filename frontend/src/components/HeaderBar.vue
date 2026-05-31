<template>
  <header class="header-bar">
    <div class="header-left">
      <span class="header-logo">✦ AI PR Review</span>
    </div>
    <div class="header-right" style="position:relative">
      <span v-if="sessionExpiry > 0" class="session-timer" :class="{ warning: sessionExpiry < 600 }">
        {{ formatTime(sessionExpiry) }}
      </span>
      <button class="icon-btn" :title="t('history.title')" @click="$emit('toggleHistory')">📋</button>
      <button class="icon-btn" @click="toggleTheme" :title="theme === 'dark' ? 'Light' : 'Dark'">
        {{ theme === 'dark' ? '🌙' : '☀️' }}
      </button>
      <button class="icon-btn" @click="toggleLocale" :title="locale === 'zh-CN' ? 'English' : '中文'">
        {{ locale === 'zh-CN' ? '中' : 'EN' }}
      </button>

      <div style="position:relative">
        <div class="avatar-circle" :style="{ background: getUser().avatar.color }" @click="showMenu = !showMenu">
          {{ getUser().avatar.initial }}
        </div>
        <div v-if="showMenu" class="user-dropdown" @click.stop>
          <div style="display:flex;align-items:center;gap:10px;margin-bottom:10px">
            <div class="avatar-circle" :style="{ background: getUser().avatar.color }" style="width:40px;height:40px;font-size:1rem">
              {{ getUser().avatar.initial }}
            </div>
            <div>
              <div style="font-weight:600;font-size:0.9rem">{{ getUser().username }}</div>
              <div style="font-size:0.72rem;color:var(--text-muted)">{{ getUser().role }}</div>
            </div>
          </div>
          <button class="btn btn-sm" style="width:100%;margin-bottom:6px;background:var(--border);color:var(--text-dim)" @click="openChangePw">
            🔑 Change Password
          </button>
          <button class="btn btn-sm btn-danger" style="width:100%" @click="handleLogout">
            {{ t('user.logout') }}
          </button>
        </div>
      </div>

      <!-- Change Password Modal -->
      <Teleport to="body">
        <div v-if="showChangePw" class="modal-overlay" @click.self="showChangePw = false">
          <div class="modal-content">
            <h3 style="margin-bottom:16px">Change Password</h3>
            <div class="form-group">
              <label>Current Password</label>
              <input v-model="pwForm.oldPw" type="password" />
            </div>
            <div class="form-group">
              <label>New Password</label>
              <input v-model="pwForm.newPw" type="password" placeholder="Min 4 characters" />
            </div>
            <div class="form-group">
              <label>Confirm New Password</label>
              <input v-model="pwForm.confirmPw" type="password" @keyup.enter="doChangePw" />
            </div>
            <p v-if="pwError" class="auth-error" style="margin-bottom:10px">{{ pwError }}</p>
            <p v-if="pwSuccess" style="color:var(--green);font-size:0.82rem;margin-bottom:10px">{{ pwSuccess }}</p>
            <div style="display:flex;gap:8px">
              <button class="btn btn-primary" @click="doChangePw" :disabled="pwLoading">
                <span v-if="pwLoading" class="spinner" style="margin-right:6px"></span>
                Save
              </button>
              <button class="btn btn-sm" style="background:var(--border);color:var(--text-dim)" @click="showChangePw = false">
                Cancel
              </button>
            </div>
          </div>
        </div>
      </Teleport>
    </div>
  </header>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useTheme } from '../composables/useTheme.js'
import { useI18n } from '../composables/useI18n.js'
import { useAuth } from '../composables/useAuth.js'

defineProps({ sessionExpiry: Number, formatTime: Function })
const emit = defineEmits(['toggleHistory', 'logout'])
const { theme, toggle: toggleTheme } = useTheme()
const { locale, t, toggleLocale } = useI18n()
const { getUser, changePassword } = useAuth()

const showMenu = ref(false)
const showChangePw = ref(false)
const pwLoading = ref(false)
const pwError = ref('')
const pwSuccess = ref('')
const pwForm = reactive({ oldPw: '', newPw: '', confirmPw: '' })

function openChangePw() {
  showMenu.value = false
  pwForm.oldPw = ''
  pwForm.newPw = ''
  pwForm.confirmPw = ''
  pwError.value = ''
  pwSuccess.value = ''
  showChangePw.value = true
}

async function doChangePw() {
  pwError.value = ''
  pwSuccess.value = ''
  if (pwForm.newPw !== pwForm.confirmPw) {
    pwError.value = 'New passwords do not match'
    return
  }
  pwLoading.value = true
  try {
    await changePassword(pwForm.oldPw, pwForm.newPw)
    pwSuccess.value = 'Password changed successfully'
    setTimeout(() => { showChangePw.value = false }, 1500)
  } catch (e) {
    pwError.value = e.message
  } finally {
    pwLoading.value = false
  }
}

function handleLogout() {
  showMenu.value = false
  emit('logout')
}
</script>

<style scoped>
.session-timer {
  font-size: 0.7rem; color: var(--text-muted);
  font-family: var(--font-mono);
  padding: 2px 8px; border: 1px solid var(--border);
  border-radius: 4px; margin-right: 4px;
  transition: color var(--transition), border-color var(--transition);
}
.session-timer.warning {
  color: var(--orange); border-color: var(--orange);
  animation: pulse 1s ease-in-out infinite;
}
</style>

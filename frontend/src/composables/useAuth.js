import { ref, onMounted, onBeforeUnmount } from 'vue'

const STORAGE_KEY = 'ai-pr-auth'
const APIKEY_KEY = 'ai-pr-apikey-secure'
const SESSION_DURATION = 24 * 60 * 60 * 1000  // 24h
const IDLE_TIMEOUT = 30 * 60 * 1000            // 30min inactivity → auto logout

const currentUser = ref(null)
const isLoggedIn = ref(false)
const isInitialized = ref(false)
const sessionExpiry = ref(0)
let idleTimer = null
let countdownTimer = null

// ---------- Crypto helpers ----------

async function sha256(message) {
  const encoder = new TextEncoder()
  const data = encoder.encode(message)
  const hash = await crypto.subtle.digest('SHA-256', data)
  return Array.from(new Uint8Array(hash)).map(b => b.toString(16).padStart(2, '0')).join('')
}

async function deriveKey(password, salt) {
  const encoder = new TextEncoder()
  const keyMaterial = await crypto.subtle.importKey(
    'raw', encoder.encode(password), 'PBKDF2', false, ['deriveBits', 'deriveKey']
  )
  return crypto.subtle.deriveKey(
    { name: 'PBKDF2', salt: encoder.encode(salt), iterations: 200000, hash: 'SHA-256' },
    keyMaterial, { name: 'AES-GCM', length: 256 }, false, ['encrypt', 'decrypt']
  )
}

async function encryptApiKey(plaintext, password) {
  const salt = crypto.randomUUID()
  const key = await deriveKey(password, salt)
  const iv = crypto.getRandomValues(new Uint8Array(12))
  const encoded = new TextEncoder().encode(plaintext)
  const ciphertext = await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, key, encoded)
  return JSON.stringify({
    salt, iv: Array.from(iv),
    data: Array.from(new Uint8Array(ciphertext)),
  })
}

async function decryptApiKey(encrypted, password) {
  try {
    const { salt, iv, data } = JSON.parse(encrypted)
    const key = await deriveKey(password, salt)
    const decrypted = await crypto.subtle.decrypt(
      { name: 'AES-GCM', iv: new Uint8Array(iv) },
      key, new Uint8Array(data)
    )
    return new TextDecoder().decode(decrypted)
  } catch {
    return null
  }
}

// ---------- Auth service ----------

function loadAuthData() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}')
  } catch { return {} }
}

function saveAuthData(data) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(data))
}

function generateAvatar(name) {
  const colors = ['#3b82f6', '#22c55e', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899', '#06b6d4']
  let hash = 0
  for (let i = 0; i < name.length; i++) {
    hash = name.charCodeAt(i) + ((hash << 5) - hash)
  }
  const idx = Math.abs(hash) % colors.length
  return { initial: name.charAt(0).toUpperCase(), color: colors[idx] }
}

function resetIdleTimer() {
  if (idleTimer) clearTimeout(idleTimer)
  if (!isLoggedIn.value) return
  idleTimer = setTimeout(() => {
    performLogout('Session expired due to inactivity')
  }, IDLE_TIMEOUT)
}

function startCountdown() {
  if (countdownTimer) clearInterval(countdownTimer)
  countdownTimer = setInterval(() => {
    sessionExpiry.value = Math.max(0, sessionExpiry.value - 1)
    if (sessionExpiry.value <= 0) {
      performLogout('Session expired')
    }
  }, 1000)
}

function performLogout(reason) {
  clearTimeout(idleTimer)
  clearInterval(countdownTimer)
  currentUser.value = null
  isLoggedIn.value = false
  sessionExpiry.value = 0
  const data = loadAuthData()
  data.activeSession = false
  saveAuthData(data)
}

export function useAuth() {
  // ---- Public API ----

  async function login(username, password) {
    const sanitizedUser = username.trim().slice(0, 30)
    if (!sanitizedUser || !password) throw new Error('Username and password required')
    if (password.length < 4) throw new Error('Password must be at least 4 characters')

    const data = loadAuthData()
    const pwHash = await sha256(password)

    if (data.users?.[sanitizedUser]) {
      if (data.users[sanitizedUser].password !== pwHash) {
        throw new Error('Password incorrect')
      }
    } else {
      data.users = data.users || {}
      data.users[sanitizedUser] = { password: pwHash, createdAt: Date.now() }
    }

    data.activeSession = true
    data.lastUser = sanitizedUser
    data.sessionStart = Date.now()
    saveAuthData(data)

    currentUser.value = {
      username: sanitizedUser,
      avatar: generateAvatar(sanitizedUser),
      role: 'developer',
    }
    isLoggedIn.value = true
    sessionExpiry.value = Math.floor(SESSION_DURATION / 1000)

    startCountdown()
    resetIdleTimer()

    // Try auto-load API key
    const savedKey = await getApiKey(password)
    return { user: currentUser.value, apiKey: savedKey }
  }

  async function register(username, password) {
    return login(username, password)
  }

  function logout() {
    performLogout()
  }

  async function saveApiKey(apiKey, password) {
    if (!apiKey || !currentUser.value || !isLoggedIn.value) return false
    try {
      const encrypted = await encryptApiKey(apiKey, password)
      localStorage.setItem(APIKEY_KEY + '-' + currentUser.value.username, encrypted)
      return true
    } catch { return false }
  }

  async function changePassword(oldPassword, newPassword) {
    if (!currentUser.value) throw new Error('Not logged in')
    if (!oldPassword || !newPassword) throw new Error('Both passwords required')
    if (newPassword.length < 4) throw new Error('New password must be at least 4 characters')
    if (oldPassword === newPassword) throw new Error('New password must be different')

    const data = loadAuthData()
    const username = currentUser.value.username
    const oldHash = await sha256(oldPassword)

    if (data.users?.[username]?.password !== oldHash) {
      throw new Error('Current password is incorrect')
    }

    const newHash = await sha256(newPassword)
    data.users[username].password = newHash
    saveAuthData(data)

    // Re-encrypt API key with new password
    const oldApiKey = await getApiKey(oldPassword)
    if (oldApiKey) {
      await saveApiKey(oldApiKey, newPassword)
    }
    // Remove old encrypted key
    localStorage.removeItem(APIKEY_KEY + '-' + username)

    return true
  }

  async function getApiKey(password) {
    if (!currentUser.value) return null
    try {
      const encrypted = localStorage.getItem(APIKEY_KEY + '-' + currentUser.value.username)
      if (!encrypted) return null
      return await decryptApiKey(encrypted, password)
    } catch { return null }
  }

  function getUser() { return currentUser.value }

  // ---- Auto-login on mount ----

  async function tryAutoLogin() {
    const data = loadAuthData()
    if (!data.activeSession || !data.lastUser) {
      isInitialized.value = true
      return false
    }

    const sessionAge = Date.now() - (data.sessionStart || 0)
    if (sessionAge > SESSION_DURATION) {
      performLogout()
      isInitialized.value = true
      return false
    }

    // Note: can't verify password hash without the password
    // Auto-restore user identity but require password for API key decryption
    currentUser.value = {
      username: data.lastUser,
      avatar: generateAvatar(data.lastUser),
      role: 'developer',
    }
    isLoggedIn.value = true
    sessionExpiry.value = Math.floor((SESSION_DURATION - sessionAge) / 1000)
    startCountdown()
    resetIdleTimer()
    isInitialized.value = true
    return true
  }

  onMounted(() => {
    tryAutoLogin()
    document.addEventListener('click', resetIdleTimer)
    document.addEventListener('keydown', resetIdleTimer)
  })

  onBeforeUnmount(() => {
    clearTimeout(idleTimer)
    clearInterval(countdownTimer)
    document.removeEventListener('click', resetIdleTimer)
    document.removeEventListener('keydown', resetIdleTimer)
  })

  function formatTime(seconds) {
    const h = Math.floor(seconds / 3600)
    const m = Math.floor((seconds % 3600) / 60)
    const s = seconds % 60
    if (h > 0) return `${h}h ${m}m`
    return `${m}m ${s}s`
  }

  return {
    currentUser, isLoggedIn, isInitialized, sessionExpiry,
    login, register, logout, saveApiKey, getApiKey, changePassword, getUser, formatTime,
  }
}

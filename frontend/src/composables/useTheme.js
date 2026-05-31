import { ref, watchEffect } from 'vue'

const STORAGE_KEY = 'ai-pr-theme'

const theme = ref(localStorage.getItem(STORAGE_KEY) || 'dark')

function applyTheme(val) {
  document.documentElement.setAttribute('data-theme', val)
  localStorage.setItem(STORAGE_KEY, val)
}

watchEffect(() => applyTheme(theme.value))

export function useTheme() {
  function toggle() {
    theme.value = theme.value === 'dark' ? 'light' : 'dark'
  }
  function set(val) {
    theme.value = val
  }
  return { theme, toggle, set }
}

import { ref, computed } from 'vue'
import zhCN from './useI18n-zh.js'
import en from './useI18n-en.js'

const LOCALES = { 'zh-CN': zhCN, en }
const STORAGE_KEY = 'ai-pr-lang'

const locale = ref(localStorage.getItem(STORAGE_KEY) || 'zh-CN')
const messages = ref(LOCALES[locale.value])

function t(key) {
  const keys = key.split('.')
  let val = messages.value
  for (const k of keys) {
    val = val?.[k]
    if (val === undefined) return key
  }
  return val
}

function setLocale(lang) {
  locale.value = lang
  messages.value = LOCALES[lang]
  localStorage.setItem(STORAGE_KEY, lang)
}

function toggleLocale() {
  setLocale(locale.value === 'zh-CN' ? 'en' : 'zh-CN')
}

export function useI18n() {
  return { locale, t, setLocale, toggleLocale }
}

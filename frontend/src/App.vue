<template>
  <div>
    <header class="header">
      <h1><span>◆</span> AI PR Review</h1>
      <p>Intelligent code review powered by AI. Paste a GitHub PR URL to get started.</p>
    </header>

    <div class="layout">
      <aside class="sidebar">
        <ReviewForm @start="handleStart" :analyzing="analyzing" />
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
          @cancel="handleCancel"
          @reset="handleReset"
        />
      </main>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useReview } from './composables/useReview.js'
import ReviewForm from './components/ReviewForm.vue'
import ResultPanel from './components/ResultPanel.vue'

const {
  analyzing, progress, prInfo, issues, summary,
  overall, completed, stats, error, errorTrace,
  start, reset, cancel,
} = useReview()

function handleStart(payload) { start(payload) }
function handleCancel() { cancel() }
function handleReset() { reset() }
</script>

const duration = 25 * 60 * 1000
const storageKey = 'pixel-pink.focus-timer'
const display = document.getElementById('focus-time')
const status = document.getElementById('focus-status')
const toggle = document.getElementById('focus-toggle')
const reset = document.getElementById('focus-reset')
const card = display.closest('section')
let timer = { remaining: duration, endAt: null }
let interval

function readTimer() {
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey))
    if (saved && Number.isFinite(saved.remaining) && saved.remaining >= 0 && saved.remaining <= duration &&
        (saved.endAt === null || (Number.isFinite(saved.endAt) && saved.endAt > 0))) {
      return saved
    }
  } catch {
    // The timer is still usable for the current page.
  }
  return { remaining: duration, endAt: null }
}

function save(next) {
  timer = next
  try {
    localStorage.setItem(storageKey, JSON.stringify(timer))
  } catch {
    // Keep running in memory if storage is blocked.
  }
}

function remainingTime() {
  return timer.endAt === null ? timer.remaining : Math.max(0, Math.min(duration, timer.endAt - Date.now()))
}

function render() {
  const remaining = remainingTime()
  if (timer.endAt !== null && remaining === 0) save({ remaining: 0, endAt: null })
  const running = timer.endAt !== null
  const seconds = Math.ceil(remaining / 1000)
  display.textContent = String(Math.floor(seconds / 60)).padStart(2, '0') + ':' + String(seconds % 60).padStart(2, '0')
  const label = running ? 'Duraklat' : remaining > 0 && remaining < duration ? 'Sürdür' : 'Başlat'
  toggle.lastElementChild.textContent = label
  toggle.firstElementChild.className = 'icon i-' + (running ? 'pause' : 'play')
  reset.disabled = !running && remaining === duration
  card.dataset.running = String(running)
  const message = remaining === 0 ? 'Odak süresi tamamlandı.' : ''
  if (status.textContent !== message) status.textContent = message
  if (running && interval === undefined) interval = setInterval(render, 250)
  if (!running && interval !== undefined) {
    clearInterval(interval)
    interval = undefined
  }
}

toggle.addEventListener('click', () => {
  const remaining = remainingTime()
  save(timer.endAt === null
    ? { remaining: remaining || duration, endAt: Date.now() + (remaining || duration) }
    : { remaining, endAt: null })
  render()
})
reset.addEventListener('click', () => {
  save({ remaining: duration, endAt: null })
  render()
  toggle.focus()
})
window.addEventListener('storage', (event) => {
  if (event.key !== storageKey) return
  timer = readTimer()
  render()
})
document.addEventListener('visibilitychange', render)

timer = readTimer()
render()

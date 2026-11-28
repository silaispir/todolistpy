const motion = document.getElementById('motion-toggle')
const mascot = document.getElementById('mascot')
const sceneConfetti = document.getElementById('scene-confetti')
const toast = document.getElementById('completion-toast')
const systemMotion = matchMedia('(prefers-reduced-motion: reduce)')
const setting = 'pixel-pink.motion'
let paused = false
let reset

try {
  paused = localStorage.getItem(setting) === 'paused'
} catch {
  // The current page can still honor the preference when storage is blocked.
}

function renderMotion() {
  const reduced = paused || systemMotion.matches
  document.documentElement.dataset.motion = reduced ? 'paused' : 'playing'
  motion.setAttribute('aria-pressed', String(reduced))
  motion.title = systemMotion.matches ? 'Sistem ayarıyla animasyonlar kapalı' :
    paused ? 'Animasyonları sürdür' : 'Animasyonları durdur'
  motion.firstElementChild.className = 'icon i-' + (reduced ? 'play' : 'pause')
  motion.disabled = systemMotion.matches
}

motion.addEventListener('click', () => {
  paused = !paused
  try {
    localStorage.setItem(setting, paused ? 'paused' : 'playing')
  } catch {
    // Keep the choice for this page.
  }
  renderMotion()
})
systemMotion.addEventListener('change', renderMotion)
renderMotion()

export function celebrateCompletion() {
  clearTimeout(reset)
  const particles = Array.from({ length: 12 }, (_, index) => {
    const particle = document.createElement('span')
    const angle = index * Math.PI / 6
    const radius = index % 2 ? 108 : 75
    particle.style.setProperty('--x', Math.round(Math.cos(angle) * radius) + 'px')
    particle.style.setProperty('--y', Math.round(Math.sin(angle) * radius) + 'px')
    return particle
  })
  sceneConfetti.replaceChildren(...particles)
  mascot.classList.remove('celebrating')
  // Restart the jump if another task finishes while the last effect is playing.
  void mascot.offsetWidth
  mascot.classList.add('celebrating')
  toast.hidden = false
  reset = setTimeout(() => {
    mascot.classList.remove('celebrating')
    sceneConfetti.replaceChildren()
    toast.hidden = true
  }, 2600)
}

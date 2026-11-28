import '@fontsource-variable/space-grotesk'
import '@fontsource/press-start-2p/latin-400.css'
import '@fontsource/press-start-2p/latin-ext-400.css'
import './style.css'
import { categories } from '../shared/categories.js'
import { priorities } from '../shared/priorities.js'
import { celebrateCompletion } from './feedback.js'
import './focus-timer.js'

const get = (id) => document.getElementById(id)
const addForm = get('add-form')
const newTitle = get('new-title')
const newCategory = get('new-category')
const newPriority = get('new-priority')
const newDue = get('new-due')
const taskList = get('tasks')
const categoryList = get('category-list')
const dialog = get('task-dialog')
const dialogForm = get('dialog-form')
const editTitle = get('edit-title')
const editCategory = get('edit-category')
const editPriority = get('edit-priority')
const editDue = get('edit-due')
const search = get('task-search')
const sort = get('task-sort')
const dialogConfirm = get('dialog-confirm')
const selectCategory = new Map(categories.map((category) => [category.key, category]))
const priorityByKey = new Map(priorities.map((priority) => [priority.key, priority]))
const state = { tasks: [], category: 'all', status: 'all', query: '', sort: 'recent', ready: false, busy: false, error: '' }
let dialogAction
let addAttempt

const today = get('today')
const localDay = new Intl.DateTimeFormat('sv-SE', { timeZone: 'Europe/Istanbul' })
const longDate = new Intl.DateTimeFormat('tr-TR', {
  timeZone: 'Europe/Istanbul', day: 'numeric', month: 'long', weekday: 'long',
})
const dueDateLabel = new Intl.DateTimeFormat('tr-TR', {
  timeZone: 'UTC', day: 'numeric', month: 'short',
})
const fullDueDate = new Intl.DateTimeFormat('tr-TR', { dateStyle: 'long', timeZone: 'UTC' })

function updateDay() {
  const now = new Date()
  const day = localDay.format(now)
  if (today.dateTime === day) return
  today.dateTime = day
  today.textContent = longDate.format(now)
  renderTasks()
}

for (const { key, label } of categories) {
  newCategory.add(new Option(label, key))
  editCategory.add(new Option(label, key))
}
for (const { key, label } of priorities) {
  newPriority.add(new Option(label, key))
  editPriority.add(new Option(label, key))
}

function element(tag, className, text) {
  const node = document.createElement(tag)
  if (className) node.className = className
  if (text !== undefined) node.textContent = text
  return node
}

function icon(name) {
  const node = element('span', 'icon i-' + name)
  node.setAttribute('aria-hidden', 'true')
  return node
}

function taskButton(symbol, label, action) {
  const button = element('button', 'icon-button')
  button.type = 'button'
  button.setAttribute('aria-label', label)
  button.title = label
  button.dataset.action = action
  button.disabled = state.busy
  button.append(icon(symbol))
  return button
}

function renderCategories() {
  const filters = [{ key: 'all', label: 'Tüm görevler', icon: 'grid' }, ...categories]
  categoryList.replaceChildren(...filters.map(({ key, label, icon: symbol }) => {
    const button = element('button', 'category-button c-' + key)
    button.type = 'button'
    button.dataset.category = key
    button.setAttribute('aria-pressed', String(state.category === key))
    const count = key === 'all' ? state.tasks.length : state.tasks.filter((task) => task.category === key).length
    button.append(icon(symbol), element('span', 'category-name', label), element('span', 'category-count', state.ready ? count : '—'))
    return button
  }))
}

function renderProgress() {
  const total = state.tasks.length
  const done = state.tasks.filter((task) => task.completed).length
  const percent = total ? Math.round(done * 100 / total) : 0
  get('progress-percent').textContent = state.ready ? '%' + percent : '—'
  get('progress-summary').textContent = state.ready
    ? total ? total + ' görevden ' + done + ' tanesi tamamlandı' : 'Henüz görev yok'
    : state.error ? 'Özet yüklenemedi' : 'Görevler yükleniyor'
  const meter = get('progress-meter')
  meter.setAttribute('aria-valuenow', percent)
  Array.from(meter.children).forEach((segment, index) => {
    segment.style.setProperty('--fill', Math.min(100, Math.max(0, (percent - index * 10) * 10)) + '%')
  })
  get('total-label').textContent = total + ' görev'
  get('total-label').hidden = !state.ready
  get('open-count').textContent = state.ready ? total - done : '—'
  get('done-count').textContent = state.ready ? done : '—'
}

function taskDetails(task) {
  const category = selectCategory.get(task.category)
  const details = element('div', 'task-meta')
  details.append(element('span', 'task-category c-' + category.key, category.label))
  const priority = priorityByKey.get(task.priority)
  if (priority && priority.key !== 'normal') {
    const badge = element('span', 'task-priority p-' + priority.key)
    badge.title = priority.label + ' öncelik'
    badge.append(icon('flag'), element('span', '', priority.label))
    details.append(badge)
  }
  if (task.dueDate) {
    const date = new Date(task.dueDate + 'T00:00:00Z')
    const tag = element('time', 'task-due')
    tag.dateTime = task.dueDate
    const isToday = !task.completed && task.dueDate === today.dateTime
    const isOverdue = !task.completed && task.dueDate < today.dateTime
    tag.classList.toggle('due-today', isToday)
    tag.classList.toggle('due-late', isOverdue)
    tag.title = (isOverdue ? 'Gecikti · ' : '') + fullDueDate.format(date)
    tag.append(
      icon('calendar'),
      element('span', '', isToday ? 'Bugün' : dueDateLabel.format(date)),
      ...(isOverdue ? [element('span', 'sr-only', ' (gecikti)')] : []),
    )
    details.append(tag)
  }
  return details
}

function taskGroup(title, tasks) {
  const section = element('section', 'task-group')
  const heading = element('h3', 'group-title', title)
  heading.append(element('span', 'group-count', tasks.length))
  const list = element('ul', 'task-list')
  for (const task of tasks) {
    const row = element('li', 'task-row' + (task.completed ? ' is-complete' : ''))
    row.dataset.id = task.id
    const toggle = taskButton('check', task.title + ' görevini ' + (task.completed ? 'yeniden aç' : 'tamamla'), 'toggle')
    toggle.classList.add('task-toggle')
    toggle.setAttribute('aria-pressed', String(task.completed))
    const actions = element('div', 'task-actions')
    actions.append(
      taskButton('edit', task.title + ' görevini düzenle', 'edit'),
      taskButton('trash', task.title + ' görevini sil', 'remove'),
    )
    const info = element('div', 'task-info')
    info.append(element('span', 'task-title', task.title), taskDetails(task))
    row.append(toggle, info, actions)
    list.append(row)
  }
  section.append(heading, list)
  return section
}

function matchesStatus(task, status) {
  switch (status) {
    case 'completed': return task.completed
    case 'active': return !task.completed
    case 'today': return !task.completed && task.dueDate === today.dateTime
    case 'overdue': return !task.completed && Boolean(task.dueDate) && task.dueDate < today.dateTime
    default: return true
  }
}

function sortedTasks(tasks) {
  if (state.sort === 'due') {
    return tasks.sort((a, b) => (a.dueDate || '9999-99-99').localeCompare(b.dueDate || '9999-99-99'))
  }
  if (state.sort === 'priority') {
    const rank = (task) => priorityByKey.get(task.priority)?.rank ?? 1
    return tasks.sort((a, b) => rank(a) - rank(b))
  }
  return tasks
}

function renderTasks() {
  const tasks = sortedTasks(state.tasks.filter((task) =>
    (state.category === 'all' || task.category === state.category) &&
    matchesStatus(task, state.status) &&
    task.title.toLocaleLowerCase('tr-TR').includes(state.query),
  ))
  const active = tasks.filter((task) => !task.completed)
  const completed = tasks.filter((task) => task.completed)
  const groups = []
  if (active.length) groups.push(taskGroup('Açık görevler', active))
  if (completed.length) groups.push(taskGroup('Tamamlananlar', completed))
  if (!groups.length) {
    const empty = element('div', 'empty')
    const message = state.ready
      ? state.tasks.length ? 'Bu görünüme uyan görev yok.' : 'İlk görevini ekle.'
      : state.error ? 'Görevler gösterilemiyor.' : 'Görevler yükleniyor…'
    empty.append(icon('sparkle'), element('p', '', message))
    groups.push(empty)
  }
  taskList.replaceChildren(...groups)
}

function renderControls() {
  for (const control of addForm.elements) control.disabled = state.busy || !state.ready
  get('jump-to-add').disabled = state.busy || !state.ready
  addForm.closest('section').setAttribute('aria-busy', String(state.busy))
  for (const button of taskList.querySelectorAll('button')) button.disabled = state.busy
  get('retry').disabled = state.busy
  get('retry').hidden = !state.error || state.ready
  get('error').hidden = !state.error
  get('error-text').textContent = state.error
  get('panel-footer').hidden = !state.ready
  get('save-state').hidden = Boolean(state.error)
  get('clear-examples').disabled = state.busy
  get('clear-examples').hidden = !state.tasks.some((task) => task.example)
}

function render() {
  renderCategories()
  renderProgress()
  renderTasks()
  renderControls()
}

async function request(method = 'GET', data, params = '') {
  const response = await fetch('/api/tasks' + params, {
    method,
    headers: data ? { 'Content-Type': 'application/json' } : undefined,
    body: data ? JSON.stringify(data) : undefined,
  })
  const result = await response.json().catch(() => ({}))
  if (!response.ok || !Array.isArray(result.tasks)) {
    throw new Error(result.error || 'Görevlere ulaşılamadı. Lütfen tekrar dene.')
  }
  return result.tasks
}

async function update(method, data, params, message, dialogError) {
  if (state.busy) return false
  state.busy = true
  state.error = ''
  renderControls()
  try {
    state.tasks = await request(method, data, params)
    state.ready = true
    if (message) get('announcement').textContent = message
    return true
  } catch (error) {
    const detail = error instanceof TypeError ? 'Bağlantı kurulamadı. Lütfen tekrar dene.' : error.message
    if (dialogError) {
      dialogError.textContent = detail
      dialogError.hidden = false
    } else {
      state.error = detail
    }
    return false
  } finally {
    state.busy = false
    render()
  }
}

get('retry').addEventListener('click', () => update())
get('jump-to-add').addEventListener('click', () => newTitle.focus())
search.addEventListener('input', () => {
  state.query = search.value.trim().toLocaleLowerCase('tr-TR')
  renderTasks()
})
sort.addEventListener('change', () => {
  state.sort = sort.value
  renderTasks()
})

addForm.addEventListener('submit', async (event) => {
  event.preventDefault()
  const title = newTitle.value.trim()
  const category = newCategory.value
  const priority = newPriority.value
  const dueDate = newDue.value || null
  if (!title) {
    newTitle.setCustomValidity('Bir görev adı yaz.')
    newTitle.reportValidity()
    return
  }
  if (!addAttempt || addAttempt.title !== title || addAttempt.category !== category ||
      addAttempt.priority !== priority || addAttempt.dueDate !== dueDate) {
    addAttempt = { id: crypto.randomUUID(), title, category, priority, dueDate }
  }
  if (await update('POST', addAttempt, '', 'Görev eklendi.')) {
    addAttempt = undefined
    newTitle.value = ''
    newPriority.value = 'normal'
    newDue.value = ''
    get('composer-details').open = false
    state.query = ''
    search.value = ''
    if (state.category !== 'all' && state.category !== category) {
      state.category = category
      renderCategories()
    }
    setStatus(matchesStatus({ completed: false, dueDate }, state.status) ? state.status : 'active')
  }
  newTitle.focus()
})
newTitle.addEventListener('input', () => newTitle.setCustomValidity(''))
editTitle.addEventListener('input', () => editTitle.setCustomValidity(''))

categoryList.addEventListener('click', (event) => {
  const button = event.target.closest('[data-category]')
  if (!button) return
  state.category = button.dataset.category
  if (state.category !== 'all') newCategory.value = state.category
  renderCategories()
  renderTasks()
  categoryList.querySelector('[aria-pressed="true"]').focus()
})

function setStatus(status) {
  state.status = status
  for (const button of get('filters').children) {
    button.setAttribute('aria-pressed', String(button.dataset.status === status))
  }
  renderTasks()
}
get('filters').addEventListener('click', (event) => {
  const button = event.target.closest('[data-status]')
  if (button) setStatus(button.dataset.status)
})

function focusTask(id, action) {
  const match = id && taskList.querySelector('[data-id="' + id + '"] [data-action="' + action + '"]')
  const target = match || get('filters').querySelector('[aria-pressed="true"]')
  target.focus()
}

function showDialog(action, task) {
  dialogAction = { action, task }
  const editing = action === 'edit'
  const removing = action === 'remove'
  const description = get('dialog-description')
  get('dialog-title').textContent = editing ? 'Görevi düzenle' : removing ? 'Görevi sil' : 'Örnekleri temizle'
  dialogConfirm.textContent = editing ? 'Kaydet' : removing ? 'Sil' : 'Temizle'
  get('edit-fields').hidden = !editing
  editTitle.disabled = !editing
  editCategory.disabled = !editing
  editPriority.disabled = !editing
  editDue.disabled = !editing
  editTitle.setCustomValidity('')
  editTitle.value = task?.title || ''
  editCategory.value = task?.category || categories[0].key
  editPriority.value = task?.priority || 'normal'
  editDue.value = task?.dueDate || ''
  description.textContent = removing ? '“' + task.title + '” panodan silinecek.' : 'Başlangıç örnekleri bu panodan silinecek.'
  description.hidden = editing
  get('dialog-error').hidden = true
  dialog.showModal()
  if (editing) {
    editTitle.focus()
    editTitle.select()
  } else {
    get('dialog-cancel').focus()
  }
}

taskList.addEventListener('click', async (event) => {
  const button = event.target.closest('[data-action]')
  if (!button || state.busy) return
  const task = state.tasks.find(({ id }) => id === button.closest('[data-id]').dataset.id)
  if (!task) return
  if (button.dataset.action === 'toggle') {
    const completed = !task.completed
    const saved = await update('PATCH', { id: task.id, completed }, '', completed ? 'Görev tamamlandı.' : 'Görev yeniden açıldı.')
    if (saved && completed) celebrateCompletion()
    focusTask(task.id, 'toggle')
  } else {
    showDialog(button.dataset.action, task)
  }
})

get('clear-examples').addEventListener('click', () => showDialog('examples'))
for (const id of ['dialog-close', 'dialog-cancel']) {
  get(id).addEventListener('click', () => { if (!state.busy) dialog.close() })
}
dialog.addEventListener('cancel', (event) => { if (state.busy) event.preventDefault() })
dialogForm.addEventListener('submit', async (event) => {
  event.preventDefault()
  if (state.busy) return
  const { action, task } = dialogAction
  const title = editTitle.value.trim()
  if (action === 'edit' && !title) {
    editTitle.setCustomValidity('Bir görev adı yaz.')
    editTitle.reportValidity()
    return
  }
  const error = get('dialog-error')
  error.hidden = true
  for (const button of dialogForm.querySelectorAll('button')) button.disabled = true
  const success = action === 'edit'
    ? await update('PATCH', {
      id: task.id, title, category: editCategory.value, priority: editPriority.value, dueDate: editDue.value || null,
    }, '', 'Görev güncellendi.', error)
    : await update('DELETE', undefined, task ? '?id=' + task.id : '?examples=1', task ? 'Görev silindi.' : 'Örnek görevler temizlendi.', error)
  for (const button of dialogForm.querySelectorAll('button')) button.disabled = false
  if (success) {
    dialog.close()
    focusTask(action === 'edit' ? task.id : null, 'edit')
  } else {
    dialogConfirm.focus()
  }
})

updateDay()
setInterval(updateDay, 60_000)
document.addEventListener('visibilitychange', updateDay)
render()
void update()

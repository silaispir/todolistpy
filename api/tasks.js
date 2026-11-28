import { randomBytes } from 'node:crypto'
import { addExamples, addTask, changeTask, listTasks, ownerKey, removeTask } from '../server/database.js'
import { categories } from '../shared/categories.js'
import { priorities } from '../shared/priorities.js'

const cookieName = 'pixel_pink_board'
const taskIdPattern = /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i
const categoryKeys = new Set(categories.map(({ key }) => key))
const priorityKeys = new Set(priorities.map(({ key }) => key))
const methods = ['GET', 'POST', 'PATCH', 'DELETE']

function validDueDate(value) {
  if (value === null) return true
  if (typeof value !== 'string' || !/^(?!0000)\d{4}-\d{2}-\d{2}$/.test(value)) return false
  const date = new Date(value + 'T00:00:00Z')
  return Number.isFinite(date.getTime()) && date.toISOString().slice(0, 10) === value
}

function send(response, status, payload) {
  response.statusCode = status
  response.setHeader('Content-Type', 'application/json; charset=utf-8')
  response.end(JSON.stringify(payload))
}

async function requestBody(request) {
  if (request.body !== undefined && request.body !== null) {
    return typeof request.body === 'string' ? JSON.parse(request.body) : request.body
  }
  const chunks = []
  let size = 0
  for await (const chunk of request) {
    size += chunk.length
    if (size > 4096) throw new Error('İstek gövdesi çok büyük.')
    chunks.push(chunk)
  }
  return JSON.parse(Buffer.concat(chunks).toString('utf8'))
}

function sessionToken(request) {
  return request.headers.cookie?.split(';').map((cookie) => cookie.trim())
    .find((cookie) => cookie.startsWith(cookieName + '='))?.slice(cookieName.length + 1)
}

function sameOrigin(request) {
  if (request.headers['sec-fetch-site'] === 'cross-site') return false
  const origin = request.headers.origin
  if (!origin) return true
  const protocol = process.env.VERCEL || request.socket?.encrypted ? 'https:' : 'http:'
  return origin === protocol + '//' + request.headers.host
}

export default async function handler(request, response) {
  response.setHeader('Cache-Control', 'private, no-store')
  response.setHeader('Vary', 'Cookie')
  response.setHeader('X-Content-Type-Options', 'nosniff')
  const { method } = request
  if (!methods.includes(method)) {
    response.setHeader('Allow', methods.join(', '))
    return send(response, 405, { error: 'Bu işlem desteklenmiyor.' })
  }
  if (!sameOrigin(request)) return send(response, 403, { error: 'Bu isteğe izin verilmiyor.' })

  let token = sessionToken(request)
  const newBoard = !token || !/^[a-f0-9]{64}$/.test(token)
  if (newBoard && method !== 'GET') {
    return send(response, 401, { error: 'Panoyu yenileyip tekrar dene.' })
  }
  if (newBoard) token = randomBytes(32).toString('hex')
  const owner = ownerKey(token)

  try {
    if (method === 'GET') {
      if (newBoard) await addExamples(owner)
      const tasks = await listTasks(owner)
      if (newBoard) {
        const secure = process.env.VERCEL || request.socket?.encrypted ? '; Secure' : ''
        response.setHeader('Set-Cookie', cookieName + '=' + token + '; Path=/; Max-Age=31536000; HttpOnly; SameSite=Lax' + secure)
      }
      return send(response, 200, { tasks })
    }

    if (method === 'DELETE') {
      const params = new URL(request.url, 'http://localhost').searchParams
      const id = params.get('id')
      if (params.get('examples') === '1' && !id) {
        await removeTask(owner)
      } else if (!taskIdPattern.test(id ?? '')) {
        return send(response, 400, { error: 'Görev kimliği geçersiz.' })
      } else if (!await removeTask(owner, id)) {
        return send(response, 404, { error: 'Görev bulunamadı.' })
      }
      return send(response, 200, { tasks: await listTasks(owner) })
    }

    let body
    try {
      body = await requestBody(request)
    } catch {
      return send(response, 400, { error: 'İstek okunamadı.' })
    }
    if (!body || typeof body.id !== 'string' || !taskIdPattern.test(body.id)) {
      return send(response, 400, { error: 'Görev kimliği geçersiz.' })
    }

    let changes
    if (method === 'PATCH' && body.title === undefined && typeof body.completed === 'boolean') {
      changes = { completed: body.completed }
    } else {
      const title = typeof body.title === 'string' ? body.title.trim() : ''
      if (!title || title.length > 120 || !categoryKeys.has(body.category)) {
        return send(response, 400, { error: 'Görev adını ve kategorisini kontrol et.' })
      }
      if (body.priority !== undefined && !priorityKeys.has(body.priority)) {
        return send(response, 400, { error: 'Geçerli bir öncelik seç.' })
      }
      if (body.dueDate !== undefined && !validDueDate(body.dueDate)) {
        return send(response, 400, { error: 'Geçerli bir son tarih seç.' })
      }
      changes = { title, category: body.category, priority: body.priority, dueDate: body.dueDate }
    }

    if (method === 'POST') {
      await addTask(owner, { id: body.id, ...changes })
    } else if (!await changeTask(owner, body.id, changes)) {
      return send(response, 404, { error: 'Görev bulunamadı.' })
    }
    return send(response, method === 'POST' ? 201 : 200, { tasks: await listTasks(owner) })
  } catch (error) {
    console.error(error)
    return send(response, 503, { error: 'Görevler kaydedilemedi veya yüklenemedi. Lütfen tekrar dene.' })
  }
}

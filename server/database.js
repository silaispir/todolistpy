import { createHash, randomUUID } from 'node:crypto'
import { mkdir } from 'node:fs/promises'
import { resolve } from 'node:path'
import { pathToFileURL } from 'node:url'

let connection

async function connect() {
  const { TURSO_DATABASE_URL: url, TURSO_AUTH_TOKEN: authToken, VERCEL } = process.env
  if (url || authToken || VERCEL) {
    if (!url || !authToken) throw new Error('Turso bağlantı ayarları eksik.')
    const { createClient } = await import('@libsql/client/web')
    return createClient({ url, authToken })
  }

  const directory = resolve('.data')
  await mkdir(directory, { recursive: true })
  const { createClient } = await import('@libsql/client')
  return createClient({ url: pathToFileURL(resolve(directory, 'pixel-pink.sqlite')).href })
}

async function taskColumns(client) {
  const { rows } = await client.execute('PRAGMA table_info(tasks)')
  return new Set(rows.map(({ name }) => name))
}

async function migrateTasks(client) {
  await client.execute(
    'CREATE TABLE IF NOT EXISTS tasks (' +
    'owner TEXT NOT NULL, id TEXT NOT NULL, title TEXT NOT NULL, category TEXT NOT NULL, ' +
    'completed INTEGER NOT NULL DEFAULT 0, example INTEGER NOT NULL DEFAULT 0, ' +
    'created_at INTEGER NOT NULL, priority TEXT NOT NULL DEFAULT \'normal\', due_date TEXT, PRIMARY KEY (owner, id))',
  )
  const columns = await taskColumns(client)
  for (const [name, definition] of [['priority', "TEXT NOT NULL DEFAULT 'normal'"], ['due_date', 'TEXT']]) {
    if (columns.has(name)) continue
    try {
      await client.execute('ALTER TABLE tasks ADD COLUMN ' + name + ' ' + definition)
    } catch (error) {
      // Another cold function can apply the same migration between the read and the ALTER.
      if (!(await taskColumns(client)).has(name)) throw error
    }
  }
}

async function database() {
  if (!connection) {
    connection = (async () => {
      const client = await connect()
      try {
        await migrateTasks(client)
        return client
      } catch (error) {
        client.close()
        throw error
      }
    })().catch((error) => {
      connection = undefined
      throw error
    })
  }
  return connection
}

export function ownerKey(token) {
  return createHash('sha256').update(token).digest('hex')
}

const exampleTasks = [
  { title: 'Haftalık çalışma planını hazırla', category: 'okul', priority: 'high', dueInDays: 0 },
  { title: 'Yeni proje fikirlerini not al', category: 'proje', dueInDays: 2 },
  { title: '20 dakika kitap oku', category: 'kisisel', priority: 'low' },
  { title: 'Masaüstünü düzenle', category: 'kisisel', completed: true },
  { title: 'Ders notlarını gözden geçir', category: 'okul', completed: true },
]
const istanbulDay = new Intl.DateTimeFormat('sv-SE', { timeZone: 'Europe/Istanbul' })

export async function addExamples(owner) {
  const client = await database()
  const now = Date.now()
  await client.batch(exampleTasks.map(({ title, category, completed = false, priority = 'normal', dueInDays }, index) => ({
    sql: 'INSERT INTO tasks (owner, id, title, category, completed, example, created_at, priority, due_date) ' +
      'VALUES (?, ?, ?, ?, ?, 1, ?, ?, ?)',
    args: [
      owner, randomUUID(), title, category, Number(completed), now - index, priority,
      dueInDays === undefined ? null : istanbulDay.format(now + dueInDays * 86_400_000),
    ],
  })), 'write')
}

export async function listTasks(owner) {
  const client = await database()
  const result = await client.execute({
    sql: 'SELECT id, title, category, completed, example, priority, due_date FROM tasks WHERE owner = ? ORDER BY created_at DESC, id DESC',
    args: [owner],
  })
  return result.rows.map(({ id, title, category, completed, example, priority, due_date }) => ({
    id, title, category, completed: Boolean(completed), example: Boolean(example), priority, dueDate: due_date,
  }))
}

export async function addTask(owner, { id, title, category, priority = 'normal', dueDate = null }) {
  const client = await database()
  await client.execute({
    sql: 'INSERT INTO tasks (owner, id, title, category, created_at, priority, due_date) VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT (owner, id) DO NOTHING',
    args: [owner, id, title, category, Date.now(), priority, dueDate],
  })
}

export async function changeTask(owner, id, { title, category, completed, priority, dueDate }) {
  const client = await database()
  const changes = title === undefined
    ? { sql: 'UPDATE tasks SET completed = ? WHERE owner = ? AND id = ?', args: [Number(completed), owner, id] }
    : {
      sql: 'UPDATE tasks SET title = ?, category = ?, priority = COALESCE(?, priority), ' +
        'due_date = CASE WHEN ? THEN ? ELSE due_date END, example = 0 WHERE owner = ? AND id = ?',
      args: [title, category, priority ?? null, Number(dueDate !== undefined), dueDate ?? null, owner, id],
    }
  return (await client.execute(changes)).rowsAffected > 0
}

export async function removeTask(owner, id) {
  const client = await database()
  const result = await client.execute(id
    ? { sql: 'DELETE FROM tasks WHERE owner = ? AND id = ?', args: [owner, id] }
    : { sql: 'DELETE FROM tasks WHERE owner = ? AND example = 1', args: [owner] })
  return result.rowsAffected > 0
}

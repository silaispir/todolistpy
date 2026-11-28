import { createServer } from 'node:http'
import { createServer as createViteServer } from 'vite'
import tasks from '../api/tasks.js'

const port = Number(process.env.PORT || 5173)
const host = '127.0.0.1'
const server = createServer()
const vite = await createViteServer({
  server: { middlewareMode: true, hmr: { server } },
  appType: 'spa',
})

server.on('request', (request, response) => {
  const { pathname } = new URL(request.url, 'http://localhost')
  if (pathname === '/api/tasks') return void tasks(request, response)
  vite.middlewares(request, response)
})

server.listen(port, host, () => console.log('Pixel Pink: http://' + host + ':' + port))

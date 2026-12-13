// Loopback-only verification TLS terminator; never part of the production image.
import { readFileSync } from 'node:fs'
import { createServer } from 'node:https'
import { request } from 'node:http'

const server = createServer({
  key: readFileSync('.verification/phase7-tls.key'),
  cert: readFileSync('.verification/phase7-tls.crt'),
}, (incoming, outgoing) => {
  const upstream = request({
    hostname: '127.0.0.1', port: 18000,
    path: incoming.url, method: incoming.method,
    headers: { ...incoming.headers, 'x-forwarded-proto': 'https' },
  }, response => {
    outgoing.writeHead(response.statusCode, response.headers)
    response.pipe(outgoing)
  })
  upstream.on('error', () => { outgoing.writeHead(502); outgoing.end('Local upstream unavailable') })
  incoming.pipe(upstream)
})
server.listen(18443, 'localhost', () => console.log('Local verification HTTPS proxy ready'))
process.on('SIGINT', () => server.close(() => process.exit(0)))

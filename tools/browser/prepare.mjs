import { randomBytes } from 'node:crypto'
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { resolve } from 'node:path'

const root = resolve(import.meta.dirname, '../..')
mkdirSync(resolve(root, '.verification'), { recursive: true })
const path = resolve(root, '.verification/phase5-browser-credentials.json')
const credentials = existsSync(path) ? JSON.parse(readFileSync(path, 'utf8')) : {
  adminEmail: 'curator-phase5@example.com', adminPassword: randomBytes(24).toString('hex'),
  customerEmail: 'asha-phase5@example.com', customerPassword: randomBytes(24).toString('hex'),
}
if (!existsSync(path)) writeFileSync(path, JSON.stringify(credentials))
const provision = spawnSync('docker', ['compose', 'run', '--rm', '--no-deps', '--env', 'EVENTLY_ADMIN_NAME', '--env', 'EVENTLY_ADMIN_EMAIL', '--env', 'EVENTLY_ADMIN_PASSWORD', 'backend', 'python', '-m', 'app.auth.admin'], {
  cwd: root, encoding: 'utf8', env: { ...process.env, EVENTLY_ADMIN_NAME: 'Evently curator', EVENTLY_ADMIN_EMAIL: credentials.adminEmail, EVENTLY_ADMIN_PASSWORD: credentials.adminPassword },
})
if (provision.status !== 0) throw new Error('Secure fictional administrator provisioning failed; credentials withheld')
const base = 'http://localhost:5173'
async function call(path, token, method = 'GET', body) {
  const response = await fetch(base + path, { method, headers: { ...(token ? { Authorization: `Bearer ${token}` } : {}), ...(body ? { 'Content-Type': 'application/json' } : {}) }, body: body ? JSON.stringify(body) : undefined })
  return { status: response.status, data: response.status === 204 ? null : await response.json() }
}
const registration = await call('/api/auth/register', null, 'POST', { name: 'Asha', email: credentials.customerEmail, password: credentials.customerPassword })
if (![201, 409].includes(registration.status)) throw new Error('Fictional customer setup failed')
const login = await call('/api/auth/login', null, 'POST', { email: credentials.adminEmail, password: credentials.adminPassword })
if (login.status !== 200) throw new Error('Fictional administrator authentication failed')
const token = login.data.access_token
const catalogue = await call('/api/events?scope=all', token)
if (catalogue.status !== 200) throw new Error('Cannot inspect fictional programme')
const definitions = [
  ['DEMO-ORBIT', 'An evening in orbit', 'Music', 'Paper Hall, Bengaluru', '125.50', 10, 3, 'An intimate room. Unhurried rhythms. A listening session for curious ears. This is an original fictional Evently demonstration event.'],
  ['DEMO-CLAY', 'Clay & conversation', 'Workshop', 'The Sunroom, Bengaluru', '450.00', 16, 4, 'Find a slower rhythm at the pottery table. Materials and good company make room for a little play. Fictional demo event.'],
  ['DEMO-COLOUR', 'An evening in colour', 'Art', 'Studio 04, Bengaluru', '0.00', 24, 5, 'A fresh way of seeing the everyday, with an informal gallery walk. An original fictional demonstration event.'],
  ['DEMO-LISTEN', 'The listening room', 'Music', 'Little House, Bengaluru', '200.00', 0, 6, 'An acoustic evening, close enough to hear every note. This sold-out fictional event demonstrates truthful availability.'],
  ['DEMO-STORIES', 'Stories after sunset', 'Literature', 'Chapter House, Bengaluru', '180.00', 20, 7, 'New voices and familiar stories, shared around one table. An original fictional demonstration event.'],
  ['DEMO-LAST', 'The last chair', 'Music', 'Paper Hall, Bengaluru', '50.00', 1, 8, 'A fictional single-seat event for real API conflict verification.'],
]
const ids = {}
for (const [code, name, category, venue, price, seats, days, description] of definitions) {
  let item = catalogue.data.find(event => event.event_code === code)
  if (!item) {
    const created = await call('/api/events', token, 'POST', { event_code: code, name, category, venue, description, event_datetime: new Date(Date.now() + days * 86400000).toISOString(), ticket_price: price, available_seats: seats })
    if (created.status !== 201) throw new Error('Fictional event creation failed')
    item = created.data
  }
  ids[code] = item.id
}
writeFileSync(resolve(root, '.verification/phase5-demo-events.json'), JSON.stringify(ids))
console.log(JSON.stringify({ fictionalProgramme: true, realBackend: true, events: Object.keys(ids).length, secretOutput: 'withheld' }))

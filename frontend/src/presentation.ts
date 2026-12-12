export function cents(value: string): bigint {
  if (!/^\d+(?:\.\d{1,2})?$/.test(value)) throw new Error('Invalid money')
  const [whole = '0', fraction = ''] = value.split('.')
  return BigInt(whole) * 100n + BigInt(fraction.padEnd(2, '0'))
}
export function money(value: string): string {
  const amount = cents(value)
  return `₹${(amount / 100n).toLocaleString('en-IN')}.${String(amount % 100n).padStart(2, '0')}`
}
export function eventTime(value: string): string {
  return new Intl.DateTimeFormat('en-IN', { timeZone: 'Asia/Kolkata', weekday: 'short', day: 'numeric', month: 'short', year: 'numeric', hour: 'numeric', minute: '2-digit', hour12: true }).format(new Date(value)) + ' IST'
}
export function datePart(value: string, part: 'day' | 'month' | 'weekday'): string {
  return new Intl.DateTimeFormat('en-IN', { timeZone: 'Asia/Kolkata', [part]: part === 'day' ? '2-digit' : 'short' }).format(new Date(value))
}

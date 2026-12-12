export const filterLabels = {
  name: 'Event name', venue: 'Venue', category: 'Category', date_from: 'From date',
  date_to: 'To date', price_min: 'Minimum price (INR)', price_max: 'Maximum price (INR)',
}
export type Filter = keyof typeof filterLabels

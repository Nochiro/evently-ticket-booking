import type { EventItem } from '../events/types'

// Original geometric programme prints; stable between catalogue and detail views.
function artworkVariant(event: EventItem): number {
  if (/listen/i.test(event.name)) return 6
  const category = event.category.toLowerCase()
  if (category === 'film' || category === 'cinema') return 3
  if (category === 'jazz') return 4
  if (category === 'festival') return 5
  if (category === 'literature' || category === 'theatre') return 1
  if (category === 'workshop' || category === 'art') return 2
  return 0
}

export function Artwork({ variant = 0, event, className = '' }: { variant?: number; event?: EventItem; className?: string }) {
  const print = (event ? artworkVariant(event) : variant) % 7
  return <div className={`artwork art-${print} ${className}`} aria-hidden="true">
    <svg viewBox="0 0 500 500" fill="none" focusable="false">
      <path d="M50 400H450M50 420H450M50 440H450" stroke="currentColor" strokeWidth="2" />
      {print === 0 && <><circle cx="250" cy="210" r="144" fill="currentColor" /><circle cx="250" cy="210" r="100" className="art-cutout" /><circle cx="250" cy="210" r="25" fill="currentColor" /><path d="M55 90L445 330M55 330L445 90" stroke="currentColor" strokeWidth="3" /><circle cx="402" cy="303" r="29" className="art-accent" /></>}
      {print === 1 && <><path d="M80 360V210a170 170 0 01340 0v150H80Z" fill="currentColor" /><path d="M145 360V210a105 105 0 01210 0v150H145Z" className="art-cutout" /><circle cx="250" cy="285" r="50" className="art-accent" /></>}
      {print === 2 && <><path d="M250 55l37 83 88-36-25 90 87 36-83 41 31 88-90-28-45 88-38-83-88 29 30-88-91-47 92-35-31-86 87 31Z" fill="currentColor" /><circle cx="250" cy="235" r="65" className="art-cutout" /><circle cx="250" cy="235" r="19" className="art-accent" /></>}
      {print === 3 && <><rect x="65" y="80" width="370" height="270" rx="16" fill="currentColor" /><rect x="115" y="105" width="270" height="220" className="art-cutout" /><path d="m215 155 95 60-95 60Z" className="art-accent" />{[100, 160, 220, 280].map(y => <g key={y}><rect x="78" y={y} width="24" height="22" className="art-cutout" /><rect x="398" y={y} width="24" height="22" className="art-cutout" /></g>)}</>}
      {print === 4 && <><path d="M100 350V100h300v250Z" fill="currentColor" />{[120, 170, 220, 270, 320].map(x => <rect key={x} x={x} y="190" width="38" height="140" className="art-cutout" />)}{[150, 200, 300, 350].map(x => <rect key={x} x={x} y="190" width="20" height="80" fill="currentColor" />)}<circle cx="250" cy="125" r="45" className="art-accent" /></>}
      {print === 5 && <><circle cx="250" cy="200" r="125" className="art-accent" /><path d="M50 350q100-200 200 0 100-200 200 0Z" fill="currentColor" /><path d="M80 75 110 120M250 30V85M420 75l-30 45" stroke="currentColor" strokeWidth="10" /><path d="M50 365h400" stroke="currentColor" strokeWidth="8" /></>}
      {print === 6 && <>{[90, 140, 190, 240, 290, 340, 390].map((x, i) => <rect key={x} x={x} y={190 - (3 - Math.abs(3 - i)) * 32} width="25" height={60 + (3 - Math.abs(3 - i)) * 64} rx="12" fill="currentColor" />)}<circle cx="405" cy="90" r="24" className="art-accent" /></>}
    </svg>
    <span className="art-edition">EVENTLY / GOOD COMPANY</span>
  </div>
}

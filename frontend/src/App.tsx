export default function App() {
  return (
    <div className="site-shell">
      <a className="skip-link" href="#main-content">Skip to content</a>
      <header className="site-header flex items-center justify-between">
        <a className="wordmark" href="/" aria-label="Evently home">evently<span aria-hidden="true">.</span></a>
        <p className="edition-label">Time well spent</p>
      </header>
      <main id="main-content" tabIndex={-1}>
        <p className="eyebrow">A little anticipation</p>
        <h1>Find your next<br className="desktop-break" /> evening out.</h1>
        <section className="programme-note" aria-labelledby="programme-title">
          <h2 id="programme-title">The programme is taking shape.</h2>
          <p>Event discovery and booking are being prepared.</p>
        </section>
      </main>
      <footer className="site-footer">
        <p>Good plans start here.</p>
        <p>Evently</p>
      </footer>
    </div>
  )
}

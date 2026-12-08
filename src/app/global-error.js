'use client';

export default function GlobalError({ error, reset }) {
  return (
    <html lang="en">
      <body
        style={{
          margin: 0,
          minHeight: '100vh',
          display: 'grid',
          placeItems: 'center',
          padding: '24px',
          background: '#f5f5f7',
          color: '#1d1d1f',
          fontFamily: 'Inter, system-ui, sans-serif',
        }}
      >
        <section
          style={{
            maxWidth: 440,
            width: '100%',
            padding: '32px 28px',
            borderRadius: 18,
            background: '#ffffff',
            border: '1px solid rgba(0,0,0,0.08)',
            boxShadow: '0 12px 32px rgba(0,0,0,0.06)',
            textAlign: 'center',
          }}
        >
          <h1 style={{ margin: '0 0 8px', fontSize: 22, fontWeight: 700, letterSpacing: '-0.02em' }}>
            Something went wrong
          </h1>
          <p style={{ margin: '0 0 22px', fontSize: 14, lineHeight: 1.55, color: '#6e6e73' }}>
            Datum hit an unexpected root error. Please try again or return to the start page.
          </p>
          <div style={{ display: 'flex', justifyContent: 'center', gap: 10, flexWrap: 'wrap' }}>
            <button
              type="button"
              onClick={() => (typeof reset === 'function' ? reset() : window.location.reload())}
              style={{
                padding: '10px 18px',
                borderRadius: 10,
                border: 'none',
                background: '#0a84ff',
                color: '#ffffff',
                fontSize: 14,
                fontWeight: 600,
                cursor: 'pointer',
              }}
            >
              Try again
            </button>
            <a
              href="/"
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                padding: '10px 18px',
                borderRadius: 10,
                border: '1px solid rgba(0,0,0,0.12)',
                color: '#1d1d1f',
                fontSize: 14,
                fontWeight: 600,
                textDecoration: 'none',
              }}
            >
              Return to Datum
            </a>
          </div>
        </section>
      </body>
    </html>
  );
}

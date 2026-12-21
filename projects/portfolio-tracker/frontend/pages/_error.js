// Page d'erreur : au lieu du « Application error: a client-side exception has occurred » de Next, qui ne dit rien,
// elle MONTRE l'erreur (message, pile, navigateur) pour qu'on puisse la transmettre sans ouvrir la console
// (2026-12-21 : écran du classeur noir chez l'utilisateur, non reproduit sous Chrome).
function ErreurPage({ statusCode, err }) {
  const e = err || (typeof window !== 'undefined' && window.__derniereErreur) || null
  const pile = String((e && e.stack) || '').split('\n').slice(0, 8).join('\n')
  return (
    <div style={{ background: '#030712', color: '#fecaca', minHeight: '100vh', padding: 24, fontFamily: 'system-ui, sans-serif', fontSize: 14 }}>
      <h1 style={{ fontSize: 18, fontWeight: 700, marginBottom: 12 }}>
        {statusCode ? `Erreur ${statusCode} du serveur` : 'La page a planté dans le navigateur'}
      </h1>
      {e && <p style={{ marginBottom: 8 }}><b>Message :</b> {String(e.message || e)}</p>}
      {pile && <pre style={{ whiteSpace: 'pre-wrap', color: '#fca5a5', opacity: 0.8, fontSize: 12 }}>{pile}</pre>}
      <p style={{ marginTop: 12, opacity: 0.7, fontSize: 12 }}>Navigateur : {typeof navigator !== 'undefined' ? navigator.userAgent : ''}</p>
      <p style={{ marginTop: 16 }}><a href="" style={{ color: '#6ee7b7' }}>recharger la page</a></p>
    </div>
  )
}
ErreurPage.getInitialProps = ({ res, err }) => ({ statusCode: res ? res.statusCode : err ? (err.statusCode || null) : 404, err })
export default ErreurPage

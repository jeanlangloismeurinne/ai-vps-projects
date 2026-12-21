// Une section repliable d'un clic, repliée par défaut (demande de l'utilisateur, 2026-12-15 : la page d'un
// émetteur est trop longue à parcourir). Le contenu n'est monté qu'à la première ouverture (il ne charge rien
// avant), puis reste monté : le refermer ne perd ni sa saisie ni ce qu'il a chargé.
import { useState, Component } from 'react'

// Une section qui plante n'emporte plus la page (2026-12-21 : écran du classeur noir chez l'utilisateur, non
// reproduit ailleurs) : l'erreur s'affiche à la place du contenu, avec de quoi la transmettre.
class Garde extends Component {
  constructor(props) { super(props); this.state = { erreur: null } }
  static getDerivedStateFromError(erreur) { return { erreur } }
  componentDidCatch(erreur, info) { console.error('Section en erreur :', erreur, info && info.componentStack) }
  render() {
    const e = this.state.erreur
    if (!e) return this.props.children
    const pile = String((e && e.stack) || '').split('\n').slice(0, 4).join('\n')
    return (
      <div className="rounded-lg border border-red-800 bg-red-950/40 p-3 text-xs text-red-200 space-y-1">
        <p className="font-semibold">Cette section n'a pas pu s'afficher (le reste de la page n'est pas touché).</p>
        <p>{String((e && e.message) || e)}</p>
        <pre className="whitespace-pre-wrap text-red-300/70">{pile}</pre>
        <p className="text-red-300/70">Navigateur : {typeof navigator !== 'undefined' ? navigator.userAgent : ''}</p>
        <button type="button" className="underline" onClick={() => this.setState({ erreur: null })}>réessayer</button>
      </div>
    )
  }
}

export default function Repli({ titre, resume, ouvert: ouvertInitial = false, niveau = 1, children }) {
  const [ouvert, setOuvert] = useState(ouvertInitial)
  const [vu, setVu] = useState(ouvertInitial)
  const basculer = () => { setOuvert(!ouvert); setVu(true) }
  const barre = niveau === 1
    ? 'w-full flex items-center gap-2 rounded-xl border border-gray-800 bg-gray-900/70 px-4 py-2.5 text-left hover:border-gray-600'
    : 'w-full flex items-center gap-2 py-1 text-left hover:text-gray-200'
  const libelle = niveau === 1
    ? 'text-sm font-semibold text-gray-200'
    : 'text-xs font-semibold text-gray-400 uppercase tracking-wide'
  return (
    <section className={niveau === 1 ? 'space-y-2' : 'space-y-2'}>
      <button type="button" className={barre} onClick={basculer} aria-expanded={ouvert}>
        <span className={`text-gray-500 text-xs transition-transform ${ouvert ? 'rotate-90' : ''}`}>▶</span>
        <span className={libelle}>{titre}</span>
        {resume && <span className="text-xs text-gray-500 truncate">· {resume}</span>}
      </button>
      {vu && <div className={ouvert ? '' : 'hidden'}><Garde>{children}</Garde></div>}
    </section>
  )
}

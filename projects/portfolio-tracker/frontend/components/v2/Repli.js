// Une section repliable d'un clic, repliée par défaut (demande de l'utilisateur, 2026-12-15 : la page d'un
// émetteur est trop longue à parcourir). Le contenu n'est monté qu'à la première ouverture (il ne charge rien
// avant), puis reste monté : le refermer ne perd ni sa saisie ni ce qu'il a chargé.
import { useState } from 'react'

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
      {vu && <div className={ouvert ? '' : 'hidden'}>{children}</div>}
    </section>
  )
}

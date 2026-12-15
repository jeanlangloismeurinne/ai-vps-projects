// MAQUETTE du lot 5 de M6 (demande de l'utilisateur, 2026-12-15, à la relecture de SpaceX) : les lignes de la carte
// en tableau, que l'on réorganise au glisser-déposer — monter/descendre, changer de niveau (déposer plus à droite ou
// plus à gauche), retirer (déposer sur la corbeille), renommer (double-clic), ajouter depuis l'inventaire.
// RIEN N'EST ENREGISTRÉ : chaque geste s'inscrit au journal tel qu'il serait rangé au PV (geste typé, lot 5), et le
// tableau montre à tout moment le point d'arrivée. Construit à partir de la carte servie (métiers, sous-marchés,
// lignes propres), même ordre que `Carte.lignes()` côté serveur.
import { useState, useMemo, useRef } from 'react'
import { Badge } from './index'

const NIVEAU_MAX = 2
const PAS = 24 // px par niveau
const GENRES = { metier: 'métier', sous_marche: 'sous-marché', produit: 'produit × marché' }
const forme = s => (s || '').trim().toLowerCase()
const libelleElement = e => `${e.nom}${e.marche ? ` × ${e.marche}` : ''}`

function lignesInitiales(carte) {
  const rows = []
  let n = 0
  for (const m of carte.metiers || []) {
    rows.push({ id: `r${n++}`, nom: m.nom, niveau: 0, genre: 'metier', note: m.statut === 'candidat' ? 'candidat' : m.statut === 'en_construction' ? 'en construction' : '' })
    for (const s of m.sous_marches || []) rows.push({ id: `r${n++}`, nom: s.nom, niveau: 1, genre: 'sous_marche', note: '' })
    for (const e of carte.elements || []) {
      if (e.traitement === 'ligne_propre' && forme(e.metier) === forme(m.nom)) {
        rows.push({ id: `r${n++}`, nom: libelleElement(e), niveau: 1, genre: 'produit', note: e.statut === 'vendu' ? '' : (e.statut || '').replace(/_/g, ' '), element: libelleElement(e) })
      }
    }
  }
  return rows
}

// la ligne et ses sous-lignes (celles qui suivent avec un niveau plus grand)
function bloc(rows, i) {
  let j = i + 1
  while (j < rows.length && rows[j].niveau > rows[i].niveau) j++
  return [i, j]
}
function parentDe(rows, i) {
  for (let k = i - 1; k >= 0; k--) if (rows[k].niveau < rows[i].niveau) return rows[k].nom
  return null
}
const ou = (rows, i) => {
  const p = parentDe(rows, i)
  return p ? `sous « ${p} » (niveau ${rows[i].niveau + 1})` : 'au premier niveau'
}

export default function TableauLignes({ carte }) {
  const depart = useMemo(() => lignesInitiales(carte), [carte])
  const [rows, setRows] = useState(depart)
  const [journal, setJournal] = useState([])
  const [cible, setCible] = useState(null) // { index d'insertion, niveau }
  const [glisse, setGlisse] = useState(null) // { kind: 'ligne', i } | { kind: 'inventaire', nom }
  const [edition, setEdition] = useState(null)
  const corps = useRef(null)
  const noter = t => setJournal(j => [...j, t])

  const dansTableau = new Set(rows.filter(r => r.element).map(r => r.element))
  const horsLignes = (carte.elements || []).filter(e => !dansTableau.has(libelleElement(e)))

  function calculerCible(e, i) {
    const tr = e.currentTarget.getBoundingClientRect()
    const dessous = e.clientY > tr.top + tr.height / 2
    let idx = dessous ? i + 1 : i
    if (glisse && glisse.kind === 'ligne') {
      const [a, b] = bloc(rows, glisse.i)
      if (idx > a && idx <= b) return null // dans son propre bloc
    }
    const gauche = corps.current ? corps.current.getBoundingClientRect().left : tr.left
    const voulu = Math.round((e.clientX - gauche - 48) / PAS)
    const precedent = rows.slice(0, idx).filter((_, k) => !(glisse && glisse.kind === 'ligne' && k >= bloc(rows, glisse.i)[0] && k < bloc(rows, glisse.i)[1])).pop()
    const max = precedent ? Math.min(precedent.niveau + 1, NIVEAU_MAX) : 0
    return { idx, niveau: Math.max(0, Math.min(voulu, max)) }
  }

  function deposer() {
    if (!cible || !glisse) return
    if (glisse.kind === 'ligne') {
      const [a, b] = bloc(rows, glisse.i)
      const morceau = rows.slice(a, b)
      const delta = cible.niveau - morceau[0].niveau
      const deplace = morceau.map(r => ({ ...r, niveau: Math.min(NIVEAU_MAX, Math.max(0, r.niveau + delta)) }))
      const reste = [...rows.slice(0, a), ...rows.slice(b)]
      const idx = cible.idx > a ? cible.idx - morceau.length : cible.idx
      const neuf = [...reste.slice(0, idx), ...deplace, ...reste.slice(idx)]
      const avant = ou(rows, a)
      const apres = ou(neuf, idx)
      if (avant !== apres || idx !== a) {
        noter({ geste: delta ? 'changer_niveau' : 'deplacer', texte: `« ${morceau[0].nom} »${morceau.length > 1 ? ` (avec ${morceau.length - 1} sous-ligne(s))` : ''} : ${avant} → ${apres}` })
      }
      setRows(neuf)
    } else {
      const r = { id: `n${Date.now()}`, nom: glisse.nom, niveau: cible.niveau, genre: 'produit', note: 'ajoutée', element: glisse.nom }
      const neuf = [...rows.slice(0, cible.idx), r, ...rows.slice(cible.idx)]
      noter({ geste: 'ajouter_ligne', texte: `« ${r.nom} » devient une ligne ${ou(neuf, cible.idx)}` })
      setRows(neuf)
    }
    setCible(null); setGlisse(null)
  }

  function retirer(i) {
    const [a, b] = bloc(rows, i)
    const r = rows[a]
    noter({ geste: 'retirer_ligne', texte: `« ${r.nom} »${b - a > 1 ? ` et ses ${b - a - 1} sous-ligne(s)` : ''} retirée(s) des lignes${r.element ? ' (retourne à l’inventaire, fondue dans son métier)' : ''}` })
    setRows([...rows.slice(0, a), ...rows.slice(b)])
  }

  function renommer(i, nom) {
    setEdition(null)
    if (!nom.trim() || nom === rows[i].nom) return
    noter({ geste: 'renommer', texte: `« ${rows[i].nom} » → « ${nom.trim()} »` })
    setRows(rows.map((r, k) => k === i ? { ...r, nom: nom.trim() } : r))
  }

  const indicateur = (k) => cible && cible.idx === k && (
    <tr><td colSpan={4} className="p-0"><div className="h-0.5 bg-emerald-400" style={{ marginLeft: 48 + cible.niveau * PAS }} /></td></tr>
  )

  return (
    <div className="space-y-3">
      <p className="text-[11px] text-amber-300">
        Maquette — rien n’est enregistré. Glissez une ligne par sa poignée ⠿ : plus haut ou plus bas pour la déplacer,
        plus à droite ou à gauche pour changer son niveau ; sur la corbeille pour la retirer. Double-clic sur un nom pour
        le renommer. Une ligne de l’inventaire se glisse dans le tableau pour devenir une ligne.
      </p>
      <div className="overflow-x-auto rounded-xl border border-gray-800" ref={corps}>
        <table className="w-full text-xs" onDragLeave={e => { if (!e.currentTarget.contains(e.relatedTarget)) setCible(null) }}>
          <thead className="bg-gray-900 text-gray-400">
            <tr>
              <th className="w-8" />
              <th className="py-2 px-2 text-left font-medium">Ligne du futur modèle</th>
              <th className="py-2 px-2 text-left font-medium">Nature</th>
              <th className="w-8" />
            </tr>
          </thead>
          <tbody>
            {rows.map((r, i) => (
              <FragmentLigne key={r.id}>
                {indicateur(i)}
                <tr
                  className={`border-t border-gray-800 ${glisse && glisse.kind === 'ligne' && i >= bloc(rows, glisse.i)[0] && i < bloc(rows, glisse.i)[1] ? 'opacity-40' : ''}`}
                  onDragOver={e => { e.preventDefault(); setCible(calculerCible(e, i)) }}
                  onDrop={e => { e.preventDefault(); deposer() }}>
                  <td className="py-1.5 px-2 text-gray-500 cursor-grab select-none" draggable
                    onDragStart={e => { e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', r.nom); setGlisse({ kind: 'ligne', i }) }}
                    onDragEnd={() => { setGlisse(null); setCible(null) }}>⠿</td>
                  <td className="py-1.5 px-2" style={{ paddingLeft: 8 + r.niveau * PAS }}>
                    {edition === r.id ? (
                      <input autoFocus defaultValue={r.nom} className="w-full rounded bg-gray-950 border border-gray-700 px-2 py-0.5 text-gray-200"
                        onBlur={e => renommer(i, e.target.value)}
                        onKeyDown={e => { if (e.key === 'Enter') renommer(i, e.target.value); if (e.key === 'Escape') setEdition(null) }} />
                    ) : (
                      <span onDoubleClick={() => setEdition(r.id)}
                        className={r.niveau === 0 ? 'font-semibold text-gray-100' : 'text-gray-200'}>
                        {r.niveau > 0 && <span className="text-gray-600">└ </span>}{r.nom}
                      </span>
                    )}
                  </td>
                  <td className="py-1.5 px-2 text-gray-500 whitespace-nowrap">
                    {GENRES[r.genre]}{r.note && <span className="ml-1"><Badge variant="amber">{r.note}</Badge></span>}
                  </td>
                  <td className="py-1.5 px-2 text-right">
                    <button className="text-gray-600 hover:text-red-400" title="retirer" onClick={() => retirer(i)}>✕</button>
                  </td>
                </tr>
              </FragmentLigne>
            ))}
            {indicateur(rows.length)}
            <tr onDragOver={e => { e.preventDefault(); if (rows.length) setCible({ idx: rows.length, niveau: cible ? cible.niveau : 0 }) }}
              onDrop={e => { e.preventDefault(); deposer() }}>
              <td colSpan={4} className="py-2 text-center text-[11px] text-gray-600">déposer ici pour placer en fin de tableau</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div className="flex flex-wrap gap-3">
        <div className="flex-1 min-w-[12rem] rounded-xl border border-dashed border-red-900 px-3 py-3 text-center text-xs text-red-400"
          onDragOver={e => { if (glisse && glisse.kind === 'ligne') { e.preventDefault(); setCible(null) } }}
          onDrop={e => { e.preventDefault(); if (glisse && glisse.kind === 'ligne') retirer(glisse.i); setGlisse(null) }}>
          🗑 corbeille — déposer une ligne ici pour la retirer
        </div>
        <button className="text-xs text-gray-400 hover:text-gray-200" onClick={() => { setRows(depart); setJournal([]) }}>
          revenir à la carte relevée
        </button>
      </div>

      <details className="text-xs">
        <summary className="cursor-pointer text-gray-500 hover:text-gray-300">Inventaire hors lignes ({horsLignes.length}) — à glisser dans le tableau</summary>
        <ul className="mt-2 flex flex-wrap gap-1.5">
          {horsLignes.map((e, k) => (
            <li key={k} draggable className="cursor-grab rounded border border-gray-700 px-2 py-0.5 text-gray-300 hover:border-gray-500"
              title={e.metier ? `métier : ${e.metier}` : 'sans métier'}
              onDragStart={ev => { ev.dataTransfer.setData('text/plain', libelleElement(e)); setGlisse({ kind: 'inventaire', nom: libelleElement(e) }) }}
              onDragEnd={() => { setGlisse(null); setCible(null) }}>
              {libelleElement(e)}
            </li>
          ))}
        </ul>
      </details>

      <div className="space-y-1">
        <p className="text-xs text-gray-400">Journal des gestes ({journal.length}) — ce qui serait rangé au PV, daté et motivé, au lot 5</p>
        {journal.length === 0 ? <p className="text-[11px] text-gray-600">Aucun geste.</p> : (
          <ol className="list-decimal pl-5 text-[11px] text-gray-300 space-y-0.5">
            {journal.map((g, k) => <li key={k}><span className="font-mono text-gray-500">{g.geste}</span> — {g.texte}</li>)}
          </ol>
        )}
        <p className="text-[11px] text-gray-500">Point d’arrivée : {rows.length} ligne(s), dont {rows.filter(r => r.niveau === 0).length} au premier niveau.</p>
      </div>
    </div>
  )
}

function FragmentLigne({ children }) { return <>{children}</> }

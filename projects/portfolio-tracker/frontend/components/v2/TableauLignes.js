// LE TABLEAU DES LIGNES — lot 5a de M6 (maquette validée le 2026-12-19, spécification du même jour).
// Vos corrections de la carte, au glisser-déposer : chaque geste s'inscrit au journal comme un geste TYPÉ du contrat
// de la carte (deplacer, creer, retirer, renommer, fondre, scinder, rattacher), qui désigne les lignes par leur clé.
// Le tableau affiché est TOUJOURS celui que rend le serveur (route `apercu` : vos corrections rejouées par le code,
// chacune avec son sort) — l'écran ne recalcule rien. Chaque correction se qualifie d'un clic (propre au dossier /
// cause de méthode) ; elles sont rangées avec votre validation (formulaire de validation, plus bas).
import { useState, useEffect, useRef } from 'react'
import { Badge } from './index'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8050'
const PAS = 24 // px par niveau
const memeCle = (a, b) => !!a && !!b && a[0] === b[0] && a[1] === b[1]
const libelleElement = e => `${e.nom}${e.marche ? ` × ${e.marche}` : ''}`
export const QUALIFS = { propre_au_dossier: 'propre au dossier', cause_de_methode: 'cause de méthode' }
const SORTS = { applique: null, deja_acquis: 'déjà acquis', conflit: 'conflit' }

// la ligne et ses sous-lignes (celles qui suivent avec un niveau plus grand)
function bloc(rows, i) {
  let j = i + 1
  while (j < rows.length && rows[j].niveau > rows[i].niveau) j++
  return [i, j]
}
function parenteDe(rows, i) {
  for (let k = i - 1; k >= 0; k--) if (rows[k].niveau < rows[i].niveau) return rows[k]
  return null
}

// Ce que l'écran garde pour une correction : le geste du contrat et un texte lisible (jamais envoyé).
export const geste = (genre, ligne, { vers = null, noms = [], texte = '', qualification = '' } = {}) =>
  ({ genre, ligne, vers, noms, qualification, texte })
export const versServeur = g => ({ genre: g.genre, ligne: g.ligne, vers: g.vers, noms: g.noms, qualification: g.qualification })

export default function TableauLignes({ vue, emetteur, journal, setJournal, onPourquoi }) {
  const c = vue.carte
  const carte = c.carte
  const niveauMax = ((vue.regles_validation || {}).tableau_niveaux || 3) - 1
  const [rows, setRows] = useState(c.arbre || [])
  const [sorts, setSorts] = useState([])
  const [err, setErr] = useState(null)
  const [cible, setCible] = useState(null) // { idx d'insertion, niveau }
  const [glisse, setGlisse] = useState(null) // { kind: 'ligne', i } | { kind: 'inventaire', cle, nom }
  const [edition, setEdition] = useState(null)
  const [avis, setAvis] = useState(null)
  const corps = useRef(null)

  // le tableau après vos corrections : rejouées par le serveur à chaque changement du journal
  useEffect(() => {
    let fini = false
    ;(async () => {
      try {
        const r = await fetch(`${API}/v2/emetteurs/${encodeURIComponent(emetteur)}/carte/apercu`, {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ carte: c.empreinte, gestes: journal.map(versServeur) }),
        })
        const data = await r.json().catch(() => null)
        if (fini) return
        if (!r.ok) { setErr((data && data.detail) || `erreur ${r.status}`); return }
        setRows(data.arbre); setSorts(data.sorts); setErr(null)
      } catch (e) { if (!fini) setErr(String(e)) }
    })()
    return () => { fini = true }
  }, [journal, emetteur, c.empreinte])

  const noter = g => { setAvis(null); setJournal(j => [...j, g]) }
  const cles = c.cles || []
  const elements = (carte.elements || []).map((e, i) => ({ e, cle: cles[i] }))
  const horsLignes = elements.filter(x => x.cle && !rows.some(r => memeCle(r.cle, x.cle)))
  const nonClasses = elements.filter(x => (c.non_classes || []).some(k => memeCle(k, x.cle)))
  const metiers = rows.filter(r => r.niveau === 0)

  function calculerCible(e, i) {
    const tr = e.currentTarget.getBoundingClientRect()
    const idx = e.clientY > tr.top + tr.height / 2 ? i + 1 : i
    let dans = [-1, -1]
    if (glisse && glisse.kind === 'ligne') {
      dans = bloc(rows, glisse.i)
      if (idx > dans[0] && idx <= dans[1]) return null // dans son propre bloc
    }
    const gauche = corps.current ? corps.current.getBoundingClientRect().left : tr.left
    const voulu = Math.round((e.clientX - gauche - 48) / PAS)
    const precedent = rows.slice(0, idx).filter((_, k) => !(k >= dans[0] && k < dans[1])).pop()
    const max = precedent ? Math.min(precedent.niveau + 1, niveauMax) : 0
    return { idx, niveau: Math.max(0, Math.min(voulu, max)) }
  }

  // la ligne qui sera la parente d'une ligne déposée en `cible` (hors du bloc déplacé)
  function parenteCible(dans) {
    if (cible.niveau === 0) return null
    for (let k = cible.idx - 1; k >= 0; k--) {
      if (k >= dans[0] && k < dans[1]) continue
      if (rows[k].niveau === cible.niveau - 1) return rows[k]
      if (rows[k].niveau < cible.niveau - 1) break
    }
    return null
  }

  function deposer() {
    if (!cible || !glisse) return
    if (glisse.kind === 'ligne') {
      const dans = bloc(rows, glisse.i)
      const r = rows[glisse.i]
      const avant = parenteDe(rows, glisse.i)
      const apres = parenteCible(dans)
      if (cible.niveau > 0 && !apres) { setAvis('Placez la ligne sous une ligne parente.'); return }
      if (memeCle(avant && avant.cle, apres && apres.cle) || (!avant && !apres)) {
        setAvis('L’ordre des lignes sous une même parente n’est pas une correction : rien n’est noté.')
      } else {
        noter(geste('deplacer', r.cle, { vers: apres ? apres.cle : null,
          texte: `« ${r.nom} » passe ${apres ? `sous « ${apres.nom} »` : 'au premier niveau'} (était ${avant ? `sous « ${avant.nom} »` : 'au premier niveau'})` }))
      }
    } else {
      const apres = parenteCible([-1, -1])
      if (!apres) { setAvis('Une ligne de l’inventaire se place sous un métier ou une ligne.'); }
      else noter(geste('creer', glisse.cle, { vers: apres.cle, texte: `« ${glisse.nom} » devient une ligne sous « ${apres.nom} »` }))
    }
    setCible(null); setGlisse(null)
  }

  const retirer = i => noter(geste('retirer', rows[i].cle, { texte: `« ${rows[i].nom} » sort des lignes (reste à l’inventaire)` }))
  function renommer(i, nom) {
    setEdition(null)
    if (!nom.trim() || nom.trim() === rows[i].nom) return
    noter(geste('renommer', rows[i].cle, { noms: [nom.trim()], texte: `« ${rows[i].nom} » → « ${nom.trim()} »` }))
  }
  function fondre(i, k) {
    if (k === '') return
    const cibleL = rows[Number(k)]
    noter(geste('fondre', rows[i].cle, { vers: cibleL.cle, texte: `« ${rows[i].nom} » fondue dans « ${cibleL.nom} »` }))
  }
  function scinder(i) {
    const t = window.prompt(`Scinder « ${rows[i].nom} » en (noms séparés par « ; ») :`, '')
    const noms = (t || '').split(';').map(x => x.trim()).filter(Boolean)
    if (noms.length < 2) { if (t !== null) setAvis('Scinder demande au moins deux noms.'); return }
    noter(geste('scinder', rows[i].cle, { noms, texte: `« ${rows[i].nom} » scindée en ${noms.map(n => `« ${n} »`).join(', ')}` }))
  }
  function rattacher(x, k) {
    if (k === '') return
    const m = metiers[Number(k)]
    noter(geste('rattacher', x.cle, { vers: m.cle, texte: `« ${libelleElement(x.e)} » rattaché au métier « ${m.nom} »` }))
  }
  const qualifier = (k, q) => setJournal(j => j.map((g, n) => n === k ? { ...g, qualification: q } : g))
  const oter = k => setJournal(j => j.filter((_, n) => n !== k))

  const indicateur = k => cible && cible.idx === k && (
    <tr><td colSpan={4} className="p-0"><div className="h-0.5 bg-emerald-400" style={{ marginLeft: 48 + cible.niveau * PAS }} /></td></tr>
  )

  return (
    <div className="space-y-3">
      <p className="text-[11px] text-gray-400">
        Glissez une ligne par sa poignée ⠿ sous une autre parente, ou plus à droite / à gauche pour changer son niveau
        ({niveauMax + 1} niveaux au plus) ; sur la corbeille pour la retirer. Double-clic sur un nom pour le renommer.
        Une ligne de l’inventaire se glisse dans le tableau pour devenir une ligne. Chaque geste s’inscrit au journal :
        qualifiez-le, il sera rangé avec votre validation.
      </p>
      {err && <p className="text-xs text-red-400">{err}</p>}
      {avis && <p className="text-xs text-amber-400">{avis}</p>}
      <div className="overflow-x-auto rounded-xl border border-gray-800" ref={corps}>
        <table className="w-full text-xs" onDragLeave={e => { if (!e.currentTarget.contains(e.relatedTarget)) setCible(null) }}>
          <thead className="bg-gray-900 text-gray-400">
            <tr>
              <th className="w-8" />
              <th className="py-2 px-2 text-left font-medium">Ligne du futur modèle</th>
              <th className="py-2 px-2 text-left font-medium">Corriger</th>
              <th className="w-8" />
            </tr>
          </thead>
          <tbody>
            {rows.map((r, i) => (
              <FragmentLigne key={`${r.cle[0]}␟${r.cle[1]}`}>
                {indicateur(i)}
                <tr
                  className={`border-t border-gray-800 ${glisse && glisse.kind === 'ligne' && i >= bloc(rows, glisse.i)[0] && i < bloc(rows, glisse.i)[1] ? 'opacity-40' : ''}`}
                  onDragOver={e => { e.preventDefault(); setCible(calculerCible(e, i)) }}
                  onDrop={e => { e.preventDefault(); deposer() }}>
                  <td className="py-1.5 px-2 text-gray-500 cursor-grab select-none" draggable
                    onDragStart={e => { e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', r.nom); setGlisse({ kind: 'ligne', i }) }}
                    onDragEnd={() => { setGlisse(null); setCible(null) }}>⠿</td>
                  <td className="py-1.5 px-2" style={{ paddingLeft: 8 + r.niveau * PAS }}>
                    {edition === i ? (
                      <input autoFocus defaultValue={r.nom} className="w-full rounded bg-gray-950 border border-gray-700 px-2 py-0.5 text-gray-200"
                        onBlur={e => renommer(i, e.target.value)}
                        onKeyDown={e => { if (e.key === 'Enter') renommer(i, e.target.value); if (e.key === 'Escape') setEdition(null) }} />
                    ) : (
                      <span onDoubleClick={() => setEdition(i)} className={r.niveau === 0 ? 'font-semibold text-gray-100' : 'text-gray-200'}>
                        {r.niveau > 0 && <span className="text-gray-600">└ </span>}{r.nom}
                      </span>
                    )}
                  </td>
                  <td className="py-1.5 px-2 whitespace-nowrap">
                    <select className="rounded bg-gray-950 border border-gray-800 text-gray-400 text-[11px] mr-1" value=""
                      onChange={e => fondre(i, e.target.value)} title="fondre cette ligne dans une autre">
                      <option value="">fondre dans…</option>
                      {rows.map((x, k) => k !== i && <option key={k} value={k}>{'· '.repeat(x.niveau)}{x.nom}</option>)}
                    </select>
                    <button className="text-[11px] text-gray-500 hover:text-gray-200" onClick={() => scinder(i)}>scinder</button>
                  </td>
                  <td className="py-1.5 px-2 text-right whitespace-nowrap">
                    {onPourquoi && <button className="mr-2 text-[11px] text-gray-500 hover:text-blue-300" title="demander au chat pourquoi cette ligne"
                      onClick={() => onPourquoi(r)}>pourquoi ?</button>}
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
      </div>

      {nonClasses.length > 0 && (
        <div className="space-y-1 rounded-xl border border-amber-900 px-3 py-2">
          <p className="text-xs text-amber-300">Non classés ({nonClasses.length}) — rattachez chacun à un métier</p>
          <ul className="space-y-1">
            {nonClasses.map((x, k) => (
              <li key={k} className="text-[11px] text-gray-300">
                {libelleElement(x.e)}{' '}
                <select className="rounded bg-gray-950 border border-gray-800 text-gray-400" value="" onChange={e => rattacher(x, e.target.value)}>
                  <option value="">rattacher à…</option>
                  {metiers.map((m, n) => <option key={n} value={n}>{m.nom}</option>)}
                </select>
              </li>
            ))}
          </ul>
        </div>
      )}

      <details className="text-xs">
        <summary className="cursor-pointer text-gray-500 hover:text-gray-300">Inventaire hors lignes ({horsLignes.length}) — à glisser dans le tableau</summary>
        <ul className="mt-2 flex flex-wrap gap-1.5">
          {horsLignes.map((x, k) => (
            <li key={k} draggable className="cursor-grab rounded border border-gray-700 px-2 py-0.5 text-gray-300 hover:border-gray-500"
              title={x.e.metier ? `métier : ${x.e.metier}` : 'sans métier'}
              onDragStart={ev => { ev.dataTransfer.setData('text/plain', libelleElement(x.e)); setGlisse({ kind: 'inventaire', cle: x.cle, nom: libelleElement(x.e) }) }}
              onDragEnd={() => { setGlisse(null); setCible(null) }}>
              {libelleElement(x.e)}
            </li>
          ))}
        </ul>
      </details>

      <div className="space-y-1">
        <p className="text-xs text-gray-400">Vos corrections ({journal.length}) — rangées avec votre validation, chacune qualifiée</p>
        {journal.length === 0 ? <p className="text-[11px] text-gray-600">Aucune correction.</p> : (
          <ol className="list-decimal pl-5 text-[11px] text-gray-300 space-y-1">
            {journal.map((g, k) => {
              const s = sorts[k]
              return (
                <li key={k}>
                  <span className="font-mono text-gray-500">{g.genre}</span> — {g.texte}
                  {s && SORTS[s.sort] && <span className="ml-1"><Badge variant={s.sort === 'conflit' ? 'red' : 'amber'}>{SORTS[s.sort]}</Badge></span>}
                  {s && s.motif && <span className="ml-1 text-amber-400">{s.motif}</span>}
                  <span className="ml-2 inline-flex gap-1">
                    {Object.entries(QUALIFS).map(([q, l]) => (
                      <button key={q} onClick={() => qualifier(k, q)}
                        className={`rounded px-1.5 border ${g.qualification === q ? 'border-emerald-500 text-emerald-300' : 'border-gray-700 text-gray-500 hover:text-gray-300'}`}>{l}</button>
                    ))}
                    <button className="text-gray-600 hover:text-red-400" title="ôter cette correction" onClick={() => oter(k)}>✕</button>
                  </span>
                </li>
              )
            })}
          </ol>
        )}
        <p className="text-[11px] text-gray-500">Point d’arrivée : {rows.length} ligne(s), dont {metiers.length} au premier niveau.</p>
      </div>
    </div>
  )
}

function FragmentLigne({ children }) { return <>{children}</> }

// « Faut-il chiffrer cette ligne à part ? » (M6, contrat 2.8.0) : par activité, les découpages que la société publie elle-même, leur poids, leur croissance,
// et le conseil calculé par le serveur. « Appliquer » ajoute les corrections à votre journal, où elles se relisent, se qualifient et s'annulent ;
// rien n'est validé d'ici. Relever les découpages est payant (≈ 0,002 $) et ne part que d'un clic.
import { useState } from 'react'
import { geste } from './TableauLignes'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8050'
const BTN = 'px-3 py-1.5 text-xs font-semibold rounded-lg text-white bg-gray-700 hover:bg-gray-600 disabled:opacity-50'
const CONSEIL = { a_part: ['chiffrer à part', 'text-emerald-300'], suivre: ['suivre sans chiffrer', 'text-sky-300'], fondre: ['laisser dans le reste', 'text-gray-500'] }
const VERDICT = { decouper: 'à redécouper', bloc: 'à tenir en un bloc', garder: 'découpage à garder' }
const md = v => `${(v / 1e9).toLocaleString('fr-FR', { maximumFractionDigits: 1 })} Md`
const pc = v => `${(v * 100).toLocaleString('fr-FR', { maximumFractionDigits: 0 })} %`

const enMots = (g, nom) => g.genre === 'retirer' ? `retirer « ${nom} » du tableau` : g.noms.length ? `découper « ${nom} » en ${g.noms.map(x => `« ${x} »`).join(', ')}` : `tenir « ${nom} » en un bloc`

function Partie({ p }) {
  const [mot, classe] = CONSEIL[p.conseil]
  return (
    <div className="border-t border-gray-800 py-1.5 space-y-0.5">
      <p className="text-gray-200">{p.nom} <span className={classe}>— {mot}</span></p>
      <p className="text-gray-400">{p.part !== null ? `${pc(p.part)} des ${p.base} ${p.periode}` : 'poids non publié'}{p.croissance ? ` · ${p.croissance}${p.croissance_de && p.croissance_de !== 'ventes' ? ` (${p.croissance_de})` : ''}` : ''}
        {p.fourchette && p.conseil === 'a_part' ? ` · entre ${md(p.fourchette[0])} et ${md(p.fourchette[1])} dans cette activité${p.a_declarer ? ', à estimer' : ''}` : ''}</p>
      <p className="text-gray-500">{p.raison}.</p>
      {p.pieces.map((q, i) => <p key={i} className="text-gray-600">« {q.phrase} » <a className="text-emerald-400 hover:text-emerald-300" href={q.adresse} target="_blank" rel="noreferrer">source{q.le ? `, ${q.le}` : ''}</a></p>)}
    </div>
  )
}

export default function ConseilDecoupage({ conseil, emetteur, carte, journal, setJournal, onFait }) {
  const [envoi, setEnvoi] = useState(false)
  const [err, setErr] = useState('')
  if (!conseil) return null
  const relever = async () => {
    setEnvoi(true); setErr('')
    try {
      const r = await fetch(`${API}/v2/emetteurs/${encodeURIComponent(emetteur)}/carte/decoupages`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ carte }) })
      const d = await r.json().catch(() => null)
      if (!r.ok) setErr(d && typeof d.detail === 'string' ? d.detail : `Refusé (code ${r.status}).`)
      else onFait(d)
    } catch (e) { setErr(String(e)) }
    setEnvoi(false)
  }
  const meme = (a, b) => a.genre === b.genre && a.ligne.join('|') === b.ligne.join('|') && (a.noms || []).join('|') === (b.noms || []).join('|')
  const tous = [...conseil.activites, ...conseil.retraits].flatMap(a => (a.gestes || []).map(g => ({ g, nom: a.nom })))
  const aFaire = xs => xs.filter(x => !journal.some(j => meme(j, x.g)))
  const appliquer = xs => setJournal(j => [...j, ...aFaire(xs).map(({ g, nom }) => geste(g.genre, g.ligne, { noms: g.noms, texte: enMots(g, nom) }))])
  const Appliquer = ({ xs, children }) => xs.length === 0 ? null : aFaire(xs).length === 0 ? <span className="text-gray-500">dans vos corrections</span>
    : <button type="button" className="text-emerald-400 hover:text-emerald-300" onClick={() => appliquer(xs)}>{children}</button>
  return (
    <div className="space-y-3 text-xs">
      {conseil.le === '' && <p className="text-gray-500">Pas encore cherché. L’outil relève dans les documents d’un an comment la société découpe elle-même ses ventes, puis répond : son poids est-il publié, croît-elle autrement, pèse-t-elle assez ?</p>}
      {conseil.pourquoi && <p className="text-gray-400">Rien à conseiller : {conseil.pourquoi}.</p>}
      {conseil.activites.map(a => (
        <div key={a.ligne.join('|')} className="rounded-lg border border-gray-800 p-3 space-y-1">
          <p className="text-sm text-gray-200">{a.nom} <span className="text-gray-500">— {pc(a.poids)} des ventes</span> · <span className={a.conseil === 'garder' ? 'text-gray-400' : 'text-amber-300'}>{VERDICT[a.conseil]}</span></p>
          <p className="text-gray-300">{a.pourquoi}.</p>
          {a.gestes.length > 0 && <p className="text-gray-400">{a.gestes.map(g => enMots(g, a.nom)).join(' ; ')} — <Appliquer xs={a.gestes.map(g => ({ g, nom: a.nom }))}>ajouter à mes corrections</Appliquer></p>}
          {a.axes.map(x => (
            <details key={x.axe} open={x.axe === a.choisi}>
              <summary className="cursor-pointer text-gray-400">{x.axe}{x.groupe ? ', publié pour toute la société' : ''}{x.axe === a.choisi ? ' — axe retenu' : ''}</summary>
              {x.parties.map(p => <Partie key={p.nom} p={p} />)}
            </details>
          ))}
        </div>
      ))}
      {conseil.retraits.map(a => (
        <div key={a.ligne.join('|')} className="rounded-lg border border-gray-800 p-3 space-y-1">
          <p className="text-sm text-gray-200">{a.nom} · <span className="text-amber-300">à retirer</span></p>
          <p className="text-gray-300">{a.pourquoi}. — <Appliquer xs={a.gestes.map(g => ({ g, nom: a.nom }))}>ajouter à mes corrections</Appliquer></p>
        </div>
      ))}
      {err && <p className="text-red-400">{err}</p>}
      <div className="flex flex-wrap items-center gap-3">
        {tous.length > 1 && aFaire(tous).length > 0 && <button type="button" className={BTN} onClick={() => appliquer(tous)}>Ajouter les {aFaire(tous).length} à mes corrections</button>}
        <button type="button" className={BTN} disabled={envoi} onClick={relever}>{envoi ? 'Lecture en cours…' : conseil.le ? 'Relire les documents (≈ 0,002 $)' : 'Chercher (≈ 0,002 $)'}</button>
        {conseil.le && <span className="text-gray-500">Lu le {conseil.le}, {conseil.documents} document(s). Ventes : {conseil.periode.replace('FY', 'exercice clos le ')}.</span>}
      </div>
    </div>
  )
}

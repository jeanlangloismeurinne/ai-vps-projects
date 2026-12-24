// À qui cette société se compare-t-elle ? (module « Comparables ») : les sociétés qu'elle nomme elle-même, phrase à l'appui, ce que chacune devient, et ce que la liste dit du
// métier. Vous retirez, ajoutez, et signez votre relecture. Tout vient de /v2/emetteurs/{e}/comparables ; relever est payant (≈ 0,005 $) et ne part que d'un clic.
import { useState, useEffect, useCallback } from 'react'
import { Card, CardBody } from './index'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8050'
const INPUT = 'rounded-lg bg-gray-950 border border-gray-700 px-2 py-1 text-xs text-gray-200 focus:outline-none focus:border-emerald-600'
const BTN = 'px-3 py-1.5 text-xs font-semibold rounded-lg text-white disabled:opacity-50'
const LIEN = 'text-xs text-emerald-400 hover:text-emerald-300'
const pc = v => `${(v * 100).toLocaleString('fr-FR', { maximumFractionDigits: 0 })} %`

function Societe({ y, roles, onRetirer }) {
  const [motif, setMotif] = useState(null)
  return (
    <div className="border-t border-gray-800 py-1.5 space-y-0.5">
      <p className="text-gray-200">{y.nom} <span className="text-gray-500">— {y.dit || [...new Set(y.roles)].map(r => roles[r]).join(' ; ')}{y.depose && y.depose.toLowerCase() !== y.nom.toLowerCase() ? ` · dans la table : ${y.depose}` : ''}</span>
        {!y.hors && motif === null && <> · <button type="button" className={LIEN} onClick={() => setMotif('')}>retirer</button></>}</p>
      {y.hors && <p className="text-amber-300">Hors du calcul : {y.hors}.</p>}
      {y.pieces.filter(p => p.adresse).slice(0, 2).map((p, i) => <p key={i} className="text-gray-600 break-words">« {p.phrase} » <a className={LIEN} href={p.adresse} target="_blank" rel="noreferrer">source</a></p>)}
      {motif !== null && <div className="flex flex-wrap gap-2">
        <input className={INPUT} value={motif} onChange={e => setMotif(e.target.value)} placeholder="Pourquoi n’est-elle pas comparable ?" aria-label={`Motif du retrait de ${y.nom}`} />
        <button type="button" className={`${BTN} bg-gray-700 hover:bg-gray-600`} disabled={motif.trim().length < 3} onClick={() => { onRetirer({ nom: y.nom, motif: motif.trim() }); setMotif(null) }}>retirer</button>
        <button type="button" className={LIEN} onClick={() => setMotif(null)}>annuler</button>
      </div>}
    </div>
  )
}

export default function ComparablesEmetteur({ emetteur }) {
  const [v, setV] = useState(null)
  const [err, setErr] = useState('')
  const [envoi, setEnvoi] = useState(false)
  const [retirer, setRetirer] = useState([])
  const [ajouter, setAjouter] = useState([])
  const [neuf, setNeuf] = useState({ nom: '', motif: '' })
  const appeler = useCallback(async (chemin, corps) => {
    setEnvoi(true); setErr('')
    try {
      const r = await fetch(`${API}/v2/emetteurs/${encodeURIComponent(emetteur)}/comparables${chemin}`, corps && { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corps) })
      const d = await r.json().catch(() => null)
      if (!r.ok) setErr(d && typeof d.detail === 'string' ? d.detail : `Refusé (code ${r.status}).`)
      else {
        setV(d)
        setRetirer(d.retraits); setAjouter(d.ajouts)
      }
    } catch (e) { setErr(String(e)) }
    setEnvoi(false)
  }, [emetteur])
  useEffect(() => { appeler('') }, [appeler])
  if (!v) return <p className="text-xs text-gray-500">{err || 'Chargement…'}</p>
  const change = JSON.stringify([retirer, ajouter]) !== JSON.stringify([v.retraits, v.ajouts])
  const parti = y => retirer.some(r => r.nom === y.nom)
  const dedans = v.societes.filter(y => !y.hors), dehors = v.societes.filter(y => y.hors)
  return (
    <Card><CardBody>
      <div className="space-y-3 text-xs">
        <p className="text-gray-400">Les rivaux disent où se situe le métier et de combien ses ventes chutent. Ils servent aux questions « Les chiffres tiennent-ils ensemble ? » et « Et si la thèse est fausse ? ».</p>
        {v.metier ? <p className="text-gray-200">Marge d’exploitation médiane du métier : {pc(v.metier.marge)}, sur {v.metier.societes} sociétés{v.metier.complete ? `, dont ${v.metier.nommees} de la liste ; les autres ont le même code d’industrie (${v.metier.industrie})` : ''}. Meilleure année de la liste : {v.metier.meilleure[0]}, {pc(v.metier.meilleure[2])} en {v.metier.meilleure[1]}.</p>
          : <p className="text-gray-500">Marge du métier : non conclu, moins de huit sociétés ont cinq ans de comptes dans la table.</p>}
        {v.chute && <p className="text-gray-200">Chutes de ventes d’au moins 15 % en trois ans ou moins : {v.chute.tombees} sociétés sur {v.chute.societes}. Le quart le plus touché est tombé à {pc(Math.min(...v.chute.trajectoire))} de ses ventes d’avant.</p>}
        {v.chute && <details><summary className="cursor-pointer text-gray-400">Les plus touchées ({v.chute.cas.length}) — retirez celles d’un autre métier</summary>
          {v.chute.cas.filter(c => !retirer.some(r => r.nom === c[0])).map(c => <Societe key={c[0]} y={{ nom: c[0], roles: [], pieces: [], hors: '', depose: '', dit: `${pc(c[2])} depuis ${c[1]}` }} roles={v.roles_dits} onRetirer={r => setRetirer(x => [...x, r])} />)}</details>}
        {v.le === '' && <p className="text-gray-500">Liste pas encore relevée. L’outil lit le rapport annuel et le document de convocation, et y relève les sociétés que celle-ci nomme elle-même.</p>}
        <div>{dedans.filter(y => !parti(y)).map(y => <Societe key={y.nom} y={y} roles={v.roles_dits} onRetirer={r => setRetirer(x => [...x, r])} />)}</div>
        {dehors.length > 0 && <details><summary className="cursor-pointer text-gray-400">{dehors.length} nommées, hors du calcul</summary>{dehors.map(y => <Societe key={y.nom} y={y} roles={v.roles_dits} />)}</details>}
        {[...retirer.map(x => ['Retirée', x, setRetirer]), ...ajouter.map(x => ['Ajoutée', x, setAjouter])].map(([mot, x, poser], i) => (
          <p key={i} className="text-gray-300">{mot} : {x.nom} — « {x.motif} » <button type="button" className={LIEN} onClick={() => poser(xs => xs.filter(z => z !== x))}>annuler</button></p>
        ))}
        <div className="flex flex-wrap gap-2">
          <input className={INPUT} value={neuf.nom} onChange={e => setNeuf({ ...neuf, nom: e.target.value })} placeholder="Ajouter une société" aria-label="Société à ajouter" />
          <input className={INPUT} value={neuf.motif} onChange={e => setNeuf({ ...neuf, motif: e.target.value })} placeholder="Pourquoi est-elle comparable ?" aria-label="Motif de l’ajout" />
          <button type="button" className={`${BTN} bg-gray-700 hover:bg-gray-600`} disabled={neuf.nom.trim().length < 2 || neuf.motif.trim().length < 3}
            onClick={() => { setAjouter(x => [...x, { nom: neuf.nom.trim(), motif: neuf.motif.trim() }]); setNeuf({ nom: '', motif: '' }) }}>ajouter</button>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <button type="button" className={`${BTN} bg-emerald-700 hover:bg-emerald-600`} disabled={envoi || (!change && v.relue_le !== '') || (v.societes.length === 0 && ajouter.length === 0)} onClick={() => appeler('/relecture', { retirer, ajouter })}>Signer ma relecture</button>
          <button type="button" className={`${BTN} bg-gray-700 hover:bg-gray-600`} disabled={envoi} onClick={() => appeler('/releve', {})}>{v.le ? 'Relever de nouveau' : 'Relever'} (≈ 0,005 $)</button>
          <span className="text-gray-500">{v.le && `Relevée le ${v.le}. `}{v.relue_le ? `Relue par vous le ${v.relue_le}.` : 'Pas encore relue par vous.'}</span>
        </div>
        {err && <p className="text-red-400">{err}</p>}
      </div>
    </CardBody></Card>
  )
}

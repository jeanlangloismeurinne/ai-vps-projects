// Les filtres d'un émetteur, sur la page de l'émetteur (M5 F10) : les cinq filtres de tri (autonomie, dette,
// clauses, qui décide, hors compétence), leur niveau, leur mesure, leurs motifs et leurs pièces — une case
// des comptes avec son document, ou une phrase de document citée mot pour mot avec ses lignes et sa date —,
// votre geste (continuer ou arrêter le dossier) et l'historique des versions classées. Tout vient de
// GET /v2/emetteurs/{e}/filtres ; aucun niveau n'arrête le dossier, seul votre geste « arrêter » le fait.
import { useState, useEffect, useCallback } from 'react'
import { Card, CardHeader, CardBody, Badge, EmptyState } from './index'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8050'

const INPUT = 'w-full rounded-lg bg-gray-950 border border-gray-700 px-3 py-1.5 text-sm text-gray-200 focus:outline-none focus:border-emerald-600'
const BTN = 'px-3 py-1.5 text-xs font-semibold rounded-lg text-white disabled:opacity-50'

// Le niveau d'un filtre, dit comme dans un fonds (affichage seulement ; vocabulaire du contrat).
const NIVEAUX = {
  alerte: { libelle: 'alerte', variant: 'red' },
  a_surveiller: { libelle: 'à surveiller', variant: 'amber' },
  rien_a_signaler: { libelle: 'rien à signaler', variant: 'emerald' },
  non_examine: { libelle: 'non examiné', variant: 'gray' },
  sans_objet: { libelle: 'sans objet', variant: 'gray' },
}
const GENRES_PIECE = { case: 'case des comptes', citation: 'citation', famille: 'famille de comptes', parametre: 'paramètre du fonds' }

const fr = (v, d = 0) => Number(v).toLocaleString('fr-FR', { minimumFractionDigits: d, maximumFractionDigits: d })

function detailDe(data, code) {
  const d = data && data.detail
  if (typeof d === 'string') return d
  if (Array.isArray(d)) return d.map(x => x.msg).join(' ; ')
  return `Refusé (code ${code}).`
}

function Titre({ children }) {
  return <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wide">{children}</h3>
}

// Une valeur de mesure : un montant en dollars se lit en millions, un nombre de mois ou un taux tel quel.
let signe = '$'   // la monnaie des comptes de la société affichée, posée au rendu
function valeurMesure(cle, v) {
  if (v === null || v === undefined || v === '') return '—'
  if (typeof v === 'number') {
    if (/mois/.test(cle)) return `${fr(v, 1)} mois`
    if (/taux|part|hausse|acceleration|ratio|annees/.test(cle)) return fr(v, 2)
    if (Math.abs(v) >= 1e5) return `${fr(v / 1e6)} M${signe}`
    return fr(v, 2)
  }
  if (typeof v === 'boolean') return v ? 'oui' : 'non'
  if (typeof v === 'object') return JSON.stringify(v)
  return String(v)
}

function Mesure({ mesure }) {
  const cles = Object.keys(mesure || {})
  if (cles.length === 0) return null
  return (
    <dl className="grid grid-cols-2 md:grid-cols-3 gap-x-4 gap-y-1 text-xs">
      {cles.map(k => (
        <div key={k} className="flex justify-between gap-2 border-b border-gray-800/60 py-0.5">
          <dt className="text-gray-500">{k.replace(/_/g, ' ')}</dt>
          <dd className="text-gray-200 text-right">{valeurMesure(k, mesure[k])}</dd>
        </div>
      ))}
    </dl>
  )
}

function Piece({ p }) {
  const o = (p.origines && p.origines[0]) || {}
  if (p.genre === 'citation') {
    return (
      <li className="space-y-1">
        <blockquote className="border-l-2 border-sky-700 pl-3 text-xs text-gray-200 italic">« {p.libelle} »</blockquote>
        <p className="text-[11px] text-gray-500 pl-3">
          {o.genre ? `${o.genre} · ` : ''}{o.publie_le ? `publié le ${o.publie_le} · ` : ''}
          {o.lignes ? `lignes ${o.lignes} · ` : ''}{p.periode ? `période ${p.periode} · ` : ''}
          {o.adresse ? <a href={o.adresse} target="_blank" rel="noreferrer" className="text-sky-400 hover:underline">document</a> : 'document sans adresse'}
          {p.valeur !== null && p.valeur !== undefined ? ` · montant relevé ${fr(p.valeur / 1e6)} M${signe}` : ''}
        </p>
      </li>
    )
  }
  return (
    <li className="text-xs text-gray-300">
      <span className="text-gray-500">{GENRES_PIECE[p.genre] || p.genre} :</span> {p.libelle}
      {p.valeur !== null && p.valeur !== undefined ? <> = <span className="text-gray-100">{valeurMesure(p.libelle, p.valeur)}</span></> : ''}
      {p.periode ? <span className="text-gray-500"> · {p.periode}</span> : ''}
      {p.etat ? <span className="text-gray-500"> · {p.etat.replace(/_/g, ' ')}</span> : ''}
      {o.document ? <span className="text-gray-600"> · {o.document}</span> : ''}
    </li>
  )
}

function Filtre({ f }) {
  const n = NIVEAUX[f.niveau] || { libelle: f.niveau, variant: 'gray' }
  return (
    <div className="rounded-xl border border-gray-800 p-3 space-y-2">
      <div className="flex items-center justify-between gap-2">
        <span className="text-sm font-medium text-gray-100">{f.libelle}</span>
        <Badge variant={n.variant}>{n.libelle}</Badge>
      </div>
      {f.raison && <p className="text-xs text-gray-400">{f.raison}</p>}
      {f.motifs && f.motifs.length > 0 && (
        <ul className="list-disc pl-5 text-xs text-gray-300 space-y-0.5">{f.motifs.map((m, i) => <li key={i}>{m}</li>)}</ul>
      )}
      <Mesure mesure={f.mesure} />
      {f.pieces && f.pieces.length > 0 && (
        <details className="text-xs">
          <summary className="cursor-pointer text-gray-500 hover:text-gray-300">{f.pieces.length} pièce(s)</summary>
          <ul className="mt-2 space-y-2">{f.pieces.map((p, i) => <Piece key={i} p={p} />)}</ul>
        </details>
      )}
    </div>
  )
}

// ── Votre geste : continuer ou arrêter le dossier ─────────────────────────────────────────────

function Geste({ vue, emetteur, onFait }) {
  const [motif, setMotif] = useState('')
  const [err, setErr] = useState(null)
  const [envoi, setEnvoi] = useState(false)
  const g = vue.geste_en_vigueur

  const poser = async geste => {
    setEnvoi(true); setErr(null)
    try {
      const r = await fetch(`${API}/v2/emetteurs/${encodeURIComponent(emetteur)}/filtres/geste`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ geste, motif }),
      })
      const data = await r.json().catch(() => null)
      if (!r.ok) { setErr(detailDe(data, r.status)); return }
      setMotif(''); onFait(data)
    } catch (e) { setErr(String(e)) } finally { setEnvoi(false) }
  }

  return (
    <div className="space-y-2">
      <Titre>Votre geste</Titre>
      {g ? (
        <p className="text-xs text-gray-300">
          <Badge variant={g.geste === 'arreter' ? 'red' : 'emerald'}>{g.geste === 'arreter' ? 'dossier arrêté' : 'on continue'}</Badge>{' '}
          par {g.auteur} le {g.le} — « {g.motif} »
          {!g.sur_la_version_en_vigueur && <span className="text-amber-400"> · les filtres ont changé depuis ce geste</span>}
        </p>
      ) : <p className="text-xs text-gray-500">Aucun geste : le dossier continue (aucun filtre n'arrête de lui-même).</p>}
      <textarea className={INPUT} rows={2} value={motif} onChange={e => setMotif(e.target.value)}
        placeholder="Pourquoi (au moins 10 caractères)" />
      <div className="flex gap-2">
        <button className={`${BTN} bg-emerald-700 hover:bg-emerald-600`} disabled={envoi} onClick={() => poser('continuer')}>Continuer</button>
        <button className={`${BTN} bg-red-800 hover:bg-red-700`} disabled={envoi} onClick={() => poser('arreter')}>Arrêter le dossier</button>
      </div>
      {err && <p className="text-xs text-red-400">{err}</p>}
    </div>
  )
}

export default function FiltresEmetteur({ emetteur }) {
  const [vue, setVue] = useState(null)
  const [err, setErr] = useState(null)

  const charger = useCallback(async () => {
    try {
      const r = await fetch(`${API}/v2/emetteurs/${encodeURIComponent(emetteur)}/filtres`)
      const data = await r.json().catch(() => null)
      if (!r.ok) { setErr(detailDe(data, r.status)); return }
      setVue(data); setErr(null)
    } catch (e) { setErr(String(e)) }
  }, [emetteur])
  useEffect(() => { charger() }, [charger])

  const v = vue && vue.version
  const f = v && v.filtres
  signe = (f && f.signe) || '$'
  return (
    <Card>
      <CardHeader title="Filtres de tri"
        subtitle={v ? `Établis le ${v.etabli_le} sur les comptes ${f.comptes_document}${f.lecture_modele ? ` · textes lus le ${f.lecture_le}` : ' · textes non lus'}` : 'Avant d’engager un analyste'}
        action={v ? <Badge variant={v.signales.length ? 'amber' : 'emerald'}>{v.signales.length} signalé(s)</Badge> : null} />
      <CardBody className="space-y-4">
        {err && <p className="text-xs text-red-400">{err}</p>}
        {!err && !vue && <p className="text-sm text-gray-500">Chargement…</p>}
        {vue && !v && <EmptyState title="Aucun filtre établi" description="Les filtres s'établissent au passage du dossier, une fois ses comptes classés." />}
        {v && (
          <>
            <div className="grid md:grid-cols-2 gap-3">{f.filtres.map(x => <Filtre key={x.id} f={x} />)}</div>
            {f.depense && (f.depense.modeles_usd > 0 || f.depense.web_usd > 0) && (
              <p className="text-[11px] text-gray-500">Dépense de lecture : {fr(f.depense.modeles_usd + f.depense.web_usd, 4)} $ ({f.lecture_modele})</p>
            )}
          </>
        )}
        {vue && v && <Geste vue={vue} emetteur={emetteur} onFait={setVue} />}
        {vue && vue.versions.length > 1 && (
          <div className="space-y-1">
            <Titre>Versions classées</Titre>
            <ul className="text-xs text-gray-400">{vue.versions.map(h => (
              <li key={h.empreinte}>{h.etabli_le} · <span className="font-mono text-gray-600">{h.empreinte.slice(0, 12)}</span>{h.empreinte === v.empreinte ? ' · en vigueur' : ''}</li>
            ))}</ul>
          </div>
        )}
      </CardBody>
    </Card>
  )
}

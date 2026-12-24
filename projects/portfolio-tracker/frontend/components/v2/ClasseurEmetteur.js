// Le classeur d'un émetteur, sur la page de l'émetteur (M7 lot 3 : H8, H10, H12 — roadmap/V3/M7-modele-entreprise.md).
// Établi par le code depuis la carte retenue et les comptes, sans modèle : la base calée sur les comptes publiés
// (raccords et ponts), une ligne par source de profit avec sa méthode, la commande de M8 (les hypothèses à remplir,
// triées par poids), les axes de suivi hors somme. Vos gestes (changer de méthode, saisir une hypothèse, la sortir de
// la commande) se voient en aperçu, rejoués par le serveur, avant d'être confirmés ; ils sont rangés au journal et
// rejoués sur chaque classeur refait. Tout vient de GET /v2/emetteurs/{e}/classeur ; rien de payant ne part d'ici.
import { useState, useEffect, useCallback } from 'react'
import { Card, CardHeader, CardBody, Badge, EmptyState } from './index'
import Repli from './Repli'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8050'
const INPUT = 'w-full rounded-lg bg-gray-950 border border-gray-700 px-3 py-1.5 text-sm text-gray-200 focus:outline-none focus:border-emerald-600'
const BTN = 'px-3 py-1.5 text-xs font-semibold rounded-lg text-white disabled:opacity-50'
const LIEN = 'text-xs text-emerald-400 hover:text-emerald-300'

// Le vocabulaire du contrat, dit comme dans un fonds (affichage seulement).
const ORIGINES = {
  publie: { libelle: 'publié', classe: 'text-emerald-300' },
  par_difference: { libelle: 'par différence', classe: 'text-sky-300' },
  difference_de_cumuls: { libelle: 'différence de cumuls', classe: 'text-sky-300' },
  calcule: { libelle: 'calculé', classe: 'text-sky-300' },
  pas_encore_vendu: { libelle: 'pas encore vendu', classe: 'text-gray-500' },
  part_a_estimer: { libelle: 'part à estimer', classe: 'text-amber-300' },
  vide: { libelle: 'à remplir', classe: 'text-amber-300' },
  saisi: { libelle: 'saisi par vous', classe: 'text-violet-300' },
  prevu_par_un_tiers: { libelle: 'prévu par les analystes', classe: 'text-cyan-300' },
}
const RACCORDS = {
  boucle: { libelle: 'boucle', variant: 'emerald' }, ecart: { libelle: 'écart', variant: 'amber' },
  reste_a_repartir: { libelle: 'reste à répartir', variant: 'sky' }, pas_de_total: { libelle: 'pas de total', variant: 'gray' },
}
const SORTS = {
  applique: { libelle: 'appliqué', variant: 'emerald' }, deja_acquis: { libelle: 'déjà acquis', variant: 'gray' },
  conflit: { libelle: 'conflit', variant: 'amber' },
}
const QUALIFS = { propre_au_dossier: 'propre au dossier', cause_de_methode: 'cause de méthode' }
const GESTES = { changer_methode: 'changer de méthode', saisir: 'saisir une hypothèse', hors_commande: 'sortir de la commande' }

const fr = (v, d = 0) => (v === null || v === undefined ? '—'
  : Number(v).toLocaleString('fr-FR', { minimumFractionDigits: d, maximumFractionDigits: d }))
const SIGNES = { USD: '$', EUR: '€', GBP: '£', JPY: '¥' }
let signe = '$'   // la monnaie des comptes de la société affichée, posée au rendu
const montant = v => (v === null || v === undefined ? '—' : `${fr(v / 1e6, Math.abs(v) < 1e8 ? 1 : 0)} M${signe}`)
const k2 = c => `${c[0]}␟${c[1]}`

function detailDe(data, code) {
  const d = data && data.detail
  if (typeof d === 'string') return d
  if (Array.isArray(d)) return d.map(x => x.msg).join(' ; ')
  return `Refusé (code ${code}).`
}

function valeur(c, unite) {
  if (!c || c.central === null || c.central === undefined) return '—'
  const f = x => (unite === '$' ? montant(x) : unite === 'actions' ? `${fr(x / 1e6, 1)} M actions`
    : unite === '%' || unite === '%/an' || (Math.abs(x) <= 1 && unite !== 'année') ? `${fr(x * 100, 1)} %` : fr(x, 2))
  return c.bas !== c.central || c.haut !== c.central ? `${f(c.bas)} / ${f(c.central)} / ${f(c.haut)}` : f(c.central)
}

// ── Les lignes de la société (lot 5) : coûts, besoin en fonds de roulement, trésorerie, actions, flux disponible ──
function Societe({ k, referentiel: ref }) {
  const lignes = k.lignes.filter(l => l.genre === 'cout' || l.genre === 'societe')
  const libVar = v => (ref.variables[v] ? ref.variables[v].libelle : v)
  const unite = v => (ref.variables[v] ? ref.variables[v].unite : '')
  const colLib = id => (id ? id.replace('FY', 'exercice ') : '')
  return (
    <div className="space-y-1">
      {lignes.map(l => {
        const m = l.methodes[l.methodes.length - 1]
        const calc = k.cases.filter(c => c.ligne[0] === l.cle[0] && c.ligne[1] === l.cle[1] && c.central !== null && c.central !== undefined)
        const vides = [...new Set(k.cases.filter(c => c.ligne[0] === l.cle[0] && c.ligne[1] === l.cle[1] && c.origine === 'vide').map(c => c.variable))]
        return (
          <div key={k2(l.cle)} className="border-t border-gray-800 py-1 text-xs">
            <span className="text-gray-200">{l.nom}</span>
            <span className="text-gray-400"> — {m.libelle}</span>
            {m.motif && <span className="text-gray-500"> ({m.motif})</span>}
            {calc.length > 0 && (
              <p className="text-gray-400">
                {calc.map((c, i) => (
                  <span key={i} className="mr-3" title={c.formule}>
                    {libVar(c.variable)}{c.colonne ? ` ${colLib(c.colonne)}` : ''} : <span className={c.origine === 'prevu_par_un_tiers' ? 'text-cyan-300' : 'text-sky-300'}>{valeur(c, unite(c.variable))}</span>
                    {c.origine === 'prevu_par_un_tiers' && <span className="text-gray-500"> ({c.formule})</span>}
                  </span>
                ))}
              </p>
            )}
            {vides.length > 0 && <p className="text-amber-300/80">à remplir : {vides.map(libVar).join(', ')}</p>}
            {l.cle[1] === 'reperes' && k.cases.filter(c => c.ligne[1] === 'reperes' && c.origine === 'vide' && c.formule).slice(0, 1).map((c, i) => (
              <p key={i} className="text-gray-500">{libVar(c.variable)} : {c.formule}</p>
            ))}
          </div>
        )
      })}
    </div>
  )
}

// ── La base : lignes de revenus × colonnes publiées, raccords et ponts ──────────────────────────
function Base({ k, nomDe, referentiel: ref }) {
  const cols = k.colonnes.filter(c => c.genre !== 'projection')
  const lignes = k.lignes.filter(l => l.genre === 'revenu')
  const vb = ref.variable_de_base
  const cas = {}
  k.cases.forEach(c => { if (c.variable === vb) cas[`${k2(c.ligne)}|${c.colonne}`] = c })
  const rac = {}
  k.raccords.forEach(r => { rac[r.colonne] = r })
  if (!cols.length) return <p className="text-sm text-amber-300">Pas de base : {k.raison}</p>
  return (
    <div className="space-y-3">
      <div className="overflow-x-auto">
        <table className="w-full text-xs">
          <thead><tr className="text-gray-500">
            <th className="text-left py-1 pr-3">Ligne</th>
            {cols.map(c => <th key={c.id} className="text-right py-1 px-2 whitespace-nowrap">{c.libelle}</th>)}
          </tr></thead>
          <tbody>
            {lignes.map(l => (
              <tr key={k2(l.cle)} className="border-t border-gray-800">
                <td className="py-1 pr-3 text-gray-200" style={{ paddingLeft: `${l.niveau * 14}px` }}>{l.nom}</td>
                {cols.map(c => {
                  const x = cas[`${k2(l.cle)}|${c.id}`]
                  const o = x ? ORIGINES[x.origine] || { libelle: x.origine, classe: '' } : null
                  return (
                    <td key={c.id} className="py-1 px-2 text-right whitespace-nowrap" title={x ? (x.formule || o.libelle) : ''}>
                      {x ? <><span className="text-gray-200">{valeur(x, '$')}</span>{' '}<span className={`text-[10px] ${o.classe}`}>{o.libelle}</span></> : ''}
                    </td>
                  )
                })}
              </tr>
            ))}
            <tr className="border-t border-gray-600 font-semibold">
              <td className="py-1 pr-3 text-gray-300">Total publié</td>
              {cols.map(c => {
                const r = rac[c.id]
                return (
                  <td key={c.id} className="py-1 px-2 text-right whitespace-nowrap">
                    {r ? <><span className="text-gray-200">{montant(r.total)}</span>{' '}<Badge variant={(RACCORDS[r.statut] || {}).variant || 'gray'}>{(RACCORDS[r.statut] || {}).libelle || r.statut}</Badge></> : '—'}
                  </td>
                )
              })}
            </tr>
          </tbody>
        </table>
      </div>
      {k.raccords.filter(r => r.detail).map(r => <p key={r.colonne} className="text-xs text-gray-400">{r.colonne} : {r.detail}</p>)}
      {k.contraintes.length > 0 && (
        <div className="text-xs text-gray-400 space-y-0.5">
          <p className="text-gray-500">Parts à estimer, jamais réparties par le code :</p>
          {k.contraintes.map((c, i) => (
            <p key={i}>{c.colonne} — sous « {c.parent ? nomDe(c.parent) : 'le total'} » : {c.parts.map(nomDe).join(', ')} = {montant(c.montant)}</p>
          ))}
        </div>
      )}
      {k.ponts.length > 0 && (
        <div className="text-xs text-gray-400 space-y-0.5">
          <p className="text-gray-500">Ponts (la colonne n'est publiée que dans un autre découpage) :</p>
          {k.ponts.map((p, i) => <p key={i}>{p.colonne} — {p.montants.map(m => `${m[1]} ${montant(m[2])}`).join(' ; ')}</p>)}
        </div>
      )}
    </div>
  )
}

// ── Le formulaire d'un geste : aperçu rejoué par le serveur, puis confirmation qualifiée ─────────
function FormulaireGeste({ emetteur, vue, brouillon, onAnnuler, onFait }) {
  const ref = vue.referentiel
  const [motif, setMotif] = useState('')
  const [qualif, setQualif] = useState('')
  const [champs, setChamps] = useState({ methode: '', colonne: (brouillon.colonnes || [''])[0], bas: '', central: '', haut: '' })
  const [apercu, setApercu] = useState(null)
  const [erreur, setErreur] = useState('')
  const [envoi, setEnvoi] = useState(false)

  const geste = () => {
    const g = { genre: brouillon.genre, ligne: brouillon.ligne, motif }
    if (brouillon.genre === 'changer_methode') g.methode = champs.methode
    if (brouillon.genre !== 'changer_methode') g.variable = brouillon.variable
    if (brouillon.genre === 'saisir') {
      g.colonne = champs.colonne
      ;['bas', 'central', 'haut'].forEach(x => { g[x] = Number(String(champs[x]).replace(',', '.')) })
    }
    return g
  }
  const poster = async (chemin, corps) => {
    const r = await fetch(`${API}/v2/emetteurs/${encodeURIComponent(emetteur)}/classeur${chemin}`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corps),
    })
    const d = await r.json().catch(() => ({}))
    if (!r.ok) throw new Error(detailDe(d, r.status))
    return d
  }
  const voir = async () => {
    setErreur(''); setApercu(null)
    try { setApercu(await poster('/apercu', { classeur: vue.cle, gestes: [geste()] })) } catch (e) { setErreur(e.message) }
  }
  const confirmer = async () => {
    setErreur(''); setEnvoi(true)
    try { onFait(await poster('/gestes', { classeur: vue.cle, geste: geste(), qualification: qualif })) } catch (e) { setErreur(e.message) }
    setEnvoi(false)
  }
  const sort = apercu && apercu.sorts_en_cours && apercu.sorts_en_cours[0]
  const avant = vue.classeur.commande.length
  const apres = apercu ? apercu.classeur.commande.length : null
  const catalogue = (ref.methodes[brouillon.genre_ligne] || []).filter(m => m.id !== brouillon.methode_actuelle)
  const libVar = v => (ref.variables[v] || {}).libelle || v

  return (
    <div className="rounded-lg border border-emerald-800 bg-gray-950/60 p-3 space-y-2">
      <p className="text-sm text-gray-200">
        <span className="font-semibold">{GESTES[brouillon.genre]}</span> — {brouillon.nom}
        {brouillon.variable ? <> · {libVar(brouillon.variable)}</> : null}
      </p>
      {brouillon.genre === 'changer_methode' && (
        <select className={INPUT} value={champs.methode} onChange={e => setChamps({ ...champs, methode: e.target.value })}>
          <option value="">— méthode —</option>
          {catalogue.map(m => <option key={m.id} value={m.id}>{m.libelle} ({m.moteurs.map(libVar).join(', ')})</option>)}
        </select>
      )}
      {brouillon.genre === 'saisir' && (
        <div className="grid grid-cols-4 gap-2">
          <select className={INPUT} value={champs.colonne} onChange={e => setChamps({ ...champs, colonne: e.target.value })}>
            {(brouillon.colonnes || []).map(c => <option key={c} value={c}>{c || 'sans période'}</option>)}
          </select>
          {['bas', 'central', 'haut'].map(x => (
            <input key={x} className={INPUT} placeholder={x} value={champs[x]} onChange={e => setChamps({ ...champs, [x]: e.target.value })} />
          ))}
        </div>
      )}
      <textarea className={INPUT} rows={2} placeholder={`Motif (au moins ${ref.motif_min} caractères)`} value={motif} onChange={e => setMotif(e.target.value)} />
      <div className="flex flex-wrap items-center gap-2">
        <button type="button" className={`${BTN} bg-gray-700 hover:bg-gray-600`} onClick={voir}>Aperçu</button>
        <select className="rounded-lg bg-gray-950 border border-gray-700 px-2 py-1 text-xs text-gray-200" value={qualif} onChange={e => setQualif(e.target.value)}>
          <option value="">— qualification —</option>
          {ref.qualifications.map(q => <option key={q} value={q}>{QUALIFS[q] || q}</option>)}
        </select>
        <button type="button" className={`${BTN} bg-emerald-700 hover:bg-emerald-600`} disabled={!sort || sort.sort !== 'applique' || !qualif || envoi} onClick={confirmer}>Confirmer</button>
        <button type="button" className={LIEN} onClick={onAnnuler}>abandonner</button>
      </div>
      {sort && (
        <div className="text-xs text-gray-300 space-y-0.5">
          <p>Aperçu : <Badge variant={(SORTS[sort.sort] || {}).variant || 'gray'}>{(SORTS[sort.sort] || {}).libelle || sort.sort}</Badge>{sort.motif ? ` — ${sort.motif}` : ''}</p>
          <p>Commande de M8 : {avant} → {apres} hypothèse(s) à remplir.</p>
        </div>
      )}
      {erreur && <p className="text-xs text-red-400">{erreur}</p>}
    </div>
  )
}

// ── L'écran ───────────────────────────────────────────────────────────────────────────────────────
export default function ClasseurEmetteur({ emetteur }) {
  const [vue, setVue] = useState(null)
  const [erreur, setErreur] = useState('')
  const [brouillon, setBrouillon] = useState(null)

  const charger = useCallback(async () => {
    setErreur('')
    try {
      const r = await fetch(`${API}/v2/emetteurs/${encodeURIComponent(emetteur)}/classeur`)
      const d = await r.json()
      if (!r.ok) throw new Error(detailDe(d, r.status))
      setVue(d)
    } catch (e) { setErreur(e.message) }
  }, [emetteur])
  useEffect(() => { charger() }, [charger])

  const annuler = async rang => {
    const motif = window.prompt(`Motif de l'annulation (au moins ${vue.referentiel.motif_min} caractères) :`)
    if (!motif) return
    const r = await fetch(`${API}/v2/emetteurs/${encodeURIComponent(emetteur)}/classeur/annulation`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ rang, motif }),
    })
    const d = await r.json().catch(() => ({}))
    if (!r.ok) setErreur(detailDe(d, r.status)); else setVue(d)
  }

  if (erreur && !vue) return <p className="text-sm text-red-400">{erreur}</p>
  if (!vue) return <p className="text-sm text-gray-500">Chargement du classeur…</p>
  const k = vue.classeur
  signe = SIGNES[k.monnaie] || k.monnaie || '$'
  const ref = vue.referentiel
  const libVar = v => (ref.variables[v] || {}).libelle || v
  const noms = {}
  if (k) k.lignes.forEach(l => { noms[k2(l.cle)] = l.nom })
  const nomDe = c => noms[k2(c)] || c.filter(Boolean).join(' × ')
  const parents = new Set(k ? k.lignes.filter(l => l.parent).map(l => k2(l.parent)) : [])
  const fait = d => { setVue(d); setBrouillon(null) }
  const journal = vue.journal || []

  return (
    <Card>
      <CardHeader title="Classeur de l'entreprise"
        subtitle={k ? `établi le ${vue.le} · ${k.lignes.filter(l => l.genre === 'revenu').length} ligne(s) de revenus · ${k.commande.length} hypothèse(s) à remplir par M8 · ${vue.corrections_de_la_carte} correction(s) de la carte rejouée(s)` : 'pas encore établi'} />
      <CardBody className="space-y-4">
        {!k && <EmptyState title="Classeur pas encore établi" description={vue.attente || vue.erreur || ''} />}
        {erreur && <p className="text-xs text-red-400">{erreur}</p>}
        {brouillon && k && <FormulaireGeste emetteur={emetteur} vue={vue} brouillon={brouillon} onAnnuler={() => setBrouillon(null)} onFait={fait} />}
        {k && (
          <>
            <Repli niveau={2} ouvert titre="Base calée sur les comptes publiés" resume={`${k.raccords.length} colonne(s)`}>
              <Base k={k} nomDe={nomDe} referentiel={ref} />
            </Repli>
            <Repli niveau={2} titre="Lignes de la société — coûts, trésorerie, actions, flux disponible, repères" resume={`${k.lignes.filter(l => l.genre !== 'revenu').length}`}>
              <Societe k={k} referentiel={ref} />
            </Repli>
            <Repli niveau={2} ouvert titre="Lignes et méthodes" resume={`${k.lignes.length}`}>
              <div className="space-y-1">
                {k.lignes.map(l => {
                  const m = l.methodes[l.methodes.length - 1]
                  return (
                    <div key={k2(l.cle)} className="flex items-start justify-between gap-2 border-t border-gray-800 py-1" style={{ paddingLeft: `${l.niveau * 14}px` }}>
                      <div className="text-xs">
                        <span className="text-gray-200">{l.nom}</span>
                        {l.statut && <span className="text-gray-500"> · {l.statut.replaceAll('_', ' ')}</span>}
                        <span className="text-gray-400"> — {m.libelle}</span>
                        {m.moteurs.length > 0 && <span className="text-gray-500"> ({m.moteurs.map(libVar).join(', ')})</span>}
                        {m.origine !== 'gabarit' && <span className="text-violet-300"> · {m.origine === 'geste' ? `changée par vous : ${m.motif}` : m.origine}</span>}
                        {l.methodes.length > 1 && <span className="text-gray-600"> · avant : {l.methodes.slice(0, -1).map(x => x.libelle).join(' → ')}</span>}
                        {l.rappels.length > 0 && <p className="text-gray-600">rappels : {l.rappels.join(', ')}</p>}
                      </div>
                      {!parents.has(k2(l.cle)) && (ref.methodes[l.genre] || []).some(x => x.id === m.id) && (
                        <button type="button" className={LIEN} onClick={() => setBrouillon({ genre: 'changer_methode', ligne: l.cle, nom: l.nom, genre_ligne: l.genre, methode_actuelle: m.id })}>changer de méthode</button>
                      )}
                    </div>
                  )
                })}
              </div>
            </Repli>
            <Repli niveau={2} ouvert titre="Commande de M8 — hypothèses à remplir, par poids" resume={`${k.commande.length}`}>
              <div className="space-y-1">
                {k.commande.map((c, i) => (
                  <div key={i} className="flex items-start justify-between gap-2 border-t border-gray-800 py-1 text-xs">
                    <div>
                      <span className="text-gray-500 mr-2">{c.poids === null ? 'poids ?' : `${c.au_plus ? '≤ ' : ''}${fr(c.poids * 100, 1)} %`}</span>
                      <span className="text-gray-200">{nomDe(c.ligne)}</span>
                      <span className="text-gray-400"> · {libVar(c.variable)}</span>
                      <span className="text-gray-600"> · {c.colonnes.length} case(s)</span>
                      {c.trianguler && <span className="text-sky-300"> · à trianguler (deux méthodes)</span>}
                      {c.debats.length > 0 && <p className="text-amber-300/80">débat : {c.debats.join(' · ')}</p>}
                    </div>
                    <div className="flex gap-3 shrink-0">
                      <button type="button" className={LIEN} onClick={() => setBrouillon({ genre: 'saisir', ligne: c.ligne, nom: nomDe(c.ligne), variable: c.variable, colonnes: c.colonnes })}>saisir</button>
                      <button type="button" className={LIEN} onClick={() => setBrouillon({ genre: 'hors_commande', ligne: c.ligne, nom: nomDe(c.ligne), variable: c.variable })}>hors commande</button>
                    </div>
                  </div>
                ))}
              </div>
            </Repli>
            {k.cases.some(c => c.origine === 'saisi') && (
              <Repli niveau={2} titre="Vos saisies" resume={`${k.cases.filter(c => c.origine === 'saisi').length}`}>
                {k.cases.filter(c => c.origine === 'saisi').map((c, i) => (
                  <p key={i} className="text-xs text-gray-300">{nomDe(c.ligne)} · {libVar(c.variable)} · {c.colonne || 'sans période'} : <span className="text-violet-300">{valeur(c, (ref.variables[c.variable] || {}).unite)}</span> — {c.formule}</p>
                ))}
              </Repli>
            )}
            {k.suivis.length > 0 && (
              <Repli niveau={2} titre="Axes de suivi (hors somme)" resume={`${k.suivis.length}`}>
                {k.suivis.map((s, i) => (
                  <p key={i} className="text-xs text-gray-300">{s.nom} <span className="text-gray-500">({s.angle})</span> : {s.parametre} — informe {s.lignes.map(nomDe).join(', ') || 'le classeur'}</p>
                ))}
              </Repli>
            )}
            {k.ecartes.length > 0 && (
              <Repli niveau={2} titre="Écartés par la carte (jamais comptés)" resume={`${k.ecartes.length}`}>
                {k.ecartes.map((e, i) => <p key={i} className="text-xs text-gray-400">{e[0]} — {e[1]}</p>)}
              </Repli>
            )}
            {k.signaux.length > 0 && (
              <Repli niveau={2} titre="Signaux et réserves" resume={`${k.signaux.length}`}>
                {k.signaux.map((s, i) => <p key={i} className={`text-xs ${s.includes('conflit') ? 'text-amber-300' : 'text-gray-400'}`}>{s}</p>)}
              </Repli>
            )}
          </>
        )}
        <Repli niveau={2} titre="Vos gestes (journal)" resume={`${journal.length}`} ouvert={journal.length > 0}>
          {journal.length === 0 && <p className="text-xs text-gray-500">Aucun geste.</p>}
          {journal.map(j => (
            <div key={j.rang} className="flex items-start justify-between gap-2 border-t border-gray-800 py-1 text-xs">
              <div className={j.en_vigueur || j.annule ? '' : 'opacity-50'}>
                <span className="text-gray-500 mr-2">#{j.rang} · {j.le}</span>
                {j.geste ? (
                  <>
                    <span className="text-gray-200">{GESTES[j.geste.genre]}</span>
                    <span className="text-gray-400"> — {nomDe(j.geste.ligne)}{j.geste.variable ? ` · ${libVar(j.geste.variable)}` : ''}{j.geste.methode ? ` → ${j.geste.methode}` : ''}{j.geste.genre === 'saisir' ? ` · ${j.geste.colonne || 'sans période'} : ${j.geste.bas} / ${j.geste.central} / ${j.geste.haut}` : ''}</span>
                    <span className="text-gray-500"> · {QUALIFS[j.qualification] || j.qualification} · « {j.geste.motif} »</span>
                    {j.sort && <> <Badge variant={(SORTS[j.sort.sort] || {}).variant || 'gray'}>{(SORTS[j.sort.sort] || {}).libelle}</Badge>{j.sort.motif ? <span className="text-amber-300"> {j.sort.motif}</span> : null}</>}
                    {j.annule_par && <span className="text-gray-500"> · annulé (#{j.annule_par})</span>}
                  </>
                ) : <span className="text-gray-400">annulation du geste #{j.annule} — « {j.motif_annulation} »</span>}
              </div>
              {j.en_vigueur && <button type="button" className={LIEN} onClick={() => annuler(j.rang)}>annuler</button>}
            </div>
          ))}
        </Repli>
      </CardBody>
    </Card>
  )
}

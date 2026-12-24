// La carte des sources de profit d'un émetteur, sur la page de l'émetteur (M6 lot 3c : G7, G10 ; contrat 2.0.0 au
// lot 4b). Ses MÉTIERS (prévus par produits, par sous-marchés publiés ou en bloc), les LIGNES qui en découlent, puis
// l'inventaire : chaque élément (produit, molécule, accord) × le marché qu'il vise, son statut et la décision que la
// structure en tire ; chaque phrase citée se montre à sa place dans le document, ses lignes surlignées, avec sa page
// et ce que vaut sa source aujourd'hui. Puis : la couverture des listes de la société, la relecture indépendante, les
// débats proposés avec leur point d'arrivée (avant / après), les axes de suivi (contrat 2.1.0), et votre validation
// (carte + débats + axes retenus, en un lot). Lot 5a (2026-12-19) : le tableau des lignes et vos corrections
// (journal qualifié, rejoué par le serveur), les corrections précédentes en conflit à trancher, la mesure.
// Tout vient de GET /v2/emetteurs/{e}/carte ; rien de payant ne part d'ici.
import { useState, useEffect, useCallback } from 'react'
import { Card, CardHeader, CardBody, Badge, EmptyState } from './index'
import Repli from './Repli'
import TableauLignes, { geste, versServeur, QUALIFS } from './TableauLignes'
import ConseilDecoupage from './ConseilDecoupage'
import ChatCarte from './ChatCarte'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8050'

const INPUT = 'w-full rounded-lg bg-gray-950 border border-gray-700 px-3 py-1.5 text-sm text-gray-200 focus:outline-none focus:border-emerald-600'
const BTN = 'px-3 py-1.5 text-xs font-semibold rounded-lg text-white disabled:opacity-50'

// Le vocabulaire du contrat, dit comme dans un fonds (affichage seulement).
const STATUTS = {
  vendu: { libelle: 'vendu', variant: 'emerald' },
  en_developpement: { libelle: 'en développement', variant: 'sky' },
  accord_non_conclu: { libelle: 'accord non conclu', variant: 'amber' },
  plateforme: { libelle: 'plateforme', variant: 'gray' },
}
const TRAITEMENTS = {
  ligne_propre: 'ligne propre', plateforme: 'plateforme', dans_son_metier: 'dans son métier', fondu: 'fondu dans ses lignes',
}
const STATUTS_METIER = { vendu: 'vendu', en_construction: 'en construction', candidat: 'candidat' }
const DECOUPAGES = { produits: 'par produits', sous_marches: 'par sous-marchés publiés', bloc: 'en bloc' }
const NATURES = {
  oubli: 'oubli', marche_non_soutenu: 'marché non soutenu par sa pièce',
  double_compte: 'compté deux fois', classement: 'classement contraire aux règles',
}

const fr = (v, d = 0) => Number(v).toLocaleString('fr-FR', { minimumFractionDigits: d, maximumFractionDigits: d })
const cle = (nom, marche) => `${nom}␟${marche || ''}`

function detailDe(data, code) {
  const d = data && data.detail
  if (typeof d === 'string') return d
  if (Array.isArray(d)) return d.map(x => x.msg).join(' ; ')
  return `Refusé (code ${code}).`
}

// Où se trouve aujourd'hui une ligne qu'un débat désigne : ligne du futur modèle, ou élément de l'inventaire avec son
// métier et sa décision. Affichage seulement.
function ouEst(l, c, carte) {
  const nom = l[0] + (l[1] ? ` × ${l[1]}` : '')
  const k = (c.lignes || []).find(x => x.cle && cle(x.cle[0], x.cle[1]) === cle(l[0], l[1]))
  if (k) return `${nom} — ligne du futur modèle : ${k.description}`
  const i = (c.cles || []).findIndex(x => x && cle(x[0], x[1]) === cle(l[0], l[1]))
  const e = i >= 0 ? (carte.elements || [])[i] : null
  if (e) return `${nom} — élément de l'inventaire, métier « ${e.metier || 'aucun'} », ${TRAITEMENTS[e.traitement] || 'sans décision'}`
  return `${nom} — introuvable dans la carte`
}

// Le nom lisible d'une clé : la ligne du tableau, sinon l'élément de l'inventaire.
function nomDe(k, c, carte) {
  const r = (c.arbre || []).find(x => cle(x.cle[0], x.cle[1]) === cle(k[0], k[1]))
  if (r) return r.nom
  const i = (c.cles || []).findIndex(x => x && cle(x[0], x[1]) === cle(k[0], k[1]))
  const e = i >= 0 ? (carte.elements || [])[i] : null
  return e ? `${e.nom}${e.marche ? ` × ${e.marche}` : ''}` : `${k[0]}${k[1] ? ` × ${k[1]}` : ''}`
}

const GESTES = {
  fondre: (g, n) => `fondre « ${n(g.ligne)} » dans « ${n(g.vers)} »`,
  scinder: (g, n) => `scinder « ${n(g.ligne)} » en ${g.noms.map(x => `« ${x} »`).join(', ')}`,
  creer: (g, n) => `faire de « ${n(g.ligne)} » une ligne sous « ${n(g.vers)} »`,
  deplacer: (g, n) => g.vers ? `déplacer « ${n(g.ligne)} » sous « ${n(g.vers)} »` : `remonter « ${n(g.ligne)} » au premier niveau`,
  renommer: (g, n) => `renommer « ${n(g.ligne)} » en « ${g.noms[0]} »`,
  decouper: (g, n) => g.noms.length ? `découper « ${n(g.ligne)} » en ${g.noms.map(x => `« ${x} »`).join(', ')}` : `tenir « ${n(g.ligne)} » en un bloc`,
  retirer: (g, n) => `retirer « ${n(g.ligne)} » du tableau`,
  suivre: (g, n) => `suivre « ${g.noms[0]} » en axe de suivi pour « ${n(g.ligne)} » (les lignes ne changent pas)`,
}

// Le point d'arrivée d'un débat (contrat 2.1.0) : les gestes en mots, puis le tableau avant / après, calculé par le
// serveur (le code applique les gestes à une copie des lignes). En vert ce qui apparaît, barré ce qui disparaît.
function Arrivee({ d, arrivee, c, carte }) {
  const n = k => nomDe(k, c, carte)
  if (!d.arrivee || !d.arrivee.length || !arrivee) return <p className="text-amber-400/80">Point d'arrivée : non décrit (carte relevée avant le contrat 2.1.0).</p>
  const avant = c.arbre || []
  const noms = t => new Set(t.map(r => `${r.niveau}␟${r.nom}`))
  const nAvant = noms(avant), nApres = noms(arrivee.lignes || [])
  const Col = ({ titre, rangs, autre, classe }) => (
    <div className="flex-1 min-w-0">
      <p className="text-gray-500 mb-0.5">{titre}</p>
      <ul>{rangs.map((r, i) => {
        const change = !autre.has(`${r.niveau}␟${r.nom}`)
        return <li key={i} style={{ paddingLeft: `${r.niveau * 14}px` }}
          className={change ? classe : r.niveau === 0 ? 'text-gray-200' : 'text-gray-400'}>{r.nom}</li>
      })}</ul>
    </div>
  )
  return (
    <div className="space-y-1">
      <p className="text-gray-500">Point d'arrivée proposé :</p>
      <ol className="list-decimal pl-4 text-gray-300">{d.arrivee.map((g, i) => <li key={i}>{(GESTES[g.genre] || (() => g.genre))(g, n)}</li>)}</ol>
      {arrivee.lignes
        ? <div className="flex gap-4 rounded border border-gray-800 p-2">
            <Col titre="Aujourd'hui" rangs={avant} autre={nApres} classe="text-red-400 line-through" />
            <Col titre="Après" rangs={arrivee.lignes} autre={nAvant} classe="text-emerald-400 font-semibold" />
          </div>
        : <p className="text-amber-400">Ne s'applique plus aux lignes : {arrivee.motif}</p>}
    </div>
  )
}

function Titre({ children }) {
  return <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wide">{children}</h3>
}

// Ce que vaut la source aujourd'hui (M3) : admise ou non, son niveau, une révocation signalée.
function ValeurSource({ v }) {
  if (!v) return <Badge variant="red">source non qualifiée</Badge>
  if (v.revoquee_le) return <Badge variant="red">source révoquée le {v.revoquee_le}</Badge>
  return <Badge variant={v.admise ? 'emerald' : 'amber'}>{v.admise ? `source admise${v.niveau ? ` · ${v.niveau}` : ''}` : 'source non admise'}</Badge>
}

// Une phrase citée : à sa place dans le document, ses lignes surlignées.
function Piece({ p, ecran }) {
  const o = p.origines || {}
  const x = (ecran || {})[o.piece] || null
  const [ouvert, setOuvert] = useState(false)
  const pages = x && x.pages ? (x.pages.debut === x.pages.fin ? `page ${x.pages.debut}` : `pages ${x.pages.debut}-${x.pages.fin}`) : ''
  return (
    <li className="space-y-1">
      <blockquote className="border-l-2 border-sky-700 pl-3 text-xs text-gray-200 italic">« {p.libelle} »</blockquote>
      <div className="pl-3 flex flex-wrap items-center gap-2 text-[11px] text-gray-500">
        {o.genre && <span>{o.genre.replace(/_/g, ' ')}</span>}
        {o.publie_le && <span>publié le {o.publie_le}</span>}
        {o.lignes && <span>lignes {o.lignes}</span>}
        {pages && <span className="text-gray-300">{pages}</span>}
        {x && <ValeurSource v={x.valeur} />}
        {o.adresse ? <a href={o.adresse} target="_blank" rel="noreferrer" className="text-sky-400 hover:underline">document</a> : <span>document sans adresse</span>}
        {x && x.contexte && x.contexte.length > 0 && (
          <button className="text-sky-400 hover:underline" onClick={() => setOuvert(!ouvert)}>
            {ouvert ? 'masquer le passage' : 'voir dans le document'}
          </button>
        )}
      </div>
      {x && x.manque && <p className="pl-3 text-[11px] text-red-400">{x.manque}</p>}
      {x && x.note_page && <p className="pl-3 text-[11px] text-amber-400">{x.note_page}</p>}
      {x && x.valeur && !x.valeur.admise && <p className="pl-3 text-[11px] text-amber-400">{x.valeur.motif}</p>}
      {ouvert && x && (
        <div className="ml-3 rounded-lg border border-gray-800 bg-gray-950 p-2 font-mono text-[11px] leading-5 overflow-x-auto">
          {x.contexte.map(l => (
            <div key={l.n} className={`flex gap-3 ${l.citee ? 'bg-amber-900/40 text-amber-100' : 'text-gray-500'}`}>
              <span className="w-10 shrink-0 text-right text-gray-600 select-none">{l.n}</span>
              <span className="whitespace-pre-wrap">{l.texte}</span>
            </div>
          ))}
          {x.lignes_coupees && <p className="text-gray-500 mt-1">… la citation continue au-delà (coupée à l'écran)</p>}
          {x.autres_lignes && x.autres_lignes.length > 0 && (
            <p className="text-gray-500 mt-1">Le même texte figure aussi lignes {x.autres_lignes.join(', ')}.</p>
          )}
        </div>
      )}
    </li>
  )
}

function Pieces({ pieces, ecran }) {
  if (!pieces || pieces.length === 0) return null
  return (
    <details className="text-xs">
      <summary className="cursor-pointer text-gray-500 hover:text-gray-300">{pieces.length} pièce(s)</summary>
      <ul className="mt-2 space-y-3">{pieces.map((p, i) => <Piece key={i} p={p} ecran={ecran} />)}</ul>
    </details>
  )
}

function Element({ e, ecran, remarques }) {
  const s = STATUTS[e.statut] || { libelle: e.statut, variant: 'gray' }
  return (
    <div className="rounded-xl border border-gray-800 p-3 space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-sm font-medium text-gray-100">
          {e.nom}{e.marche ? <span className="text-gray-400"> × {e.marche}</span> : <span className="text-gray-600"> × marché non nommé</span>}
        </span>
        <span className="flex gap-1">
          <Badge variant={s.variant}>{s.libelle}</Badge>
          {TRAITEMENTS[e.traitement] ? <Badge variant={e.traitement === 'ligne_propre' ? 'emerald' : 'gray'}>{TRAITEMENTS[e.traitement]}</Badge>
            : <Badge variant="amber">{e.traitement ? e.traitement.replace(/_/g, ' ') : 'sans décision'}</Badge>}
        </span>
      </div>
      <div className="text-xs text-gray-400 flex flex-wrap gap-x-4 gap-y-1">
        <span>Origine : {e.origine === 'non_dit' ? 'non dite' : e.origine}</span>
        {e.stade && <span>Stade : {e.stade}</span>}
        <span>Métier : {e.metier || <span className="text-amber-400">aucun</span>}</span>
        {e.autres_noms && e.autres_noms.length > 0 && <span>Autres noms : {e.autres_noms.join(' · ')}</span>}
        {e.motif && <span>Décision : {e.motif}</span>}
      </div>
      {remarques.length > 0 && (
        <ul className="text-xs text-amber-300 space-y-0.5">
          {remarques.map((r, i) => <li key={i}>Relecteur — {NATURES[r.nature] || r.nature} : {r.motif}</li>)}
        </ul>
      )}
      <Pieces pieces={e.pieces} ecran={ecran} />
    </div>
  )
}

function Metier({ m, ecran }) {
  const pieces = [...(m.piece ? [m.piece] : []), ...(m.sous_marches || []).filter(x => x.piece).map(x => x.piece)]
  return (
    <div className="rounded-xl border border-gray-700 p-3 space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-sm font-semibold text-gray-100">{m.nom}</span>
        <span className="flex gap-1">
          <Badge variant={m.statut === 'vendu' ? 'emerald' : 'amber'}>{STATUTS_METIER[m.statut] || m.statut}</Badge>
          <Badge variant="gray">{DECOUPAGES[m.decoupage] || m.decoupage}</Badge>
        </span>
      </div>
      <div className="text-xs text-gray-400 flex flex-wrap gap-x-4 gap-y-1">
        <span>{m.origine === 'plancher' ? 'segment des comptes, ajouté par le code' : m.origine === 'pages_produits' ? 'métier candidat (pages de produits)' : 'lu dans les documents'}</span>
        {m.segments && m.segments.length > 0 && <span>Segments : {m.segments.join(' · ')}</span>}
        {m.anciens_noms && m.anciens_noms.length > 0 && <span>Anciens noms : {m.anciens_noms.join(' · ')}</span>}
        {m.sous_marches && m.sous_marches.length > 0 && <span>Sous-marchés : {m.sous_marches.map(x => x.nom).join(' · ')}</span>}
      </div>
      {m.motif && <p className="text-xs text-gray-500">{m.motif}</p>}
      <Pieces pieces={pieces} ecran={ecran} />
    </div>
  )
}

function Listes({ listes, ecran }) {
  if (!listes || listes.length === 0) return null
  const non = listes.filter(l => !l.couvert_par || l.couvert_par.length === 0)
  return (
    <div className="space-y-2">
      <Titre>Ce que la société énumère, et ce qui le couvre</Titre>
      <p className="text-xs text-gray-400">
        {listes.length} élément(s) des listes de la société ·{' '}
        {non.length === 0 ? <span className="text-emerald-400">tous couverts par la carte</span>
          : <span className="text-red-400">{non.length} non couvert(s)</span>}
      </p>
      <ul className="text-xs space-y-2">
        {listes.map((l, i) => (
          <li key={i} className="space-y-1">
            <span className={l.couvert_par && l.couvert_par.length ? 'text-gray-300' : 'text-red-400'}>
              {l.nom}
            </span>
            <span className="text-gray-500">
              {' '}· {l.source === 'segment_publie' ? `segment publié ${l.membre}${l.axe ? ` (axe ${l.axe})` : ''}` : 'liste écrite par la société'}
              {' '}· {l.couvert_par && l.couvert_par.length
                ? `couvert par ${l.couvert_par.map(c => c[0] + (c[1] ? ` × ${c[1]}` : '')).join(', ')}`
                : 'NON COUVERT'}
            </span>
            {l.piece && <ul className="mt-1"><Piece p={l.piece} ecran={ecran} /></ul>}
          </li>
        ))}
      </ul>
    </div>
  )
}

// ── Votre validation : la carte vue et les débats retenus, en un lot ─────────────────────────────

// Lot C ter : sur une carte relevée après votre validation, d'où vient la pièce d'une proposition (posé par le serveur).
function Marque({ nouveau }) {
  if (nouveau === true) return <p className="text-emerald-400">document nouveau (non lu par la carte validée)</p>
  if (nouveau === false) return <p className="text-gray-500">déjà lu par la carte validée</p>
  return null
}

function Validation({ vue, emetteur, onFait, journal, conflits, abandons }) {
  const c = vue.carte
  const carte = c.carte
  const regles = vue.regles_validation || { motif_min: 1, debats_min: 1, debats_max: 3 }
  const proposes = carte.debats || []
  // Lot C ter : sur une carte relevée depuis votre validation, vos axes et débats retenus sont reconduits — cochés
  // d'avance (décocher = abandonner) ; une ligne disparue : décoché, motif nommé. Les débats proposés ne sont alors
  // plus cochés d'office (au plus trois débats en tout).
  const rec = c.reconduction
  const [recDebats, setRecDebats] = useState(() => (rec ? rec.debats : []).map(x => x.reconductible))
  const [recAxes, setRecAxes] = useState(() => (rec ? rec.axes : []).map(x => x.reconductible))
  const [retenus, setRetenus] = useState(() => proposes.map(d => ({ question: d.question, garde: !rec })))
  const [miens, setMiens] = useState([])
  // Les axes de suivi (contrat 2.1.0) : sans plafond, c'est vous qui les retenez — aucun n'est coché d'office.
  const axesProposes = carte.axes || []
  const [axesGardes, setAxesGardes] = useState(() => axesProposes.map(() => false))
  const [axesMiens, setAxesMiens] = useState([])
  const [motif, setMotif] = useState('')
  const [err, setErr] = useState(null)
  const [envoi, setEnvoi] = useState(false)
  // les lignes qu'un débat peut désigner : celles de la carte, puis les éléments, par les clés du serveur
  const choix = [...(c.lignes || []).map(l => ({ k: l.cle, d: l.description })),
                 ...(carte.elements || []).map((el, i) => ({ k: (c.cles || [])[i], d: `${el.nom}${el.marche ? ` × ${el.marche}` : ''}` }))]
    .filter((x, i, t) => x.k && t.findIndex(y => y.k && cle(y.k[0], y.k[1]) === cle(x.k[0], x.k[1])) === i)

  const nb = retenus.filter(r => r.garde).length + miens.length + recDebats.filter(Boolean).length
  const nbAxes = axesGardes.filter(Boolean).length + axesMiens.length + recAxes.filter(Boolean).length
  const nonQualifiees = journal.filter(g => !g.qualification).length
  const nonTranches = conflits.filter(x => !abandons.includes(x.rang)).length
  const envoyer = async () => {
    setEnvoi(true); setErr(null)
    const debats = [
      ...(rec ? rec.debats : []).map((x, i) => recDebats[i] ? { reconduit: x.rang } : null).filter(Boolean),
      ...proposes.map((d, i) => retenus[i].garde ? { question: retenus[i].question, lignes: d.lignes, propose: i + 1 } : null).filter(Boolean),
      ...miens.map(m => ({ question: m.question, lignes: m.lignes.map(k => k.split('␟')) })),
    ]
    const axes = [
      ...(rec ? rec.axes : []).map((x, i) => recAxes[i] ? { reconduit: x.rang } : null).filter(Boolean),
      ...axesProposes.map((a, i) => axesGardes[i] ? { nom: a.nom, parametre: a.parametre, angle: a.angle, effet: a.effet, lignes: a.lignes, propose: i + 1 } : null).filter(Boolean),
      ...axesMiens.map(a => ({ nom: a.nom, parametre: a.parametre, angle: a.angle, effet: a.effet, lignes: a.lignes.map(k => k.split('␟')) })),
    ]
    try {
      const r = await fetch(`${API}/v2/emetteurs/${encodeURIComponent(emetteur)}/carte/validation`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ carte: c.empreinte, motif, debats, axes, gestes: journal.map(versServeur),
                               abandons: conflits.filter(x => abandons.includes(x.rang)).map(x => x.rang),
                               abandons_axes: (rec ? rec.axes : []).filter((x, i) => !recAxes[i]).map(x => x.rang),
                               abandons_debats: (rec ? rec.debats : []).filter((x, i) => !recDebats[i]).map(x => x.rang) }),
      })
      const data = await r.json().catch(() => null)
      if (!r.ok) { setErr(detailDe(data, r.status)); return }
      setMotif(''); setMiens([]); setAxesMiens([]); onFait(data)
    } catch (e) { setErr(String(e)) } finally { setEnvoi(false) }
  }

  return (
    <div className="space-y-3">
      {rec && (
        <div className="rounded-lg border border-emerald-900 p-2 space-y-2">
          <Titre>Ce que vous avez retenu le {rec.le} — reconduit sur cette carte</Titre>
          <p className="text-xs text-gray-500">
            La carte a été relevée depuis votre validation. Vos débats et axes restent retenus : décochez ceux que vous
            abandonnez. Une ligne disparue de la carte empêche la reconduction (réécrivez-le plus bas, ou laissez-le abandonné).
          </p>
          {rec.debats.map((x, i) => (
            <div key={`rd${i}`} className="text-xs space-y-0.5">
              <label className="flex items-start gap-2 text-gray-200">
                <input type="checkbox" disabled={!x.reconductible} checked={recDebats[i]}
                  onChange={e => setRecDebats(recDebats.map((g, j) => j === i ? e.target.checked : g))} />
                <span><span className="text-gray-500">débat · retenu le {x.retenu_le} · </span>{x.question}</span>
              </label>
              {x.motif && <p className="pl-5 text-[11px] text-amber-400">{x.motif}</p>}
              {(x.retrouvees || []).map((t, j) => <p key={j} className="pl-5 text-[11px] text-sky-400">{t}</p>)}
            </div>
          ))}
          {rec.axes.map((x, i) => (
            <div key={`ra${i}`} className="text-xs space-y-0.5">
              <label className="flex items-start gap-2 text-gray-200">
                <input type="checkbox" disabled={!x.reconductible} checked={recAxes[i]}
                  onChange={e => setRecAxes(recAxes.map((g, j) => j === i ? e.target.checked : g))} />
                <span><span className="text-gray-500">axe · retenu le {x.retenu_le} · {x.angle} · </span>
                  <span className="font-semibold">{x.nom}</span> — {x.parametre}</span>
              </label>
              {x.motif && <p className="pl-5 text-[11px] text-amber-400">{x.motif}</p>}
              {(x.retrouvees || []).map((t, j) => <p key={j} className="pl-5 text-[11px] text-sky-400">{t}</p>)}
            </div>
          ))}
        </div>
      )}
      <Titre>Les débats de la thèse, et votre validation</Titre>
      <p className="text-xs text-gray-500">
        Retenez entre {regles.debats_min} et {regles.debats_max} débats : ceux que la carte propose (avec leur pièce) et les vôtres.
        Chaque débat nomme les lignes de la carte qu'il déplace.
      </p>
      {proposes.map((d, i) => (
        <div key={i} className="rounded-lg border border-gray-800 p-2 space-y-1">
          <label className="flex items-start gap-2 text-xs text-gray-200">
            <input type="checkbox" checked={retenus[i].garde}
              onChange={e => setRetenus(retenus.map((r, j) => j === i ? { ...r, garde: e.target.checked } : r))} />
            <textarea className={`${INPUT} resize-y leading-relaxed`} rows={Math.max(2, Math.ceil(retenus[i].question.length / 90))}
              value={retenus[i].question}
              onChange={e => setRetenus(retenus.map((r, j) => j === i ? { ...r, question: e.target.value } : r))} />
          </label>
          <div className="pl-5 text-[11px] space-y-0.5">
            <Marque nouveau={d.nouveau} />
            <p className="text-gray-500">Lignes concernées, et où elles sont aujourd'hui :</p>
            <ul className="list-disc pl-4 text-gray-400">{d.lignes.map((l, k) => <li key={k}>{ouEst(l, c, carte)}</li>)}</ul>
            <Arrivee d={d} arrivee={(c.arrivees || [])[i]} c={c} carte={carte} />
          </div>
          <ul className="pl-5"><Piece p={d.piece} ecran={vue.pieces} /></ul>
        </div>
      ))}
      {miens.map((m, i) => (
        <div key={`m${i}`} className="rounded-lg border border-sky-900 p-2 space-y-1">
          <div className="flex gap-2">
            <input className={INPUT} placeholder="Votre question" value={m.question}
              onChange={e => setMiens(miens.map((x, j) => j === i ? { ...x, question: e.target.value } : x))} />
            <button className="text-xs text-red-400" onClick={() => setMiens(miens.filter((_, j) => j !== i))}>retirer</button>
          </div>
          <select multiple className={`${INPUT} h-24`} value={m.lignes}
            onChange={e => setMiens(miens.map((x, j) => j === i ? { ...x, lignes: Array.from(e.target.selectedOptions).map(o => o.value) } : x))}>
            {choix.map(x => (
              <option key={cle(x.k[0], x.k[1])} value={cle(x.k[0], x.k[1])}>{x.d}</option>
            ))}
          </select>
          <p className="text-[11px] text-gray-500">Les lignes qu'il déplace (plusieurs : Ctrl ou ⌘).</p>
        </div>
      ))}
      <button className="text-xs text-sky-400 hover:underline" onClick={() => setMiens([...miens, { question: '', lignes: [] }])}>
        + ajouter votre débat
      </button>
      <Titre>Les axes de suivi</Titre>
      <p className="text-xs text-gray-500">
        Ce qu'on suit à travers les lignes sans en faire une ligne (une zone, un type de client, un partenaire…) : un paramètre
        qui informe les hypothèses de croissance des lignes nommées. Aucun plafond : retenez ceux dont la thèse dépend.
      </p>
      {axesProposes.length === 0 && <p className="text-xs text-gray-500">La carte n'en propose aucun.</p>}
      {[['transverses', axesProposes.map((a, i) => i).filter(i => axesProposes[i].lignes.length >= 2)],
        ['une_ligne', axesProposes.map((a, i) => i).filter(i => axesProposes[i].lignes.length < 2)]].map(([groupe, idx]) => idx.length === 0 ? null : (
        <details key={groupe} open={groupe === 'transverses'} className="space-y-2">
          <summary className="cursor-pointer text-xs text-gray-400">
            {groupe === 'transverses' ? `Axes qui traversent au moins deux lignes (${idx.length})`
              : `Moteurs d'une seule ligne (${idx.length}) — pour les hypothèses de cette ligne ; à retenir s'ils sont un vrai axe (ex. les neoclouds pour ACIE)`}
          </summary>
          {idx.map(i => [axesProposes[i], i]).map(([a, i]) => (
        <div key={`x${i}`} className="rounded-lg border border-gray-800 p-2 space-y-1 text-xs">
          <label className="flex items-start gap-2 text-gray-200">
            <input type="checkbox" checked={axesGardes[i]} onChange={e => setAxesGardes(axesGardes.map((g, j) => j === i ? e.target.checked : g))} />
            <span><span className="text-gray-500">{a.angle} · </span><span className="font-semibold">{a.nom}</span> — {a.parametre}</span>
          </label>
          <div className="pl-5 text-[11px] space-y-0.5 text-gray-400">
            <Marque nouveau={a.nouveau} />
            <p>Informe : {a.lignes.map(k => `« ${nomDe(k, c, carte)} »`).join(', ')}</p>
            <p>Effet sur la prévision : {a.effet}</p>
            <p className="text-gray-500">Dernier point publié :</p>
          </div>
          <ul className="pl-5"><Piece p={a.piece} ecran={vue.pieces} /></ul>
        </div>
          ))}
        </details>
      ))}
      {axesMiens.map((a, i) => {
        const maj = ch => setAxesMiens(axesMiens.map((x, j) => j === i ? { ...x, ...ch } : x))
        return (
          <div key={`xm${i}`} className="rounded-lg border border-sky-900 p-2 space-y-1">
            <div className="flex gap-2">
              <input className={INPUT} placeholder="Angle (géographie, type de client…)" value={a.angle} onChange={e => maj({ angle: e.target.value })} />
              <input className={INPUT} placeholder="Ce que vous suivez (Chine, neoclouds…)" value={a.nom} onChange={e => maj({ nom: e.target.value })} />
              <button className="text-xs text-red-400" onClick={() => setAxesMiens(axesMiens.filter((_, j) => j !== i))}>retirer</button>
            </div>
            <input className={INPUT} placeholder="Le paramètre mesuré (montant, part, statut, date…)" value={a.parametre} onChange={e => maj({ parametre: e.target.value })} />
            <input className={INPUT} placeholder="Son effet sur la prévision des lignes" value={a.effet} onChange={e => maj({ effet: e.target.value })} />
            <select multiple className={`${INPUT} h-24`} value={a.lignes}
              onChange={e => maj({ lignes: Array.from(e.target.selectedOptions).map(o => o.value) })}>
              {(c.lignes || []).map(l => <option key={cle(l.cle[0], l.cle[1])} value={cle(l.cle[0], l.cle[1])}>{l.description}</option>)}
            </select>
            <p className="text-[11px] text-gray-500">Les lignes dont il informe les hypothèses (plusieurs : Ctrl ou ⌘).</p>
          </div>
        )
      })}
      <button className="text-xs text-sky-400 hover:underline" onClick={() => setAxesMiens([...axesMiens, { angle: '', nom: '', parametre: '', effet: '', lignes: [] }])}>
        + ajouter votre axe de suivi
      </button>
      <textarea className={INPUT} rows={2} value={motif} onChange={e => setMotif(e.target.value)}
        placeholder={`Pourquoi vous validez cette carte (au moins ${regles.motif_min} caractères)`} />
      <div className="flex items-center gap-3">
        <button className={`${BTN} bg-emerald-700 hover:bg-emerald-600`} disabled={envoi || c.carte.statut_lecture !== 'lue' || nonQualifiees > 0 || nonTranches > 0} onClick={envoyer}>
          Valider la carte, {journal.length} correction(s), {nb} débat(s) et {nbAxes} axe(s)
        </button>
        {nonQualifiees > 0 && <span className="text-xs text-amber-400">{nonQualifiees} correction(s) à qualifier (tableau des lignes)</span>}
        {nonTranches > 0 && <span className="text-xs text-amber-400">{nonTranches} conflit(s) à trancher (en tête de la carte)</span>}
        {c.carte.statut_lecture !== 'lue' && <span className="text-xs text-amber-400">une carte non lue ne se valide pas</span>}
      </div>
      {err && <p className="text-xs text-red-400">{err}</p>}
    </div>
  )
}

// Lot 5a : les corrections de la validation en vigueur, rejouées par le serveur sur la carte affichée (`retenue`) :
// appliquées → reprises dans votre journal ; déjà acquises → laissées ; en conflit → à trancher (abandonner, puis
// refaire à la main si elle garde son sens). Rien n'est perdu en silence : le serveur refuse une validation qui oublie.
function departDe(vue) {
  const ve = vue && vue.validation_en_vigueur
  const c = vue && vue.carte
  const journal = [], conflits = []
  if (!ve || !c) return { journal, conflits }
  const sorts = (c.retenue && c.retenue.sorts) || []
  // lot C quater : chaque correction avec les clés de la carte affichée (ses lignes retrouvées par le serveur)
  const ici = (c.retenue && c.retenue.gestes) || []
  ;(ve.gestes || []).forEach((g0, i) => {
    const g = ici[i] ? { ...g0, geste: ici[i] } : g0
    const s = sorts[i] || {}
    const texte = `${g.geste.ligne[0]}${g.geste.noms.length ? ` → ${g.geste.noms.join(', ')}` : ''}${g.geste.vers ? ` (vers ${g.geste.vers[0] || 'premier niveau'})` : ''} — validation du ${ve.le}`
    if (s.sort === 'conflit') conflits.push({ rang: i + 1, genre: g.geste.genre, texte, motif: s.motif, qualification: g.qualification })
    else if (s.sort !== 'deja_acquis') journal.push(geste(g.geste.genre, g.geste.ligne, { vers: g.geste.vers, noms: g.geste.noms, qualification: g.qualification, texte: s.motif ? `${texte} — ${s.motif}` : texte }))
  })
  return { journal, conflits }
}

// Lot 5b-2 : vos recherches ciblées et ce qu'elles sont devenues (la conversation n'est pas gardée : c'est ici que la
// réponse revient — où la carte relevée après elle range le sujet).
const COLLECTE = {
  pas_encore_lancee: 'pas encore lancée : la tâche de fond la lance à son prochain passage (toutes les 5 min)',
  lancee: 'en cours de collecte', en_cours: 'en cours de collecte', repondue: 'documents rapportés',
  indisponible: 'rien trouvé', echouee: 'collecte en échec (relancée par le pas de la carte)',
}
function Recherches({ recherches }) {
  if (!recherches || !recherches.length) return null
  const ou = r => {
    const c = r.carte_relevee
    if (!c) return r.collecte === 'repondue' ? 'carte relevée dès que les documents sont lus' : ''
    if (c.ou === 'ligne') return `carte relevée le ${c.le} : « ${r.sujet} » est une ligne (« ${c.nom} »)`
    if (c.ou === 'inventaire') return `carte relevée le ${c.le} : dans l’inventaire, hors des lignes (« ${c.nom} », ${String(c.decision).replace(/_/g, ' ')}${c.metier ? `, métier ${c.metier}` : ''}) — « créer » au tableau si vous la voulez en ligne`
    return `carte relevée le ${c.le} : « ${r.sujet} » n’y est nulle part` + (r.collecte === 'repondue'
      ? ' alors qu’un document est arrivé — cause de méthode probable (le relevé n’a pas su le placer)' : '')
  }
  return (
    <div className="mt-3 space-y-1 rounded-xl border border-gray-800 p-3 text-xs">
      <p className="font-semibold text-gray-200">Vos recherches ciblées</p>
      <ul className="space-y-1">{recherches.map((r, i) => (
        <li key={i} className="text-gray-300">
          <span className="font-semibold">« {r.sujet} »</span> <span className="text-gray-500">demandée le {r.le}</span>
          <span className="block text-gray-400">{COLLECTE[r.collecte] || r.collecte || ''}{r.detail ? ` — ${r.detail}` : ''}</span>
          {ou(r) && <span className="block text-blue-300">{ou(r)}</span>}
        </li>))}
      </ul>
    </div>
  )
}

// M4 rouvert, lot C : les documents arrivés par le relevé du courrier depuis cette carte. Un rapport périodique met
// les chiffres à jour (comptes, classeur) ; il ne fait pas relever la carte, qui ne change que si le découpage publié
// change. Nommés ici pour que vous jugiez s'il faut la relever.
const GENRE_COURRIER = {
  comptes_intermediaires: 'rapport trimestriel', derniers_comptes_annuels: 'rapport annuel',
  donnees_comptables_structurees: 'données comptables structurées', donnees_detaillees_du_rapport: 'données détaillées du rapport',
  donnees_detaillees_des_rapports_annuels: 'données détaillées du rapport annuel',
}
function NonLus({ nonLus, releves, emetteur, carte, onFait }) {
  const [envoi, setEnvoi] = useState(false)
  const [err, setErr] = useState(null)
  // Lot C bis : votre demande de relever la carte avec ces documents (rangée ; la tâche de fond relève la carte)
  const demander = async () => {
    setEnvoi(true); setErr(null)
    try {
      const r = await fetch(`${API}/v2/emetteurs/${encodeURIComponent(emetteur)}/carte/releve`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ carte }),
      })
      const data = await r.json().catch(() => null)
      if (!r.ok) { setErr(detailDe(data, r.status)); return }
      onFait()
    } catch (e) { setErr(String(e)) } finally { setEnvoi(false) }
  }
  const sorts = (releves || []).map((x, i) => (
    <li key={i} className="text-gray-300">
      Relevé demandé le {x.le} ({x.documents} document(s)) : {x.carte_relevee
        ? <span className="text-blue-300">carte relevée le {x.carte_relevee.le}{x.carte_relevee.en_echec && x.carte_relevee.en_echec.length ? ' — en échec, relancée par le pas de la carte' : ' — à valider de nouveau'}</span>
        : <span className="text-amber-300">en attente : la tâche de fond relève la carte à son prochain passage (hors pause de dépense)</span>}
    </li>))
  if (!nonLus || !nonLus.length) return sorts.length
    ? <ul className="space-y-0.5 rounded-xl border border-gray-800 px-3 py-2 text-xs">{sorts}</ul> : null
  // Un dépôt range plusieurs pièces d'un même genre (instance, étiquettes…) : une ligne par genre et par dépôt.
  const groupes = Object.values(nonLus.reduce((acc, d) => {
    const k = `${d.genre}|${d.identifiant}`
    acc[k] = acc[k] ? { ...acc[k], pieces: acc[k].pieces + 1 } : { ...d, pieces: 1 }
    return acc
  }, {}))
  return (
    <div className="space-y-1 rounded-xl border border-amber-900 px-3 py-2 text-xs">
      <p className="font-semibold text-amber-300">{groupes.length} document(s) arrivé(s) depuis cette carte, non lu(s) par elle</p>
      <p className="text-gray-400">Les comptes et le classeur les ont pris en compte ; la carte n’est pas relevée pour un
        rapport périodique (elle l’est si le découpage publié change, ou à votre demande ci-dessous).</p>
      <ul className="space-y-0.5">{groupes.map(d => (
        <li key={d.empreinte} className="text-gray-300">
          {GENRE_COURRIER[d.genre] || d.genre.replace(/_/g, ' ')}{d.pieces > 1 ? ` (${d.pieces} pièces)` : ''}
          {d.identifiant ? <span className="text-gray-500"> · dépôt {d.identifiant}</span> : null}
          {d.publie_le ? <span className="text-gray-500"> · publié le {d.publie_le}</span> : null}
          <span className="text-gray-500"> · collecté le {String(d.collecte_le).slice(0, 10)}</span>
        </li>))}
      </ul>
      <div className="flex items-center gap-2 pt-1">
        <button className={`${BTN} bg-amber-700 hover:bg-amber-600`} disabled={envoi} onClick={demander}>
          Relever la carte avec ces documents
        </button>
        <span className="text-gray-500">≈ 0,02 $, au prochain passage ; votre validation sera redemandée, vos corrections rejouées.</span>
      </div>
      {err && <p className="text-red-400">{err}</p>}
      {sorts.length > 0 && <ul className="space-y-0.5">{sorts}</ul>}
    </div>
  )
}

export default function CarteEmetteur({ emetteur }) {
  const [vue, setVue] = useState(null)
  const [err, setErr] = useState(null)
  const [journal, setJournal] = useState([])
  const [demande, setDemande] = useState(null)   // lot 5b-1 : « pourquoi ? » sur une ligne, envoyé au chat
  const [recherches, setRecherches] = useState([])   // lot 5b-2 : vos recherches ciblées (« il manque X »)
  useEffect(() => { setRecherches((vue && vue.recherches) || []) }, [vue])
  const [conseil, setConseil] = useState(null)   // à part de la vue : le relever ne remet pas vos corrections en cours à zéro
  useEffect(() => { setConseil((vue && vue.conseil) || null) }, [vue])
  const [conflits, setConflits] = useState([])
  const [abandons, setAbandons] = useState([])
  useEffect(() => {
    const d = departDe(vue)
    setJournal(d.journal); setConflits(d.conflits); setAbandons([])
  }, [vue])

  const charger = useCallback(async () => {
    try {
      const r = await fetch(`${API}/v2/emetteurs/${encodeURIComponent(emetteur)}/carte`)
      const data = await r.json().catch(() => null)
      if (!r.ok) { setErr(detailDe(data, r.status)); return }
      setVue(data); setErr(null)
    } catch (e) { setErr(String(e)) }
  }, [emetteur])
  useEffect(() => { charger() }, [charger])

  const c = vue && vue.carte
  const carte = c && c.carte
  const rel = c && c.relecture
  const remarques = (rel && rel.remarques) || []
  // la clé de chaque élément vient du serveur (même ordre que les éléments) : c'est elle que le relecteur désigne
  const cles = (c && c.cles) || []
  const surLigne = i => remarques.filter(r => r.ligne && cles[i] && cle(r.ligne[0], r.ligne[1]) === cle(cles[i][0], cles[i][1]))
  const oublis = remarques.filter(r => !r.ligne)
  const ve = vue && vue.validation_en_vigueur

  return (
    <Card>
      <CardHeader title="Carte des sources de profit"
        subtitle={c ? `Relevée le ${c.le} · ${carte.documents} document(s) lu(s), ${carte.passages} passage(s)${carte.modele ? ` · ${carte.modele}` : ''}` : 'Ce qui fait gagner de l’argent à la société, et ce qu’elle prépare'}
        action={ve ? <Badge variant={ve.sur_la_carte_en_vigueur ? 'emerald' : 'amber'}>{ve.sur_la_carte_en_vigueur ? 'validée' : 'validée sur une carte précédente'}</Badge>
          : c ? <Badge variant="amber">à valider</Badge> : null} />
      <CardBody className="space-y-4">
        {err && <p className="text-xs text-red-400">{err}</p>}
        {!err && !vue && <p className="text-sm text-gray-500">Chargement…</p>}
        {vue && !c && <EmptyState title="Aucune carte relevée" description="La carte se relève au passage du dossier, une fois les filtres triés et les documents qu'elle demande arrivés et lus." />}
        {c && carte.statut_lecture !== 'lue' && (
          <p className="text-xs text-amber-400">Carte {carte.statut_lecture.replace(/_/g, ' ')} : {carte.raison}</p>
        )}
        {c && (
          <>
            <NonLus nonLus={vue.non_lus} releves={vue.releves} emetteur={emetteur} carte={c.empreinte} onFait={charger} />
            {conflits.length > 0 && (
              <div className="space-y-1 rounded-xl border border-red-900 px-3 py-2 text-xs">
                <Titre>Corrections à trancher ({conflits.length})</Titre>
                <p className="text-gray-400">La carte a été relevée de nouveau : ces corrections de votre validation précédente ne
                  s'appliquent plus. Abandonnez-les ; si l'une garde son sens, refaites-la sur le tableau.</p>
                <ul className="space-y-1">{conflits.map(x => (
                  <li key={x.rang} className="text-gray-300">
                    <label className="flex items-start gap-2">
                      <input type="checkbox" checked={abandons.includes(x.rang)}
                        onChange={e => setAbandons(a => e.target.checked ? [...a, x.rang] : a.filter(r => r !== x.rang))} />
                      <span>n° {x.rang} <span className="font-mono text-gray-500">{x.genre}</span> — {x.texte}
                        <span className="text-gray-500"> ({QUALIFS[x.qualification] || x.qualification})</span>
                        <span className="block text-red-300">{x.motif}</span></span>
                    </label>
                  </li>))}
                </ul>
              </div>
            )}
            {conseil && (
              <Repli niveau={2} ouvert titre="Faut-il chiffrer cette ligne à part ?" resume={conseil.le ? '' : 'pas encore cherché'}>
                <ConseilDecoupage conseil={conseil} emetteur={emetteur} carte={c.empreinte} journal={journal} setJournal={setJournal}
                  onFait={d => setConseil(d.conseil)} />
              </Repli>
            )}
            {(c.arbre || []).length > 0 && (
              <Repli niveau={2} ouvert titre={`Lignes de la carte et chat de l’analyste (${(c.retenue ? c.retenue.arbre : c.arbre).length} lignes)`}
                resume={journal.length ? `${journal.length} correction(s) de votre part` : 'telles que relevées'}>
                <div className="flex flex-wrap items-start gap-4">
                  <div className="min-w-0" style={{ flex: '999 1 420px' }}>
                    <TableauLignes key={c.empreinte} vue={vue} emetteur={emetteur} journal={journal} setJournal={setJournal}
                      onPourquoi={r => setDemande({ texte: `Pourquoi « ${r.nom} » est-elle une ligne ?`, ligne: r.cle, n: Date.now() })} />
                  </div>
                  <div className="min-w-0" style={{ flex: '1 1 340px' }}>
                    <ChatCarte key={c.empreinte} vue={vue} emetteur={emetteur} journal={journal} setJournal={setJournal} demande={demande}
                      setRecherches={setRecherches} />
                    <Recherches recherches={recherches} />
                  </div>
                </div>
              </Repli>
            )}
            {(carte.metiers || []).length > 0 && (
              <Repli niveau={2} titre={`Métiers (${carte.metiers.length})`} resume={carte.metiers.map(m => m.nom).join(' · ')}>
                <div className="space-y-2">{carte.metiers.map((m, i) => <Metier key={i} m={m} ecran={vue.pieces} />)}</div>
              </Repli>
            )}
            <Repli niveau={2} titre={`Inventaire : éléments × marchés, et leur décision (${carte.elements.length})`}>
              <div className="space-y-2">{carte.elements.map((e, i) => <Element key={i} e={e} ecran={vue.pieces} remarques={surLigne(i)} />)}</div>
            </Repli>
            {(carte.listes || []).length > 0 && (
              <Repli niveau={2} titre="Listes de la société et leur couverture"
                resume={`${carte.listes.filter(l => !l.couvert_par || !l.couvert_par.length).length} non couvert(s)`}>
                <Listes listes={carte.listes} ecran={vue.pieces} />
              </Repli>
            )}
            {(carte.signaux.length > 0 || carte.refus.length > 0) && (
              <details className="text-xs">
                <summary className="cursor-pointer text-gray-500 hover:text-gray-300">{carte.signaux.length} signal(aux) · {carte.refus.length} proposition(s) écartée(s)</summary>
                <ul className="mt-2 list-disc pl-5 space-y-0.5 text-amber-300">{carte.signaux.map((s, i) => <li key={`s${i}`}>{s}</li>)}</ul>
                <ul className="mt-2 list-disc pl-5 space-y-0.5 text-gray-400">{carte.refus.map((s, i) => <li key={`r${i}`}>{s}</li>)}</ul>
              </details>
            )}
            <div className="space-y-1">
              <Titre>Relecture indépendante</Titre>
              {!rel ? <p className="text-xs text-gray-500">Pas de relecture pour cette carte.</p>
                : rel.statut !== 'lue' ? <p className="text-xs text-amber-400">Relecture {rel.statut.replace(/_/g, ' ')} : {rel.raison}</p>
                : remarques.length === 0 ? <p className="text-xs text-emerald-400">Le relecteur ne relève rien ({rel.modele}).</p>
                : <p className="text-xs text-amber-300">{remarques.length} remarque(s) du relecteur ({rel.modele}), montrée(s) sur leur ligne.</p>}
              {oublis.length > 0 && (
                <ul className="text-xs text-red-300 list-disc pl-5">{oublis.map((r, i) => <li key={i}>Oubli : {r.nom} — {r.motif}</li>)}</ul>
              )}
            </div>
            {ve && (
              <div className="space-y-1 text-xs text-gray-300">
                <Titre>Validation en vigueur</Titre>
                <p>par {ve.auteur} le {ve.le} — « {ve.motif} »
                  {!ve.sur_la_carte_en_vigueur && <span className="text-amber-400"> · la carte a été refaite depuis : à revalider</span>}</p>
                <ul className="list-disc pl-5 text-gray-400">{ve.debats.map((d, i) => <li key={i}>{d.question} <span className="text-gray-600">({d.origine === 'propose' ? 'proposé' : 'le vôtre'})</span></li>)}</ul>
                {ve.sur_la_carte_en_vigueur && c.mesure && c.mesure.corrections > 0 && (
                  <p className="text-gray-400">Vos corrections : {c.mesure.corrections} ({c.mesure.propres_au_dossier} propre(s) au dossier,
                    {' '}{c.mesure.causes_de_methode} cause(s) de méthode) — {c.mesure.lignes_touchees_par_la_methode} ligne(s) sur {c.mesure.lignes} touchée(s) par la méthode.</p>
                )}
                {(ve.axes || []).length > 0 && <>
                  <p className="text-gray-500">Axes de suivi retenus :</p>
                  <ul className="list-disc pl-5 text-gray-400">{ve.axes.map((a, i) => <li key={i}>{a.nom} — {a.parametre} <span className="text-gray-600">({a.origine === 'propose' ? 'proposé' : 'le vôtre'})</span></li>)}</ul>
                </>}
              </div>
            )}
            {(!ve || !ve.sur_la_carte_en_vigueur || JSON.stringify(journal.map(versServeur))
                !== JSON.stringify((ve.gestes || []).map(g => ({ ...g.geste, qualification: g.qualification })).map(versServeur))) && (
              <Repli niveau={2} titre={`Débats, axes de suivi et validation (${(carte.debats || []).length} débat(s), ${(carte.axes || []).length} axe(s) proposé(s))`}>
                <Validation key={c.empreinte} vue={vue} emetteur={emetteur} onFait={setVue}
                  journal={journal} conflits={conflits} abandons={abandons} />
              </Repli>
            )}
            <p className="text-[11px] text-gray-500">
              Dépense de cette carte : {fr(c.depense_usd, 4)} $ · empreinte <span className="font-mono">{c.empreinte.slice(0, 12)}</span>
              {vue.cartes.length > 1 ? ` · ${vue.cartes.length} cartes relevées` : ''}
            </p>
          </>
        )}
      </CardBody>
    </Card>
  )
}

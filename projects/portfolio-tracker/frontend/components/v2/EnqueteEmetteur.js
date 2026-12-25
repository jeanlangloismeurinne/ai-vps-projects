// La synthèse de l'enquête d'une société (M8 étape 5 — roadmap/V3/M8-recherche-ciblee.md § 6) : ce que le gérant relit avant de donner son accord.
// L'année qui vient face au consensus et à la direction ; les cinq jugements qui pèsent le plus ; ce qui sort de l'ordinaire ; un sondage de trois
// autres ; les produits à venir. Corriger un jugement montre l'aperçu recalculé par le serveur ; rien n'entre au classeur avant « Donner mon
// accord ». Tout vient de /v2/emetteurs/{e}/enquete ; rien de payant ne part d'ici.
import { useState, useEffect, useCallback } from 'react'
import { Card, CardHeader, CardBody, Badge, EmptyState } from './index'
import Repli from './Repli'
import ValeurAction, { SeulDebat } from './ValeurAction'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8050'
const INPUT = 'w-full rounded-lg bg-gray-950 border border-gray-700 px-2 py-1 text-sm text-gray-200 focus:outline-none focus:border-emerald-600'
const BTN = 'px-3 py-1.5 text-xs font-semibold rounded-lg text-white disabled:opacity-50'
const LIEN = 'text-xs text-emerald-400 hover:text-emerald-300'

const nb = (v, d) => Number(v).toLocaleString('fr-FR', { minimumFractionDigits: 0, maximumFractionDigits: d })
let signe = '$'   // la monnaie des comptes de la société affichée, posée au rendu
function dollars(v) {
  if (v === null || v === undefined) return '—'
  const a = Math.abs(v)
  return a >= 1e9 ? `${nb(v / 1e9, a >= 1e11 ? 0 : a >= 1e10 ? 1 : 2)} Md${signe}` : `${nb(v / 1e6, a >= 1e8 ? 0 : 1)} M${signe}`
}
// Comment un jugement se lit et se saisit, selon son unité : [facteur à l'écran, suffixe, décimales].
function echelle(u) {
  if (['part', '%', '(0-1)', '%/an', 'ajout'].includes(u)) return [100, ' %', 1]
  if (u === 'croissance') return [100, ' % par trimestre', 1]
  if (u === '$' || u === '$/an') return [1e-6, ` M${signe}`, 1]
  if (u === 'année') return [1, '', 0]
  if (u === 'an') return [1, ' an', 2]
  return [1, '', 2]
}
const lire = (v, u) => { const [f, s, d] = echelle(u); return u === '$' || u === '$/an' ? dollars(v) : u === 'année' ? String(Math.round(v)) : `${nb(v * f, d)}${s}` }
const fourchette = (t, u) => (t ? `${lire(t.bas, u)} · ${lire(t.central, u)} · ${lire(t.haut, u)}` : '—')
const id = j => `${j.genre}|${j.rang}|${j.ligne.join('␟')}|${j.jugement}`
const ANNEE = { '': '', A1: 'année 1', A2: 'année 2', A3: 'année 3', A4: 'année 4', A5: 'année 5' }
const nomAnnee = (c, cols) => { const x = (cols || []).find(z => z.id === c); return x ? `exercice clos ${x.fin.slice(0, 7)}` : ANNEE[c] ?? c }

async function appeler(emetteur, chemin, corps) {
  const r = await fetch(`${API}/v2/emetteurs/${encodeURIComponent(emetteur)}/enquete${chemin}`, corps && {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corps),
  })
  const d = await r.json().catch(() => ({}))
  if (!r.ok) throw new Error(typeof d.detail === 'string' ? d.detail : `Refusé (code ${r.status}).`)
  return d
}

// ── L'année qui vient ─────────────────────────────────────────────────────────────────────────────
function AnneeQuiVient({ a, avant }) {
  if (!a || !a.colonne) return null
  const ligne = (nom, t, note) => (
    <tr className="border-t border-gray-800">
      <td className="py-1 pr-3 text-gray-300">{nom}{note && <span className="block text-gray-500">{note}</span>}</td>
      {['bas', 'central', 'haut'].map(x => <td key={x} className={`py-1 px-2 text-right whitespace-nowrap ${x === 'central' ? 'text-gray-100 font-semibold' : 'text-gray-400'}`}>{t ? dollars(t[x]) : '—'}</td>)}
    </tr>
  )
  return (
    <div className="space-y-2">
      <p className="text-sm text-gray-200">Exercice clos le {a.fin} : <Badge variant={a.hors ? 'amber' : a.verdict === 'dans la fourchette' ? 'emerald' : 'gray'}>{a.verdict}</Badge>
        {a.couverture ? <span className="text-xs text-gray-500"> · lignes estimées : {nb(a.couverture * 100, 0)} % des ventes d'aujourd'hui</span> : null}</p>
      <div className="overflow-x-auto"><table className="w-full text-xs">
        <thead><tr className="text-gray-500"><th className="text-left py-1">Ventes</th><th className="text-right px-2">bas</th><th className="text-right px-2">central</th><th className="text-right px-2">haut</th></tr></thead>
        <tbody>
          {ligne('Notre estimation', a.estime)}
          {avant && avant.estime && avant.estime.central !== (a.estime || {}).central && ligne('avant vos corrections', avant.estime)}
          {a.consensus && a.consensus.dit.startsWith('aucun') ? null : ligne(a.consensus && a.consensus.dit.startsWith('médiane') ? 'Courtiers' : 'Consensus', a.consensus, a.consensus && a.consensus.dit)}
          {(a.direction || []).map((x, i) => <FragmentDirection key={i} x={x} ligne={ligne} />)}
        </tbody>
      </table></div>
    </div>
  )
}
const FragmentDirection = ({ x, ligne }) => ligne('Prévision de la direction', x, `${x.quoi} (${x.publie_le})`)

// ── Les ventes par ligne, puis la marge ───────────────────────────────────────────────────────────
function Ventes({ v, resultat, produits }) {
  return (
    <div className="space-y-2">
      <div className="overflow-x-auto"><table className="w-full text-xs">
        <thead><tr className="text-gray-500"><th className="text-left py-1 pr-3">Ligne</th>{v.colonnes.map(c => <th key={c.id} className="text-right px-2 whitespace-nowrap">{c.fin.slice(0, 7)}</th>)}</tr></thead>
        <tbody>
          {v.lignes.map(l => (
            <tr key={l.ligne.join('|')} className="border-t border-gray-800">
              <td className="py-1 pr-3 text-gray-200">{l.nom}
                {l.etat === 'tendance' && <span className="block text-gray-500">{l.motif}</span>}
                {l.etat === 'absente' && <span className="block text-amber-300">{l.motif}</span>}
                {l.etat === 'perimee' && <span className="block text-amber-300">à refaire</span>}
              </td>
              {v.colonnes.map(c => {
                const t = l.annees[c.id]
                const autres = (l.tiers || {})[c.id] || []
                return <td key={c.id} className="py-1 px-2 text-right whitespace-nowrap text-gray-200">{t ? dollars(t.central) : '—'}
                  {t && <span className="block text-gray-500">{dollars(t.bas)} à {dollars(t.haut)}</span>}
                  {autres.map((x, i) => <span key={i} className="block text-cyan-300/80" title={x.quoi}>{x.qui} : {dollars(x.central)}</span>)}</td>
              })}
            </tr>
          ))}
          <tr className="border-t border-gray-600 font-semibold"><td className="py-1 pr-3 text-gray-300">Total estimé</td>
            {v.colonnes.map(c => <td key={c.id} className="py-1 px-2 text-right whitespace-nowrap text-gray-200">{v.total[c.id] ? dollars(v.total[c.id].central) : '—'}</td>)}</tr>
          {resultat.length > 0 && resultat[0].postes.map((p, i) => (
            <tr key={i} className="border-t border-gray-800"><td className="py-1 pr-3 text-gray-400">{p.nom}</td>
              {v.colonnes.map(c => { const r = resultat.find(x => x.colonne === c.id); return <td key={c.id} className="py-1 px-2 text-right whitespace-nowrap text-gray-400">{r ? dollars(r.postes[i].montant ? -r.postes[i].montant : 0) : '—'}</td> })}</tr>
          ))}
          {resultat.length > 0 && (
            <tr className="border-t border-gray-600 font-semibold"><td className="py-1 pr-3 text-gray-300">Résultat d'exploitation</td>
              {v.colonnes.map(c => { const r = resultat.find(x => x.colonne === c.id); return <td key={c.id} className="py-1 px-2 text-right whitespace-nowrap text-gray-200">{r ? <>{dollars(r.resultat)}<span className="block text-gray-500">{nb(r.marge * 100, 0)} %</span></> : '—'}</td> })}</tr>
          )}
        </tbody>
      </table></div>
      {resultat.length > 0 && produits > 0 && <p className="text-xs text-gray-500">Les coûts comprennent le développement des {produits} produits à venir ; leurs ventes ne sont pas dans ce tableau, elles sont ci-dessous avec leur chance d'arriver.</p>}
      {resultat.length === 0 && <p className="text-xs text-gray-500">La marge se lira quand toutes les lignes vendues et les coûts seront estimés.</p>}
    </div>
  )
}

// ── Les chiffres éprouvés ensemble (M9) : le plan se finance-t-il, la dilution retenue est-elle la sienne ? ─────
const SCENARIO = { central: 'Au central', bas: 'Ventes au bas' }
function Ensemble({ e, onProposer, onCours, enCours }) {
  if (!e) return <p className="text-xs text-gray-500">Se lira quand toutes les lignes vendues et les coûts seront estimés.</p>
  return (
    <div className="space-y-3">
      {e.chemins.length > 0 && (
        <div className="overflow-x-auto"><table className="w-full text-xs">
          <thead><tr className="text-gray-500"><th className="text-left py-1 pr-3">Trésorerie en fin d’année</th>{e.annees.map(a => <th key={a.id} className="text-right px-2 whitespace-nowrap">{a.fin.slice(0, 7)}</th>)}<th className="text-right px-2">À lever</th></tr></thead>
          <tbody>
            {e.chemins.map(c => (
              <tr key={c.scenario} className="border-t border-gray-800">
                <td className="py-1 pr-3 text-gray-200">{SCENARIO[c.scenario] || c.scenario}</td>
                {c.tresorerie.map((x, i) => <td key={i} className={`py-1 px-2 text-right whitespace-nowrap ${x < 0 ? 'text-amber-300' : 'text-gray-200'}`}>{dollars(x)}<span className="block text-gray-500">{c.flux[i] >= 0 ? '+' : ''}{dollars(c.flux[i])}</span></td>)}
                <td className={`py-1 px-2 text-right whitespace-nowrap ${c.besoin ? 'text-amber-300' : 'text-gray-500'}`}>{c.besoin ? dollars(c.besoin) : 'rien'}</td>
              </tr>
            ))}
          </tbody>
        </table></div>
      )}
      {e.tresorerie !== null && <p className="text-xs text-gray-500">Départ : {dollars(e.tresorerie)} de trésorerie nette au {e.tresorerie_le}. « À lever » garde un an de réserve ; « ventes au bas » suppose toutes les lignes basses en même temps, sans couper les dépenses.</p>}
      {e.jugements.map((j, i) => (
        <div key={i} className={`rounded-lg border p-3 text-xs space-y-1 ${j.nature === 'objection' ? 'border-amber-800' : 'border-gray-800'}`}>
          <p className="text-sm text-gray-200">{j.nature === 'objection' ? 'Objection' : 'À savoir'} — {j.sens}</p>
          <p className="text-gray-300">{j.mecanisme}.</p>
          {j.propose && [j, ...(j.avec || [])].flatMap(x => Object.keys(x.propose).map(a => <p key={`${x.nom}${a}`} className="text-gray-400">{a ? nomAnnee(a, e.annees) : `${x.nom}, à dix ans`} : retenu {fourchette(trio(x.vu[a]), 'part')} → proposé {fourchette(trio(x.propose[a]), 'part')}</p>))}
          {j.changerait && <p className="text-gray-500">Ce qui ferait changer d’avis : {j.changerait}.</p>}
          {j.corrections.length > 0 && <button type="button" className={LIEN} onClick={() => onProposer(j)}>voir l’effet de cette correction</button>}
        </div>
      ))}
      {e.jugements.length === 0 && e.chemins.length > 0 && <p className="text-xs text-gray-400">Rien à redire : le plan et la dilution retenue se tiennent.</p>}
      {e.manques.map((m, i) => <p key={i} className="text-xs text-gray-500">Non conclu : {m}.</p>)}
      <p className="text-xs text-gray-500">{e.cours ? `Cours : ${nb(e.cours.valeur, 2)} ${signe} le ${e.cours.le}` : 'Aucun cours relevé'} · <button type="button" className={LIEN} disabled={enCours} onClick={onCours}>relever le cours</button></p>
    </div>
  )
}
// ── Les faits importants jamais montrés à la case qu'ils touchent (M9, lot 2) ─────────────────────
const SENS = { hausse: 'à la hausse', baisse: 'à la baisse', indecis: 'sens à préciser' }
function Oublis({ o, onLancer, occupe }) {
  const [tous, setTous] = useState(false)
  if (!o || !o.possible) return null
  const montres = tous ? o.liens : o.liens.slice(0, o.montres)
  const tourne = o.en_cours !== ''
  const rejugeables = o.liens.filter(x => x.rejugeable).length
  return (
    <div className="space-y-2 pt-2 border-t border-gray-800">
      <p className="text-xs font-semibold text-gray-400">Des faits qu’une prévision n’avait pas sous les yeux</p>
      {o.le === '' && !tourne && <p className="text-xs text-gray-500">Pas encore cherché.</p>}
      {o.le !== '' && <p className="text-xs text-gray-500">{o.liens.length ? `${o.liens.length} trouvé(s) le ${o.le}` : `Rien d’ouvert depuis le ${o.le}`}{o.soldes ? `, ${o.soldes} soldé(s)` : ''}{o.a_jour ? '' : ' — le dossier a changé depuis'}.</p>}
      {montres.map((x, i) => (
        <div key={i} className="rounded-lg border border-gray-800 p-2 text-xs space-y-0.5">
          <p className="text-gray-200">{x.dit} : {x.publie}</p>
          <p className="text-gray-300"><span className="text-gray-500">touche </span>{x.nom} <span className="text-gray-500">({SENS[x.sens]}{x.poids === 'decisif' ? ', décisif' : ''})</span></p>
          <p className="text-gray-400">{x.mecanisme}</p>
          <p className="text-gray-500">« {x.phrase} » <a className={LIEN} href={x.adresse} target="_blank" rel="noreferrer">source</a></p>
        </div>
      ))}
      {(o.ecartes || []).map(x => <p key={x.fait + x.variable} className="text-xs text-gray-500">Non retenu pour {x.nom} — {x.dit} : {x.publie}. {x.ecarte}.</p>)}
      {o.liens.length > o.montres && <button type="button" className={LIEN} onClick={() => setTous(!tous)}>{tous ? 'n’en montrer que les premiers' : `voir les ${o.liens.length}`}</button>}
      {o.echec && !tourne && <p className="text-xs text-red-400">Le dernier passage a échoué : {o.echec}</p>}
      <div className="flex flex-wrap items-center gap-3">
        {tourne ? <span className="text-xs text-amber-300">{o.en_cours === 'rejuger' ? 'Nouveau jugement' : 'Recherche'} en cours, une minute ou deux…</span> : <>
          {!o.a_jour && <button type="button" className={`${BTN} bg-gray-700 hover:bg-gray-600`} disabled={occupe} onClick={() => onLancer('liens')}>Chercher (≈ 0,01 $)</button>}
          {rejugeables > 0 && <button type="button" className={`${BTN} bg-gray-700 hover:bg-gray-600`} disabled={occupe} onClick={() => onLancer('rejuger')}>Rejuger coûts et société avec ces faits (≈ 0,01 $)</button>}
        </>}
        {o.usd > 0 && <span className="text-xs text-gray-500">{nb(o.usd, 3)} $ dépensés</span>}
      </div>
      {rejugeables > 0 && !tourne && <p className="text-xs text-gray-500">Rejuger range une estimation de plus, à relire ici ; rien n’entre au classeur sans votre accord.</p>}
    </div>
  )
}
// ── Si la thèse est fausse (M9, lot 3) : une cause, les jugements qu'elle fait bouger ensemble, ce que la société devient ─
const DE_A = { avant: 'aujourd’hui', apres: 'si cela arrive' }
// Ce qui décide (M9, `debats`) : la thèse en une phrase, et les trois débats que nos propres fourchettes désignent, avec le meilleur fait pour et le pire fait contre.
function Decide({ d, valeur, cols, onLancer, occupe }) {
  const Fait = ({ mot, f, classe }) => <p className="text-gray-400"><span className={classe}>{mot} : </span>{f.quoi} : {f.publie} — « {f.phrase} » <a className={LIEN} href={f.adresse} target="_blank" rel="noreferrer">source</a></p>
  return (
    <div className="rounded-lg border border-emerald-900 p-3 space-y-2 text-xs">
      <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide">Ce qui décide</p>
      {d.these && <p className="text-sm text-gray-200">{d.these}</p>}
      {d.debats.map((x, i) => {
        const vs = Object.entries(x.valeurs), [c, v] = vs[vs.length - 1]
        return (
          <div key={i} className="border-t border-gray-800 pt-2 space-y-1">
            <p className="text-sm text-gray-200">{i + 1}. {x.question || x.nom}</p>
            <p className="text-gray-300">Notre position : {x.nom}, {x.quoi} : {fourchette(v, x.unite)}{c ? ` (${nomAnnee(c, cols)})` : ''}. <span className="text-amber-300">± {dollars(x.effet / 2)} par an</span>{x.autres.length > 0 && <span className="text-gray-500"> · pèsent aussi : {x.autres.join(' ; ')}</span>}</p>
            {x.pour && <Fait mot="Pour" f={x.pour} classe="text-emerald-300" />}
            {x.contre ? <><Fait mot="Contre" f={x.contre} classe="text-red-300" />{x.parce_que && <p className="text-gray-300">{x.parce_que}</p>}</> : d.le && <p className="text-gray-500">Contre : aucun fait du carnet ne s’impose. Ce n’est pas une preuve : il manque peut-être au carnet.</p>}
            <SeulDebat d={(valeur?.debats || []).find(z => z.nom === x.nom)} dollars={dollars} />
            {x.signe && <p className="text-gray-300"><span className="text-gray-500">Ce qu’on verrait en premier si nous nous trompons : </span>{x.signe}</p>}
          </div>
        )
      })}
      {d.echec && !d.en_cours && <p className="text-red-400">Le dernier passage a échoué : {d.echec}</p>}
      {d.en_cours ? <p className="text-amber-300">Un passage est en cours, une minute ou deux…</p>
        : !d.a_jour && <button type="button" className={`${BTN} bg-gray-700 hover:bg-gray-600`} disabled={occupe} onClick={() => onLancer('debats')}>{d.le ? 'Mettre à jour' : 'Chercher les faits pour et contre'} (≈ 0,01 $)</button>}
    </div>
  )
}

// Une vraie chute, telle que le métier en a connu (M9, `noir`) : calculée, sans modèle ; ou, sans ventes établies, le produit dont tout dépend.
function Noir({ n }) {
  if (!n) return null
  if (n.genre === '') return <p className="text-xs text-gray-500">Une vraie chute des ventes : non conclu, {n.pourquoi}.</p>
  if (n.genre === 'produit') return (
    <div className="rounded-lg border border-red-900 p-3 text-xs space-y-1">
      <p className="text-sm text-gray-200">Si {n.produit} échoue, tous ses usages tombent ensemble</p>
      <p className="text-amber-300">{dollars(n.perte_a_venir)} de ventes attendues au pic en moins, soit {nb(n.part * 100, 0)} % des produits à venir ({n.usages} usages)</p>
      <p className="text-gray-500">Sans exercices de ventes établis, les chutes passées du métier ne disent rien d’elle. Les ventes au bas et l’argent à lever sont plus haut, sous « Les chiffres tiennent-ils ensemble ? ».</p>
    </div>
  )
  return (
    <div className="rounded-lg border border-red-900 p-3 text-xs space-y-1.5">
      <p className="text-sm text-gray-200">Et si les ventes chutaient comme elles l’ont déjà fait dans ce métier ?</p>
      <p className="text-amber-300">{dollars(n.perte)} de résultat en moins sur la période{n.a_lever[1] > 0 ? `, ${dollars(n.a_lever[1])} à lever` : ''}</p>
      <div className="overflow-x-auto"><table className="w-full">
        <thead><tr className="text-gray-500"><th className="text-left pr-3">De → à</th>{n.annees.map(a => <th key={a.id} className="text-right px-2 whitespace-nowrap">{a.fin.slice(0, 7)}</th>)}</tr></thead>
        <tbody>{[['Ventes', 'ventes'], ['Résultat d’exploitation', 'resultat'], ['Trésorerie', 'caisse']].map(([mot, k]) => (
          <tr key={k} className="border-t border-gray-800"><td className="py-1 pr-3 text-gray-400">{mot}</td>{n.annees.map(a => <td key={a.id} className="py-1 px-2 text-right whitespace-nowrap text-gray-500">{dollars(a[k][0])}<span className={`block ${a[k][1] < 0 ? 'text-amber-300' : 'text-gray-200'}`}>{dollars(a[k][1])}</span></td>)}</tr>
        ))}</tbody>
      </table></div>
      <p className="text-gray-400">Sur {n.societes} sociétés du métier{n.industrie ? ` (${n.industrie})` : ''}, {n.tombees} ont perdu au moins 15 % de leurs ventes en trois ans ou moins depuis 2009. Le tableau suit la médiane des {n.retenues} plus touchées, à partir de la deuxième année ; les dépenses restent celles de l’année d’avant. Les dernières années reposent sur {Math.min(...n.appuis)} sociétés.</p>
      <p className="text-gray-500">Les pires : {n.cas.map(c => `${c.nom} (${nb(c.recul * 100, 0)} % depuis ${c.annee})`).join(', ')}.</p>
    </div>
  )
}

function Contraires({ s, cols, onLancer, occupe }) {
  if (!s || !s.possible) return null
  const tourne = s.en_cours !== ''
  return (
    <div className="space-y-3">
      {s.le === '' && !tourne && <p className="text-xs text-gray-500">Pas encore cherché : quelle cause unique ferait céder plusieurs jugements d’un coup ?</p>}
      {s.scenarios.map((x, i) => {
        const fin = Object.keys(x.resultat).length ? x.resultat : x.ventes
        const annees = Object.keys(fin)
        return (
          <div key={i} className="rounded-lg border border-gray-800 p-3 text-xs space-y-1.5">
            <p className="text-sm text-gray-200">{i + 1}. {x.cause}</p>
            <p className="text-amber-300">{[x.perte > 0 && `${dollars(x.perte)} de résultat par an en moins, en moyenne`, x.perte_a_venir > 0 && `${dollars(x.perte_a_venir)} de ventes au pic en moins sur les produits à venir, en espérance`].filter(Boolean).join(' ; ')}{x.a_lever[1] > (x.a_lever[0] || 0) ? `, et ${dollars(x.a_lever[1])} à lever` : ''}</p>
            {x.perte !== 0 && <div className="overflow-x-auto"><table className="w-full">
              <thead><tr className="text-gray-500"><th className="text-left pr-3">{Object.keys(x.resultat).length ? 'Résultat d’exploitation' : 'Ventes'}</th>{annees.map(c => <th key={c} className="text-right px-2 whitespace-nowrap">{(cols.find(z => z.id === c) || { fin: c }).fin.slice(0, 7)}</th>)}</tr></thead>
              <tbody>{['avant', 'apres'].map((q, n) => <tr key={q} className="border-t border-gray-800"><td className="py-1 pr-3 text-gray-400">{DE_A[q]}</td>{annees.map(c => <td key={c} className="py-1 px-2 text-right whitespace-nowrap text-gray-200">{dollars(fin[c][n])}</td>)}</tr>)}</tbody>
            </table></div>}
            {x.perte_a_venir !== 0 && <p className="text-gray-300">Produits à venir, en espérance au pic : {dollars(x.espere[0])} → {dollars(x.espere[1])}</p>}
            {x.touches.map((t, n) => {
              const vs = Object.values(t.valeurs)
              const [a, b] = vs[vs.length - 1]
              return <p key={n} className="text-gray-400">{t.nom} — {t.quoi} : {lire(a, t.unite)} → {lire(b, t.unite)}<span className="text-gray-500">{vs.length > 1 ? ' (dernière année)' : ''}. {t.mecanisme}</span></p>
            })}
            <p className="text-gray-300"><span className="text-gray-500">Ce qu’on verrait en premier : </span>{x.signe}</p>
            {x.faits.map(f => <p key={f.rang} className="text-gray-500">{f.quoi} : {f.publie} — « {f.phrase} » <a className={LIEN} href={f.adresse} target="_blank" rel="noreferrer">source</a></p>)}
          </div>
        )
      })}
      {s.le !== '' && <p className="text-xs text-gray-500">{s.scenarios.length ? 'Chaque jugement touché est mis au bout de sa propre fourchette ; rien ne change dans nos chiffres.' : 'Aucune cause trouvée qui coûte.'} Cherché le {s.le}{s.a_jour ? '' : ' — le dossier a changé depuis'}{s.a_refaire ? `, ${s.a_refaire} scénario(s) à refaire` : ''}.</p>}
      {s.echec && !tourne && <p className="text-xs text-red-400">Le dernier passage a échoué : {s.echec}</p>}
      {tourne ? <p className="text-xs text-amber-300">Un passage est en cours, une minute ou deux…</p>
        : (!s.a_jour || s.a_refaire > 0) && <button type="button" className={`${BTN} bg-gray-700 hover:bg-gray-600`} disabled={occupe} onClick={() => onLancer('scenarios')}>Chercher (≈ 0,01 $)</button>}
    </div>
  )
}
const trio = t => ({ bas: t[0], central: t[1], haut: t[2] })

// ── Un jugement, et sa correction ─────────────────────────────────────────────────────────────────
function Correction({ j, cols, motifMin, onAjouter, onFermer }) {
  const [f, suffixe] = echelle(j.unite)
  const annees = Object.keys(j.valeurs).filter(c => c !== '')
  const [ou, setOu] = useState(annees.length ? 'toutes' : '')
  const depart = ou === 'normal' ? j.normal : j.valeurs[ou === 'toutes' ? annees[0] : ou]
  const ecrit = t => ({ bas: +(t.bas * f).toPrecision(6), central: +(t.central * f).toPrecision(6), haut: +(t.haut * f).toPrecision(6) })
  const [t, setT] = useState(ecrit(depart))
  const [motif, setMotif] = useState('')
  const choisir = x => { setOu(x); setT(ecrit(x === 'normal' ? j.normal : j.valeurs[x === 'toutes' ? annees[0] : x])) }
  const v = Object.fromEntries(['bas', 'central', 'haut'].map(k => [k, Number(String(t[k]).replace(',', '.').replace(/\s/g, '')) / f]))
  const bon = ['bas', 'central', 'haut'].every(k => t[k] !== '' && Number.isFinite(v[k])) && v.bas <= v.central && v.central <= v.haut && motif.trim().length >= motifMin
  return (
    <div className="mt-2 rounded-lg border border-emerald-800 bg-gray-950/60 p-3 space-y-2">
      {annees.length > 0 && (
        <select className={INPUT} value={ou} onChange={e => choisir(e.target.value)} aria-label="Années corrigées">
          <option value="toutes">toutes les années</option>
          {annees.map(c => <option key={c} value={c}>{nomAnnee(c, cols)}</option>)}
          {j.normal && <option value="normal">niveau normal, à dix ans</option>}
        </select>
      )}
      <div className="grid grid-cols-3 gap-2">
        {['bas', 'central', 'haut'].map(k => (
          <label key={k} className="text-xs text-gray-500">{k}{suffixe && ` (${suffixe.trim()})`}<input className={INPUT} inputMode="decimal" value={t[k]} onChange={e => setT({ ...t, [k]: e.target.value })} /></label>
        ))}
      </div>
      <textarea className={INPUT} rows={2} placeholder="Pourquoi, en une phrase" value={motif} onChange={e => setMotif(e.target.value)} />
      <div className="flex gap-3 items-center">
        <button type="button" className={`${BTN} bg-gray-700 hover:bg-gray-600`} disabled={!bon}
          onClick={() => onAjouter({ genre: j.genre, rang: j.rang, ligne: j.ligne, jugement: ou === 'normal' ? 'part_normative' : j.jugement, annees: ou === 'toutes' || ou === 'normal' || ou === '' ? [] : [ou], ...v, motif: motif.trim() })}>Voir l'effet</button>
        <button type="button" className={LIEN} onClick={onFermer}>abandonner</button>
      </div>
    </div>
  )
}

function Jugement({ j, rang, cols, motifMin, onAjouter }) {
  const [ouvert, setOuvert] = useState(false)
  const vs = Object.entries(j.valeurs)
  const pareil = vs.every(([, t]) => ['bas', 'central', 'haut'].every(k => t[k] === vs[0][1][k]))
  return (
    <div className="border-t border-gray-800 py-2">
      <div className="flex items-start justify-between gap-3">
        <div className="text-xs space-y-0.5">
          <p className="text-sm text-gray-200">{rang && <span className="text-gray-500 mr-1">{rang}.</span>}{j.nom} <span className="text-gray-400">— {j.quoi}</span></p>
          {pareil ? <p className="text-gray-300">{fourchette(vs[0][1], j.unite)}{vs.length > 1 && <span className="text-gray-500"> · chaque année</span>}</p>
            : vs.map(([c, t]) => <p key={c} className="text-gray-300"><span className="text-gray-500">{nomAnnee(c, cols)} : </span>{fourchette(t, j.unite)}</p>)}
          {j.normal && <p className="text-gray-300"><span className="text-gray-500">niveau normal, à dix ans : </span>{fourchette(j.normal, j.unite)}</p>}
          {j.appui && <p className="text-gray-500">{j.appui}</p>}
          {j.preuve && j.preuve[1] && <p className="text-gray-500">« {j.preuve[1]} »</p>}
        </div>
        <div className="shrink-0 text-right space-y-1">
          <p className="text-xs text-gray-400" title="Ce que la fourchette déplace dans le résultat, par an">± {dollars(j.effet / 2)}<span className="block text-gray-600">par an</span></p>
          {j.corrigeable !== false && !ouvert && <button type="button" className={LIEN} onClick={() => setOuvert(true)}>corriger</button>}
        </div>
      </div>
      {ouvert && <Correction j={j} cols={cols} motifMin={motifMin} onFermer={() => setOuvert(false)} onAjouter={c => { setOuvert(false); onAjouter(c, j) }} />}
    </div>
  )
}

// ── Les produits à venir ──────────────────────────────────────────────────────────────────────────
function Produits({ ds }) {
  return (
    <div className="overflow-x-auto"><table className="w-full text-xs">
      <thead><tr className="text-gray-500"><th className="text-left py-1 pr-3">Produit et usage</th><th className="text-right px-2">lancement</th><th className="text-right px-2">pic</th><th className="text-right px-2">ventes au pic, si approuvé</th><th className="text-right px-2">chance</th><th className="text-right px-2">en espérance</th></tr></thead>
      <tbody>{ds.map(d => (
        <tr key={d.ligne.join('|')} className="border-t border-gray-800 text-gray-200">
          <td className="py-1 pr-3">{d.nom}</td>
          <td className="px-2 text-right">{d.annee_de_lancement ? Math.round(d.annee_de_lancement.central) : '—'}</td>
          <td className="px-2 text-right">{d.annee_du_pic ? Math.round(d.annee_du_pic.central) : '—'}</td>
          <td className="px-2 text-right whitespace-nowrap">{d.ventes_au_pic ? <>{dollars(d.ventes_au_pic.central)}<span className="block text-gray-500">{dollars(d.ventes_au_pic.bas)} à {dollars(d.ventes_au_pic.haut)}</span></> : '—'}</td>
          <td className="px-2 text-right">{d.probabilite_de_succes ? `${nb(d.probabilite_de_succes.central * 100, 0)} %` : '—'}</td>
          <td className="px-2 text-right whitespace-nowrap">{d.espere ? dollars(d.espere) : '—'}</td>
        </tr>
      ))}</tbody>
    </table></div>
  )
}

// ── L'écran ───────────────────────────────────────────────────────────────────────────────────────
export default function EnqueteEmetteur({ emetteur }) {
  const [vue, setVue] = useState(null)
  const [corrections, setCorrections] = useState([])     // { c, dit }
  const [apercu, setApercu] = useState(null)
  const [erreur, setErreur] = useState('')
  const [dit, setDit] = useState('')
  const [envoi, setEnvoi] = useState(false)

  const charger = useCallback(async () => {
    setErreur(''); setCorrections([]); setApercu(null)
    try { setVue(await appeler(emetteur, '')) } catch (e) { setErreur(e.message) }
  }, [emetteur])
  useEffect(() => { charger() }, [charger])

  const rejouer = async suite => {
    setErreur(''); setDit('')
    if (!suite.length) { setCorrections([]); setApercu(null); return }
    try {
      const d = await appeler(emetteur, '/apercu', { cle: vue.page.cle, corrections: suite.map(x => x.c) })
      setCorrections(suite); setApercu(d)
    } catch (e) { setErreur(e.message) }
  }
  // Un passage payant dure plus longtemps qu'une page n'attend : on relit la page tant qu'il tourne.
  const tourne = !!(vue && vue.page && vue.page.oublis && vue.page.oublis.en_cours)
  useEffect(() => {
    if (!tourne) return undefined
    const t = setInterval(async () => { try { const d = await appeler(emetteur, ''); if (!(d.page && d.page.oublis.en_cours)) { setCorrections([]); setApercu(null) } setVue(d) } catch (e) { setErreur(e.message) } }, 8000)
    return () => clearInterval(t)
  }, [tourne, emetteur])
  const eprouver = async nature => {
    setErreur(''); setEnvoi(true)
    try { await appeler(emetteur, `/eprouver/${nature}`, {}); await new Promise(r => setTimeout(r, 2500)); setVue(await appeler(emetteur, '')) } catch (e) { setErreur(e.message) }
    setEnvoi(false)
  }
  const signer = async () => {
    setErreur(''); setEnvoi(true)
    try {
      const d = await appeler(emetteur, '/accord', { cle: vue.page.cle, corrections: corrections.map(x => x.c) })
      setVue(d); setCorrections([]); setApercu(null); setDit(`${d.entres} chiffre(s) entrés au classeur. Chacun s'annule depuis le journal du classeur.`)
    } catch (e) { setErreur(e.message) }
    setEnvoi(false)
  }

  if (erreur && !vue) return <p className="text-sm text-red-400">{erreur}</p>
  if (!vue) return <p className="text-sm text-gray-500">Chargement de la synthèse…</p>
  if (!vue.page) return <EmptyState title="Pas encore de synthèse" description={vue.attente || vue.erreur || 'Le classeur doit être établi d’abord.'} />
  const p = (apercu || vue).page
  signe = p.signe || '$'
  const cols = p.ventes.colonnes
  const ajouter = (c, j) => rejouer([...corrections, { c, dit: `${j.nom} — ${j.quoi}` }])
  const nomDe = (j, c) => { const x = [j, ...(j.avec || [])].find(y => y.ligne.join('|') === c.ligne.join('|')); return (x && x.nom) || 'actions et dilution' }
  const proposer = j => rejouer([...corrections.filter(x => !j.corrections.some(c => c.jugement === x.c.jugement && c.ligne.join('|') === x.c.ligne.join('|'))), ...j.corrections.map(c => ({ c, dit: `${nomDe(j, c)} — ${c.annees.length ? nomAnnee(c.annees[0], cols) : 'à dix ans'}` }))])
  const releverCours = async () => {
    setErreur(''); setEnvoi(true)
    try { setVue(await appeler(emetteur, '/cours', {})); setCorrections([]); setApercu(null) } catch (e) { setErreur(e.message) }
    setEnvoi(false)
  }
  const rendre = (js, numeroter) => js.map((j, i) => <Jugement key={id(j)} j={j} rang={numeroter ? i + 1 : null} cols={cols} motifMin={vue.motif_min} onAjouter={ajouter} />)
  const montres = new Set([...p.jugements, ...p.sondage].map(id))

  return (
    <Card>
      <CardHeader title="Synthèse de l'enquête" subtitle={p.accord.length ? `${p.accord.map(x => x.nom).join(' · ')} — ${p.a_accepter} chiffre(s) attendent votre accord` : 'rien à accepter pour l’instant'} />
      <CardBody className="space-y-4">
        {erreur && <p className="text-xs text-red-400">{erreur}</p>}
        {dit && <p className="text-xs text-emerald-300">{dit}</p>}
        {vue.page.debats?.possible && <Decide d={vue.page.debats} valeur={p.valeur} cols={vue.page.ventes.colonnes} onLancer={eprouver} occupe={envoi} />}
        <ValeurAction v={p.valeur} signe={signe} dollars={dollars} />
        <AnneeQuiVient a={p.annee} avant={apercu ? apercu.avant.annee : null} />
        {p.exceptions.length > 0 && (
          <div className="rounded-lg border border-amber-800/60 bg-amber-950/20 p-3 space-y-1">
            <p className="text-xs font-semibold text-amber-300">À regarder ({p.exceptions.length})</p>
            {p.exceptions.map((x, i) => <p key={i} className="text-xs text-gray-300"><span className="text-gray-400">{x.ou} : </span>{x.quoi}</p>)}
          </div>
        )}
        {p.jugements.length > 0 && <div><p className="text-xs font-semibold text-gray-400 uppercase tracking-wide">Les cinq jugements qui pèsent le plus</p>{rendre(p.jugements, true)}</div>}
        <Repli niveau={2} ouvert titre="Ventes et marge, année par année"><Ventes v={p.ventes} resultat={p.resultat} produits={p.developpement.length} /></Repli>
        <Repli niveau={2} ouvert titre="Les chiffres tiennent-ils ensemble ?" resume={p.ensemble && p.ensemble.jugements.some(j => j.nature === 'objection') ? 'une objection' : ''}><Ensemble e={p.ensemble} onProposer={proposer} onCours={releverCours} enCours={envoi} /><Oublis o={vue.page.oublis} onLancer={eprouver} occupe={envoi} /></Repli>
        {(p.ensemble?.noir || vue.page.scenarios?.possible) && <Repli niveau={2} ouvert titre="Et si la thèse est fausse ?"><div className="mb-3"><Noir n={p.ensemble?.noir} /></div><Contraires s={vue.page.scenarios} cols={vue.page.ventes.colonnes} onLancer={eprouver} occupe={envoi} /></Repli>}
        {p.developpement.length > 0 && <Repli niveau={2} ouvert titre="Produits à venir" resume={`${p.developpement.length}`}><Produits ds={p.developpement} /></Repli>}
        {p.sondage.length > 0 && <Repli niveau={2} ouvert titre="Sondage — trois autres, tirés au hasard">{rendre(p.sondage)}</Repli>}
        {p.autres > 0 && <Repli niveau={2} titre="Tous les autres jugements" resume={`${p.autres}`}>{rendre(p.tous.filter(j => !montres.has(id(j))))}</Repli>}

        {(p.a_accepter > 0 || corrections.length > 0) && (
          <div className="rounded-lg border border-gray-700 bg-gray-950/60 p-3 space-y-2">
            {corrections.map((x, i) => (
              <div key={i} className="flex justify-between gap-3 text-xs text-gray-300"><span>Corrigé : {x.dit} — « {x.c.motif} »</span>
                <button type="button" className={LIEN} onClick={() => rejouer(corrections.filter((_, n) => n !== i))}>retirer</button></div>
            ))}
            <div className="flex flex-wrap items-center gap-3">
              <button type="button" className={`${BTN} bg-emerald-700 hover:bg-emerald-600`} disabled={envoi || !p.a_accepter} onClick={signer}>Donner mon accord</button>
              <span className="text-xs text-gray-400">{p.a_accepter} chiffre(s) entreront au classeur{corrections.length ? `, avec ${corrections.length} correction(s)` : ''}.</span>
            </div>
          </div>
        )}
      </CardBody>
    </Card>
  )
}

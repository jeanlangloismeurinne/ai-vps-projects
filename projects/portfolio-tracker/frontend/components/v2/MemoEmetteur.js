// Le mémo d'une société, votre décision et ce qu'on surveille ensuite (M11 — roadmap/V3/M11-memo-decision.md). Tout vient de /v2/emetteurs/{e}/seance : le mémo est la projection, par le
// serveur, de ce que l'enquête, les jugements et la valeur disent déjà. L'effet d'une signature est montré avant de signer ; signer, c'est au procès-verbal, sans retour. Rien de payant ne part d'ici.
import { useState, useEffect, useCallback } from 'react'
import { Card, CardBody, EmptyState } from './index'
import Repli from './Repli'
import { SeulDebat } from './ValeurAction'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8050'
const INPUT = 'w-full rounded-lg bg-gray-950 border border-gray-700 px-2 py-1 text-sm text-gray-200 focus:outline-none focus:border-emerald-600'
const BTN = 'px-3 py-1.5 text-xs font-semibold rounded-lg text-white disabled:opacity-50'
const LIEN = 'text-xs text-emerald-400 hover:text-emerald-300'
const H = 'text-xs font-semibold text-gray-400 uppercase tracking-wide'
const nb = (v, d) => Number(v).toLocaleString('fr-FR', { minimumFractionDigits: 0, maximumFractionDigits: d })
const pc = (v, d = 0) => `${nb(v * 100, d)} %`
const argent = signe => v => {
  if (v === null || v === undefined) return '—'
  const a = Math.abs(v)
  return a >= 1e9 ? `${nb(v / 1e9, a >= 1e11 ? 0 : 1)} Md${signe}` : `${nb(v / 1e6, a >= 1e8 ? 0 : 1)} M${signe}`
}
const EST_PART = v => v !== 'chiffre_affaires_de_la_ligne' && v !== 'montant_annuel'
const NIVEAU = { rien_a_signaler: ['rien à signaler', 'text-gray-400'], a_surveiller: ['à surveiller', 'text-amber-300'], alerte: ['alerte', 'text-red-300'], non_examine: ['non examiné', 'text-gray-500'] }
const ETATS = { aucune: ['Pas encore de décision', 'text-gray-400'], en_vigueur: ['Décision en vigueur', 'text-emerald-300'], a_revoir: ['Décision à revoir', 'text-amber-300'], close: ['Dossier clos par votre décision', 'text-gray-400'] }

// « 1.3e+12 $ sur 365 jours », « 0.8 part » : le chiffre du carnet, écrit comme on le lit.
function lisible(publie) {
  const m = /^(-?[\d.]+(?:e[+-]?\d+)?)(?: à (-?[\d.]+(?:e[+-]?\d+)?))? (\S+)(.*)$/.exec(publie || '')
  if (!m) return publie
  const dire = x => (['part', 'croissance', 'ratio'].includes(m[3]) ? pc(Number(x), 1) : /^[$€£]$/.test(m[3]) ? argent(m[3])(Number(x)) : `${nb(Number(x), 2)} ${m[3]}`)
  return `${dire(m[1])}${m[2] ? ` à ${dire(m[2])}` : ''}${m[4]}`
}

function Fait({ mot, f, classe }) {
  return <p className="text-gray-400"><span className={classe}>{mot} : </span>{f.quoi} : {lisible(f.publie)} — « {f.phrase} »{f.publie_le && `, ${f.publie_le}`} <a className={LIEN} href={f.adresse} target="_blank" rel="noreferrer">source</a></p>
}

function Bloc({ titre, children, classe = 'border-gray-800' }) {
  return <section className={`rounded-lg border ${classe} p-3 space-y-2 text-xs`}><h2 className={H}>{titre}</h2>{children}</section>
}

function Prix({ m, prix, dollars }) {
  const v = m.valeur, r = m.cours && v.possible && v.central > 0 ? m.cours.valeur / v.central : null
  return (
    <Bloc titre="Le prix et la valeur" classe="border-sky-900">
      {v.possible ? <p className="text-lg text-gray-100">{prix(v.central)} <span className="text-sm text-gray-400">par action d’après nos chiffres, entre {prix(v.bas)} et {prix(v.haut)}</span></p> : <p className="text-gray-300">Pas de valeur : {v.pourquoi}.</p>}
      {m.cours ? <p className="text-sm text-gray-300">Cours : {nb(m.cours.valeur, 2)} {m.signe} le {m.cours.le}{r !== null && (r <= 1 ? `, ${pc(1 - r)} sous notre valeur` : `, ${nb(r, 1)} fois notre valeur : le marché paie autre chose que ce que nous chiffrons`)}</p> : <p className="text-gray-500">Aucun cours connu.</p>}
      {v.suppose && <p className="text-sm text-sky-300">Le cours paie {dollars(v.suppose.ventes)} de ventes {v.suppose.au_sommet ? `au sommet (${v.suppose.an}), chances comprises` : `en ${v.suppose.an}`} ; nous en prévoyons {dollars(v.suppose.nous)}.</p>}
      <p className={m.chiffres.a_accepter ? 'text-amber-300' : 'text-gray-400'}>{m.chiffres.a_accepter ? `${m.chiffres.a_accepter} chiffres n’ont pas encore votre accord.` : m.chiffres.estimations.length ? 'Tous les chiffres ont votre accord.' : 'Aucun chiffre estimé.'}</p>
    </Bloc>
  )
}

function Chiffres({ m, dollars }) {
  if (!m.lignes.length) return null
  const passe = l => [...m.publies].filter(p => p.variable === l.variable && p.genre === 'exercice' && p.ligne.join('|') === l.ligne.join('|')).pop()
  return (
    <div className="overflow-x-auto"><table className="w-full">
      <thead><tr className="text-gray-500"><th className="text-left pr-3">Ventes, au central</th><th className="text-right px-2">publié</th>{m.annees.map(a => <th key={a.id} className="text-right px-2 whitespace-nowrap">{a.fin.slice(0, 7)}</th>)}</tr></thead>
      <tbody>
        {m.lignes.map(l => <tr key={l.nom} className="border-t border-gray-800"><td className="py-1 pr-3 text-gray-300">{l.nom}</td><td className="text-right px-2 whitespace-nowrap text-gray-500">{passe(l) ? dollars(passe(l).valeur) : '—'}</td>
          {m.annees.map(a => <td key={a.id} className="text-right px-2 whitespace-nowrap text-gray-200">{l.annees[a.id] ? dollars(l.annees[a.id].central) : '—'}</td>)}</tr>)}
        {m.resultat.length > 0 && <tr className="border-t border-gray-700"><td className="py-1 pr-3 text-gray-300">Résultat d’exploitation</td><td />{m.annees.map(a => { const r = m.resultat.find(z => z.colonne === a.id); return <td key={a.id} className="text-right px-2 whitespace-nowrap text-gray-200">{r ? dollars(r.resultat) : '—'}</td> })}</tr>}
      </tbody>
    </table></div>
  )
}

function Memo({ m, dollars, prix }) {
  const p = m.pertes, a = m.annee, n = p.noir
  return (
    <div className="space-y-3">
      <Prix m={m} prix={prix} dollars={dollars} />
      <Bloc titre="La thèse">{m.these ? <p className="text-sm text-gray-200">{m.these}</p> : <p className="text-gray-500">Pas encore écrite : lancez « Ce qui décide » dans la synthèse de l’enquête.</p>}<Chiffres m={m} dollars={dollars} />
        {m.a_venir.length > 0 && <p className="text-gray-400">Produits à venir, ventes au sommet, chances comprises : {m.a_venir.map(x => `${x.nom} ${dollars(x.espere)}`).join(' ; ')}.</p>}</Bloc>
      {m.debats.length > 0 && <Bloc titre="Ce qui décide" classe="border-emerald-900">
        {m.debats.map((d, i) => <div key={i} className={`space-y-1 ${i ? 'border-t border-gray-800 pt-2' : ''}`}>
          <p className="text-sm text-gray-200">{i + 1}. {d.question || d.nom}</p>
          {d.pour && <Fait mot="Pour" f={d.pour} classe="text-emerald-300" />}
          {d.contre ? <><Fait mot="Contre" f={d.contre} classe="text-red-300" />{d.parce_que && <p className="text-gray-300">{d.parce_que}</p>}</> : <p className="text-gray-500">Contre : aucun fait du carnet ne s’impose. Ce n’est pas une preuve.</p>}
          <SeulDebat d={d.seul} dollars={dollars} />
          {d.signe && <p className="text-gray-300"><span className="text-gray-500">Le premier signe d’une erreur : </span>{d.signe}</p>}
        </div>)}
      </Bloc>}
      <Bloc titre="Ce qui ferait perdre" classe="border-red-900">
        {p.scenarios.map(s => <p key={s.cause} className="flex justify-between gap-3 border-b border-gray-800 pb-1"><span className="text-gray-300">{s.cause}</span><span className="whitespace-nowrap text-amber-300">{s.valeur === null ? '—' : prix(s.valeur)}</span></p>)}
        {(m.valeur.issues || []).map(s => <p key={s.dit} className="flex justify-between gap-3 border-b border-gray-800 pb-1"><span className="text-gray-300">{s.dit}</span><span className="whitespace-nowrap text-amber-300">{prix(s.valeur)}</span></p>)}
        {p.objections.map(o => <p key={o.dit} className="flex justify-between gap-3 border-b border-gray-800 pb-1"><span className="text-gray-300">Si vous acceptez {o.dit}</span><span className="whitespace-nowrap text-amber-300">{prix(o.valeur)}</span></p>)}
        {n && n.genre === 'chute' && <p className="text-gray-400">Une chute comme ce métier en a connu coûterait {dollars(n.perte)} de résultat sur la période.</p>}
        {!p.scenarios.length && <p className="text-gray-500">Aucune cause de rupture cherchée : lancez « Et si la thèse est fausse ? » dans la synthèse.</p>}
        {p.constats.length > 0 && <Repli niveau={2} titre={`Ce que nos chiffres supposent ensemble (${p.constats.length})`}>{p.constats.map((c, i) => <p key={i} className="text-gray-400">{c.sens} : {c.mecanisme}</p>)}</Repli>}
      </Bloc>
      <Bloc titre="L’année en cours">
        {a.estime ? <p className="text-gray-300">Nos ventes : {dollars(a.estime.central)}, entre {dollars(a.estime.bas)} et {dollars(a.estime.haut)}. {a.consensus && !a.consensus.dit.startsWith('aucun') ? `Analystes : ${dollars(a.consensus.central)}. ` : 'Aucun consensus connu. '}{(a.direction || []).map(d => `Direction : ${dollars(d.central)}. `).join('')}</p> : null}
        <p className={a.hors ? 'text-amber-300' : 'text-gray-400'}>Verdict : {a.verdict}.</p>
      </Bloc>
      <Bloc titre="Ce qui sort de l’ordinaire">
        {m.arret && <p className="text-amber-300">Dossier arrêté : {m.arret}.</p>}
        {m.perimes.map(x => <p key={x} className="text-amber-300">{x[0].toUpperCase() + x.slice(1)}.</p>)}
        {(m.valeur.alertes || []).map(x => <p key={x} className="text-amber-300">À relire : {x}.</p>)}
        {m.filtres.filter(f => f.niveau !== 'rien_a_signaler').map(f => <p key={f.libelle} className={(NIVEAU[f.niveau] || ['', 'text-gray-300'])[1]}>{f.libelle.split(' — ')[0]} : {(NIVEAU[f.niveau] || [f.niveau])[0]}{f.niveau !== 'non_examine' && f.motifs[0] ? `, ${f.motifs[0]}` : ''}</p>)}
        {m.exceptions.map(g => <Repli key={g.ou} niveau={2} titre={`${g.ou} (${g.quoi.length})`}>{g.quoi.map((q, i) => <p key={i} className="text-gray-400">{q}</p>)}</Repli>)}
        {m.oublies.length > 0 && <Repli niveau={2} titre={`Des faits que nos prévisions n’ont jamais eus sous les yeux (${m.oublies.length})`}>{m.oublies.map((o, i) => <p key={i} className="text-gray-400">{o.dit} : {lisible(o.publie)}. {o.mecanisme} <a className={LIEN} href={o.adresse} target="_blank" rel="noreferrer">source</a></p>)}</Repli>}
        <p className="text-gray-500">Jamais examiné par l’outil : {m.non_examine.join(' ; ')}.{m.manques.length > 0 && ` À savoir : ${m.manques.join(' ; ')}.`}</p>
      </Bloc>
    </div>
  )
}

// Un signe à guetter : la phrase, et pour un chiffre publié ce que l'outil compare. Le seuil se saisit en millions ou en pour cent.
function Point({ p, m, v, revue, onChange, onRetirer }) {
  const lignes = [...m.lignes, ...m.activites, ...m.couts], cle = x => `${x.ligne.join('|')}|${x.variable}`
  const part = p.lecture !== 'niveau' || EST_PART(p.variable), f = part ? 100 : 1e-6
  const poser = x => onChange({ ...p, ...x })
  return (
    <div className="border-t border-gray-800 pt-2 space-y-1">
      <div className="flex gap-2"><textarea rows={2} className={INPUT} value={p.phrase} onChange={e => poser({ phrase: e.target.value })} aria-label="Ce qu’on verrait, et où" /><button type="button" className={LIEN} onClick={onRetirer}>retirer</button></div>
      <div className="flex flex-wrap items-center gap-2">
        <select className={`${INPUT} !w-auto max-w-full`} value={p.sorte} aria-label="Qui le lit" onChange={e => poser(e.target.value === 'chiffre' && !p.ligne && lignes.length ? { sorte: 'chiffre', ligne: lignes[0].ligne, variable: lignes[0].variable, periode: 'trimestre', lecture: 'niveau', sens: 'sous', seuil: 0 } : { sorte: e.target.value })}>
          {Object.entries(v.sortes_dites).map(([k, x]) => <option key={k} value={k}>{x}</option>)}</select>
        {p.sorte === 'chiffre' && <>
          <select className={`${INPUT} !w-auto max-w-full`} aria-label="Ligne" value={cle(p)} onChange={e => { const x = lignes.find(z => cle(z) === e.target.value); poser({ ligne: x.ligne, variable: x.variable, periode: x.variable === 'chiffre_affaires_de_la_ligne' ? p.periode : 'exercice' }) }}>{lignes.map(x => <option key={cle(x)} value={cle(x)}>{x.nom}</option>)}</select>
          <select className={`${INPUT} !w-auto max-w-full`} aria-label="Période" value={p.periode} onChange={e => poser({ periode: e.target.value })}><option value="trimestre">au trimestre</option><option value="exercice">à l’année</option></select>
          <select className={`${INPUT} !w-auto max-w-full`} aria-label="Lecture" value={p.lecture} onChange={e => poser({ lecture: e.target.value, seuil: 0 })}>{Object.entries(v.lectures_dites).map(([k, x]) => <option key={k} value={k}>{x}</option>)}</select>
          <select className={`${INPUT} !w-auto max-w-full`} aria-label="Sens" value={p.sens} onChange={e => poser({ sens: e.target.value })}><option value="sous">sous</option><option value="au_dessus">au-dessus de</option></select>
          <input type="number" step="any" className={`${INPUT} !w-28`} aria-label="Seuil" value={Number((p.seuil * f).toFixed(part ? 2 : 0))} onChange={e => poser({ seuil: Number(e.target.value) / f })} /><span className="text-gray-400">{part ? '%' : `M${m.signe}`}</span>
        </>}
        <label className="text-gray-500 flex items-center gap-1">au plus tard le <input type="date" className={`${INPUT} !w-auto max-w-full`} value={p.attendu_le || revue} onChange={e => poser({ attendu_le: e.target.value })} /></label>
      </div>
    </div>
  )
}

const plus = jours => { const d = new Date(); d.setDate(d.getDate() + jours); return d.toISOString().slice(0, 10) }

function Decider({ v, m, prix, appeler, onSigne, occupe }) {
  const vide = useCallback(() => ({ decision: '', conviction: '', motif: '', marge: v.regles.marge_exigee * 100, motif_marge: '', revue_le: plus(v.regles.revue_jours), conditions: '', reponses: {}, points: v.propose }), [v])
  const [s, setS] = useState(vide)
  const [x, setX] = useState(null)
  const [err, setErr] = useState('')
  const poser = z => { setS(o => ({ ...o, ...z })); setX(null) }
  const suivie = ['investir', 'attendre'].includes(s.decision)
  const corps = () => ({ empreinte: m.empreinte, decision: s.decision, conviction: s.conviction, motif: s.motif, marge_exigee: Number(s.marge) / 100, motif_marge: s.motif_marge, revue_le: suivie ? s.revue_le : '',
    conditions: s.conditions.split('\n').filter(z => z.trim()), reponses: Object.entries(s.reponses).filter(([, r]) => r.reponse).map(([objection, r]) => ({ objection, reponse: r.reponse, motif: r.motif || '' })),
    points: suivie ? s.points.map(({ deja_vrai, rang, ...p }) => p) : [] })
  const examiner = async () => { setErr(''); try { setX(await appeler('/examiner', corps())) } catch (e) { setErr(e.message) } }
  const signer = async () => { setErr(''); try { onSigne(await appeler('/decision', corps())); setS(vide()); setX(null) } catch (e) { setErr(e.message) } }
  const choix = Object.entries(v.decisions_dites).filter(([k]) => k !== 'sortir' || v.suivi.decision?.decision === 'investir')
  return (
    <Bloc titre={v.suivi.etat === 'aucune' ? 'Votre décision' : 'Une nouvelle décision'} classe="border-emerald-900">
      <div className="flex flex-wrap gap-2" role="group" aria-label="Décision">{choix.map(([k, mot]) => <button key={k} type="button" aria-pressed={s.decision === k} className={`${BTN} ${s.decision === k ? 'bg-emerald-700' : 'bg-gray-700 hover:bg-gray-600'}`} onClick={() => poser({ decision: k })}>{mot}</button>)}</div>
      {s.decision && <>
        <div className="flex flex-wrap items-center gap-3">
          <label className="flex items-center gap-2 text-gray-400">Conviction <select className={`${INPUT} !w-auto max-w-full`} value={s.conviction} onChange={e => poser({ conviction: e.target.value })}><option value="">choisir</option>{['faible', 'moyenne', 'forte'].map(c => <option key={c}>{c}</option>)}</select></label>
          <label className="flex items-center gap-2 text-gray-400">Marge exigée sous notre valeur <input type="number" className={`${INPUT} !w-20`} value={s.marge} onChange={e => poser({ marge: e.target.value })} /> %</label>
          {suivie && <label className="flex items-center gap-2 text-gray-400">Revue le <input type="date" className={`${INPUT} !w-auto max-w-full`} value={s.revue_le} onChange={e => poser({ revue_le: e.target.value })} /></label>}
        </div>
        {Math.abs(Number(s.marge) / 100 - v.regles.marge_exigee) > 1e-9 && <input className={INPUT} placeholder={`Pourquoi une marge différente de ${pc(v.regles.marge_exigee)} ?`} value={s.motif_marge} onChange={e => poser({ motif_marge: e.target.value })} />}
        <textarea rows={3} className={INPUT} placeholder="Votre motif, en quelques phrases" aria-label="Votre motif" value={s.motif} onChange={e => poser({ motif: e.target.value })} />
        <textarea rows={2} className={INPUT} placeholder="Vos conditions, une par ligne (facultatif)" aria-label="Vos conditions" value={s.conditions} onChange={e => poser({ conditions: e.target.value })} />
        {m.pertes.objections.map(o => { const r = s.reponses[o.dit] || {}; const dire = z => poser({ reponses: { ...s.reponses, [o.dit]: { ...r, ...z } } }); return (
          <div key={o.dit} className="space-y-1"><p className="text-gray-300">Que répondez-vous à {o.dit} ? Elle mènerait à {prix(o.valeur)}.</p>
            <div className="flex flex-wrap gap-2">{[['retenue', 'Je la retiens'], ['repoussee', 'Je la repousse']].map(([k, mot]) => <button key={k} type="button" aria-pressed={r.reponse === k} className={`${BTN} ${r.reponse === k ? 'bg-emerald-700' : 'bg-gray-700 hover:bg-gray-600'}`} onClick={() => dire({ reponse: k })}>{mot}</button>)}</div>
            {r.reponse === 'repoussee' && <input className={INPUT} placeholder="Pourquoi ?" value={r.motif || ''} onChange={e => dire({ motif: e.target.value })} />}</div>) })}
        {suivie && <div className="space-y-2"><p className="text-gray-300">Les signes à guetter ({s.points.length} sur {v.regles.points_max}). Pour un chiffre publié, le seuil proposé est ce que le bas de notre fourchette laisse encore à faire.</p>
          {s.points.map((p, i) => <Point key={i} p={p} m={m} v={v} revue={s.revue_le} onChange={z => poser({ points: s.points.map((q, j) => (j === i ? z : q)) })} onRetirer={() => poser({ points: s.points.filter((_, j) => j !== i) })} />)}
          {s.points.length < v.regles.points_max && <button type="button" className={LIEN} onClick={() => poser({ points: [...s.points, { phrase: '', sorte: 'dehors', origine: '' }] })}>ajouter un signe</button>}</div>}
        {x && <div className="rounded-lg bg-gray-950 p-2 space-y-1">
          {x.prix_max !== null && <p className="text-sm text-gray-200">Prix maximal : {nb(x.prix_max, 2)} {m.signe}{m.cours && ` (cours : ${nb(m.cours.valeur, 2)})`}</p>}
          {x.refus.map(r => <p key={r} className="text-red-300">Impossible : {r}.</p>)}
          {x.reserves.map(r => <p key={r} className="text-amber-300">Réserve inscrite : {r}.</p>)}
          {!x.refus.length && !x.reserves.length && <p className="text-gray-400">Aucune réserve.</p>}
        </div>}
        <div className="flex flex-wrap items-center gap-3">
          <button type="button" className={`${BTN} bg-gray-700 hover:bg-gray-600`} disabled={occupe} onClick={examiner}>Voir ce que cela donne</button>
          <button type="button" className={`${BTN} bg-emerald-700 hover:bg-emerald-600`} disabled={occupe || !x || x.refus.length > 0} onClick={signer}>Signer au procès-verbal</button>
          <span className="text-gray-500">Une décision signée ne s’efface pas : une autre la remplace.</span>
        </div>
      </>}
      {err && <p className="text-red-400">{err}</p>}
    </Bloc>
  )
}

function Suivi({ v, prix, dollars, appeler, onFait, occupe }) {
  const s = v.suivi, d = s.decision, [mot, classe] = ETATS[s.etat]
  const [lu, setLu] = useState({})
  const [err, setErr] = useState('')
  if (!d) return null
  const faire = async (chemin, corps) => { setErr(''); try { onFait(await appeler(chemin, corps)) } catch (e) { setErr(e.message) } }
  const val = c => (c.variable && EST_PART(c.variable) ? z => pc(z, 1) : dollars)
  const Ligne = ({ c, couleur }) => <div className="border-t border-gray-800 py-1 flex justify-between gap-3"><p className={couleur}>{c.nom ? `${c.nom} : ` : ''}{c.dit}{c.variable && c.observe !== null ? ` — ${val(c)(c.observe)}${c.bas !== null ? `, attendu entre ${val(c)(c.bas)} et ${val(c)(c.haut)}` : ''}` : ''} <span className="text-gray-500">{c.le}</span> {c.adresse && <a className={LIEN} href={c.adresse} target="_blank" rel="noreferrer">lire</a>}{c.phrase && [c.phrase, ...(c.autres || [])].map((p, i) => <span key={i} className="block text-gray-500">« {p} »</span>)}{c.voix && <span className="block text-gray-600">Relevé par un modèle, {c.voix} avis sur {c.avis} ; phrase retrouvée mot pour mot dans le document.</span>}</p>
    {c.niveau === 'a_lire' && <button type="button" className={LIEN} disabled={occupe} onClick={() => faire('/reponse', { constat: c.rang, reponse: 'lu' })}>lu</button>}</div>
  return (
    <Bloc titre={mot} classe={s.etat === 'a_revoir' ? 'border-amber-700' : 'border-gray-700'}>
      <p className={`text-sm ${classe}`}>{v.decisions_dites[d.decision]}, conviction {d.conviction}, le {d.le}{d.revue_le && ` ; revue le ${d.revue_le}`}{d.prix_max !== null && ` ; prix maximal ${nb(d.prix_max, 2)} ${v.memo?.signe || d.photo.signe}`}</p>
      <p className="text-gray-200">{d.motif}</p>
      {d.conditions.map(c => <p key={c} className="text-gray-300">Condition : {c}</p>)}
      <p className="text-gray-500">Ce jour-là : valeur {d.valeur.central === null || d.valeur.central === undefined ? 'non conclue' : prix(d.valeur.central)}{d.cours && `, cours ${nb(d.cours.valeur, 2)}`}. C’est à ces chiffres que tout se compare ensuite.</p>
      {d.reserves.length > 0 && <Repli niveau={2} titre={`Réserves inscrites (${d.reserves.length})`}>{d.reserves.map(r => <p key={r} className="text-gray-400">{r}</p>)}</Repli>}
      {s.revues.map((c, i) => <Ligne key={i} c={c} couleur="text-amber-300" />)}
      {s.a_lire.length > 0 && <Repli niveau={2} ouvert titre={`À lire (${s.a_lire.length})`}>{s.a_lire.map(c => <Ligne key={c.rang} c={c} couleur="text-gray-300" />)}</Repli>}
      {s.points.length > 0 && <Repli niveau={2} ouvert titre="Les signes à guetter">{s.points.map(p => {
        const l = lu[p.rang] ?? '', k = p.dernier
        return <div key={p.rang} className="border-t border-gray-800 py-1 space-y-1">
          <p className="text-gray-200">{p.phrase}</p>
          <p className="text-gray-500">{p.sorte === 'chiffre' ? `L’outil lit ${p.nom}, ${v.lectures_dites[p.lecture]} ${p.periode === 'trimestre' ? 'du trimestre' : 'de l’année'} : alerte ${p.sens === 'sous' ? 'sous' : 'au-dessus de'} ${p.lecture !== 'niveau' || EST_PART(p.variable) ? pc(p.seuil, 1) : dollars(p.seuil)}` : 'L’outil le cherche dans les documents de la société ; à confirmer par vous'}, au plus tard le {p.attendu_le}.</p>
          <p className={k && (k.franchi || k.niveau !== 'dit') ? 'text-amber-300' : 'text-gray-400'}>{k ? `${k.le} : ${k.genre === 'vous' ? (k.franchi ? 'constaté par vous, ' : 'pas constaté, ') : ''}${k.dit}` : 'Rien lu à ce jour.'}</p>
          {p.sorte !== 'chiffre' && s.etat !== 'close' && <div className="flex flex-wrap items-center gap-2"><input className={`${INPUT} !w-64`} placeholder="Où l’avez-vous lu ?" aria-label="Où l’avez-vous lu ?" value={l} onChange={e => setLu({ ...lu, [p.rang]: e.target.value })} />
            <button type="button" className={LIEN} disabled={occupe || l.trim().length < 10} onClick={() => faire('/reponse', { point: p.rang, reponse: 'constate', motif: l })}>constaté</button>
            <button type="button" className={LIEN} disabled={occupe || l.trim().length < 10} onClick={() => faire('/reponse', { point: p.rang, reponse: 'pas_constate', motif: l })}>pas constaté</button></div>}
        </div>
      })}</Repli>}
      {s.dits.length > 0 && <Repli niveau={2} titre={`Lu sans rien à signaler (${s.dits.length})`}>{s.dits.map(c => <Ligne key={c.rang} c={c} couleur="text-gray-400" />)}</Repli>}
      {s.lectures.length > 0 && <Repli niveau={2} titre={`Documents ouverts par l’outil (${s.lectures.length})`}>{s.lectures.map(c => <p key={c.rang} className={`border-t border-gray-800 py-1 ${c.genre === 'lecture' ? 'text-gray-400' : 'text-amber-300'}`}>{c.titre} : {c.dit} <span className="text-gray-600">{c.le}</span> {c.adresse && <a className={LIEN} href={c.adresse} target="_blank" rel="noreferrer">lire</a>}</p>)}<p className="text-gray-500">Dépensé en lecture : {nb(s.lectures.reduce((t, c) => t + (c.usd || 0), 0), 3)} $.</p></Repli>}
      {s.etat !== 'close' && <div className="flex flex-wrap items-center gap-3"><button type="button" className={`${BTN} bg-gray-700 hover:bg-gray-600`} disabled={occupe} onClick={() => faire('/veille', {})}>Vérifier maintenant (gratuit)</button>
        <span className="text-gray-500">{s.passage ? `Dernier passage : ${s.passage.le}.` : 'Aucun passage encore ; un par jour de bourse, à 22 h 55, avec lecture des documents neufs et message Slack s’il y a du neuf.'}</span></div>}
      {(s.passage?.pannes || []).map(p => <p key={p} className="text-amber-300">Non surveillé : {p}.</p>)}
      {s.avant.length > 0 && <Repli niveau={2} titre={`Décisions précédentes (${s.avant.length})`}>{s.avant.map(a => <p key={a.rang} className="text-gray-400">{a.le} : {v.decisions_dites[a.decision]}, conviction {a.conviction}. {a.motif}</p>)}</Repli>}
      {err && <p className="text-red-400">{err}</p>}
    </Bloc>
  )
}

export default function MemoEmetteur({ emetteur }) {
  const [v, setV] = useState(null)
  const [err, setErr] = useState('')
  const [occupe, setOccupe] = useState(false)
  const appeler = useCallback(async (chemin, corps) => {
    setOccupe(true)
    try {
      const r = await fetch(`${API}/v2/emetteurs/${encodeURIComponent(emetteur)}/seance${chemin}`, corps && { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corps) })
      const d = await r.json().catch(() => ({}))
      if (!r.ok) throw new Error(typeof d.detail === 'string' ? d.detail : `Refusé (code ${r.status}).`)
      return d
    } finally { setOccupe(false) }
  }, [emetteur])
  useEffect(() => { appeler('').then(setV).catch(e => setErr(e.message)) }, [appeler])
  if (!v) return <p className="text-xs text-gray-500">{err || 'Chargement…'}</p>
  const m = v.memo, signe = m ? m.signe : v.suivi.decision?.photo.signe || ''
  const prix = z => (z === null || z === undefined ? '—' : `${nb(z, Math.abs(z) < 20 ? 1 : 0)} ${signe}`), dollars = argent(signe)
  return (
    <Card><CardBody>
      <div className="space-y-3">
        <Suivi v={v} prix={prix} dollars={dollars} appeler={appeler} onFait={setV} occupe={occupe} />
        {m ? <><Memo m={m} dollars={dollars} prix={prix} /><Decider key={m.empreinte} v={v} m={m} prix={prix} appeler={appeler} onSigne={setV} occupe={occupe} /></> : <EmptyState title="Pas encore de mémo" description={v.attente} />}
      </div>
    </CardBody></Card>
  )
}

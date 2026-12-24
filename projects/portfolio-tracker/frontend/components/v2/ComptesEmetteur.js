// Les comptes d'un émetteur, sur la page de l'émetteur (M4 C11) : la famille de comptes (et votre
// correction), les comptes au gabarit maison (chaque case avec son état et son origine), les bouclages,
// les ratios maison recalculés, les titres de participation, la ventilation publiée et son périmètre, ce
// qui manque et ce que les comptes ont demandé, l'historique des versions classées. Tout vient de
// GET /v2/emetteurs/{e}/comptes ; libellés des lignes et des états lus dans le gabarit servi.
import { Fragment, useState, useEffect, useCallback } from 'react'
import { Card, CardHeader, CardBody, Badge, KeyValue, Dl, EmptyState } from './index'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8050'

const INPUT = 'w-full rounded-lg bg-gray-950 border border-gray-700 px-3 py-1.5 text-sm text-gray-200 focus:outline-none focus:border-emerald-600'
const BTN = 'px-3 py-1.5 text-xs font-semibold rounded-lg bg-emerald-700 hover:bg-emerald-600 text-white disabled:opacity-50'

// L'état d'une case, dit comme dans un fonds (affichage seulement ; vocabulaire de la reconstitution).
const ETATS = {
  depose: { libelle: 'déposée', classe: 'text-gray-100' },
  par_difference: { libelle: 'par différence', classe: 'text-sky-300' },
  par_somme: { libelle: 'par somme', classe: 'text-sky-300' },
  calcule: { libelle: 'calculée', classe: 'text-violet-300' },
  compte_zero: { libelle: 'zéro déclaré', classe: 'text-gray-400' },
  non_depose: { libelle: 'non déposée', classe: 'text-gray-600' },
}
const DECISIONS = {
  deja_hors: 'déjà hors du capital', separe: 'séparés', range_ailleurs: 'rangés ailleurs',
  non_localise: 'emplacement non lu', non_rapproche: 'non rapprochés', refuse: 'refusé',
}

const fr = (v, d = 0) => Number(v).toLocaleString('fr-FR', { minimumFractionDigits: d, maximumFractionDigits: d })
const millions = v => (v === null || v === undefined ? '—' : fr(v / 1e6))

function detailDe(data, code) {
  const d = data && data.detail
  if (typeof d === 'string') return d
  if (Array.isArray(d)) return d.map(x => x.msg).join(' ; ')
  return `Refusé (code ${code}).`
}

function Titre({ children }) {
  return <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wide">{children}</h3>
}

function Tableau({ entetes, children }) {
  return (
    <div className="overflow-x-auto rounded-xl border border-gray-800">
      <table className="w-full text-xs">
        <thead className="bg-gray-900 text-gray-400">
          <tr>{entetes.map((h, i) => <th key={i} className={`py-2 px-3 font-medium ${i ? 'text-right' : 'text-left'}`}>{h}</th>)}</tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  )
}

// ── La famille de comptes, et votre correction ───────────────────────────────────────────────

function Famille({ f, familles, emetteur, onFait }) {
  const [famille, setFamille] = useState(f.id)
  const [motif, setMotif] = useState('')
  const [err, setErr] = useState(null)
  const [busy, setBusy] = useState(false)
  const [ouvert, setOuvert] = useState(false)

  async function soumettre(e) {
    e.preventDefault()
    setBusy(true); setErr(null)
    try {
      const r = await fetch(`${API}/v2/emetteurs/${encodeURIComponent(emetteur)}/comptes/famille`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ famille, motif }),
      })
      const data = await r.json().catch(() => ({}))
      if (!r.ok) { setErr(detailDe(data, r.status)); return }
      setOuvert(false); setMotif(''); onFait(data)
    } catch (_) {
      setErr('Le serveur ne répond pas.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-2">
      <Dl>
        <KeyValue label="Famille de comptes" value={<span>{f.libelle} <Badge variant={f.auteur === 'systeme' ? 'gray' : 'amber'}>{f.auteur === 'systeme' ? 'déterminée par le système' : `corrigée par ${f.auteur}`}</Badge></span>} />
        <KeyValue label="Pourquoi" value={f.motif} />
        {f.recoupement && <KeyValue label="Recoupement" value={f.recoupement} />}
      </Dl>
      {!ouvert && <button type="button" className="text-xs text-sky-400 hover:text-sky-300" onClick={() => setOuvert(true)}>Corriger la famille…</button>}
      {ouvert && (
        <form onSubmit={soumettre} className="flex flex-col sm:flex-row gap-3 sm:items-end">
          <label className="block space-y-1">
            <span className="text-xs text-gray-400">Famille</span>
            <select className={INPUT} value={famille} onChange={e => setFamille(e.target.value)}>
              {familles.map(x => <option key={x.id} value={x.id}>{x.libelle}{x.a_un_gabarit ? '' : ' (sans gabarit : aucun compte)'}</option>)}
            </select>
          </label>
          <label className="block space-y-1 flex-1">
            <span className="text-xs text-gray-400">Pourquoi (obligatoire)</span>
            <input className={INPUT} value={motif} onChange={e => setMotif(e.target.value)} required minLength={10} />
          </label>
          <button type="submit" className={BTN} disabled={busy}>Corriger</button>
        </form>
      )}
      {err && <p className="text-xs text-red-400">{err}</p>}
    </div>
  )
}

// ── Les comptes au gabarit ───────────────────────────────────────────────────────────────────

function origineDe(c) {
  const e = ETATS[c.etat] || { libelle: c.etat }
  const lignes = [e.libelle]
  if (c.equation) lignes.push(c.equation)
  for (const o of c.origines || []) {
    lignes.push(`${o.concept || ''} — ${o.form || ''} ${o.accn || ''}${o.filed ? ` déposé le ${o.filed}` : ''}`.trim())
  }
  return lignes.join('\n')
}

function Etat({ etat, periodes, cases }) {
  const cols = periodes.filter(p => p.cadrage === etat.cadrage)
  if (!cols.length) return null
  return (
    <div className="space-y-2">
      <Titre>{etat.libelle} <span className="normal-case text-gray-500">(millions)</span></Titre>
      <Tableau entetes={['', ...cols.map(p => p.nature === 'exercice' ? p.fin.slice(0, 4) : p.libelle)]}>
        {etat.lignes.map(l => (
          <tr key={l.id} className="border-t border-gray-800/60">
            <td className="py-1 px-3 text-gray-300">{l.libelle}</td>
            {cols.map(p => {
              const c = cases[`${l.id}|${p.id}`]
              if (!c) return <td key={p.id} className="py-1 px-3 text-right text-gray-700">·</td>
              const e = ETATS[c.etat] || { classe: 'text-gray-300' }
              return <td key={p.id} title={origineDe(c)} className={`py-1 px-3 text-right font-mono ${e.classe}`}>{millions(c.valeur)}</td>
            })}
          </tr>
        ))}
      </Tableau>
    </div>
  )
}

function Legende() {
  return (
    <p className="text-xs text-gray-500 flex flex-wrap gap-x-4 gap-y-1">
      {Object.entries(ETATS).map(([k, e]) => <span key={k} className={e.classe}>■ {e.libelle}</span>)}
      <span>— survolez une case pour son origine (concept, dépôt, date).</span>
    </p>
  )
}

function Bouclages({ bouclages }) {
  const ecarts = bouclages.filter(x => x.statut !== 'ok')
  return (
    <div className="space-y-2">
      <Titre>Bouclage des totaux</Titre>
      <p className="text-xs text-gray-400">
        {bouclages.length - ecarts.length} / {bouclages.length} équations retombent sur le total publié
        {ecarts.length ? ' ; les écarts sont publiés avec leur montant, jamais absorbés :' : '.'}
      </p>
      {ecarts.length > 0 && (
        <Tableau entetes={['Équation', 'Période', 'Écart (millions)']}>
          {ecarts.map((x, i) => (
            <tr key={i} className="border-t border-gray-800/60">
              <td className="py-1 px-3 text-gray-300">{x.equation}</td>
              <td className="py-1 px-3 text-right">{x.periode}</td>
              <td className="py-1 px-3 text-right font-mono text-amber-300">{millions(x.ecart)}</td>
            </tr>
          ))}
        </Tableau>
      )}
    </div>
  )
}

// ── Les ratios maison (recalculés à chaque lecture) ──────────────────────────────────────────

function valeurRatio(cle, v) {
  if (v === null || v === undefined) return '—'
  if (Math.abs(v) >= 1e5) return `${millions(v)} M`
  if (cle.startsWith('taux')) return `${fr(v * 100, 1)} %`
  if (cle.startsWith('rotation')) return `${fr(v, 2)} ×`
  return `${fr(v, 1)} %`
}

function Ratios({ ratios }) {
  if (!ratios) return null
  const cles = ratios.exercices.length ? Object.keys(ratios.exercices[0]).filter(k => k !== 'fin') : []
  return (
    <div className="space-y-2">
      <Titre>Ratios maison <span className="normal-case text-gray-500">(conventions {ratios.version_ratios}, recalculés à la lecture)</span></Titre>
      <ul className="space-y-1 text-xs">
        {ratios.synthese.map(r => (
          <li key={r.id} className="text-gray-300">
            <span className="font-medium">{r.libelle}</span> :{' '}
            {r.valeur !== null && r.valeur !== undefined
              ? <span className="font-mono text-emerald-300">{fr(r.valeur, 1)} {r.unite}</span>
              : <span className="text-gray-500">non établi — {r.motif}</span>}
          </li>
        ))}
      </ul>
      {cles.length > 0 && (
        <Tableau entetes={['Exercice clos le', ...cles.map(k => k.replaceAll('_', ' '))]}>
          {ratios.exercices.map(l => (
            <tr key={l.fin} className="border-t border-gray-800/60">
              <td className="py-1 px-3 text-gray-300">{l.fin}</td>
              {cles.map(k => <td key={k} title={l[k]?.motif || ''} className="py-1 px-3 text-right font-mono">{valeurRatio(k, l[k]?.valeur)}</td>)}
            </tr>
          ))}
        </Tableau>
      )}
    </div>
  )
}

// ── Reclassements et titres de participation ─────────────────────────────────────────────────

function Titres({ classements, participations }) {
  if (!classements.length && !participations.length) return null
  return (
    <div className="space-y-2">
      <Titre>Reclassements et titres de participation</Titre>
      {classements.map((c, i) => (
        <p key={i} className="text-xs text-gray-300">
          <Badge variant={c.origine === 'exception' ? 'amber' : 'gray'}>{c.origine === 'exception' ? 'exception' : 'règle générale'}</Badge>{' '}
          {c.concepts.join(', ')} → {c.ligne} — {c.motif}{c.piece ? ` (pièce : ${c.piece})` : ''}
        </p>
      ))}
      {participations.length > 0 && (
        <Tableau entetes={['Bilan au', 'Ligne du bilan', 'Montant (millions)', 'Décision', 'Motif']}>
          {participations.map((p, i) => (
            <tr key={i} className="border-t border-gray-800/60 align-top">
              <td className="py-1 px-3">{p.instant}</td>
              <td className="py-1 px-3 font-mono text-right">{p.ligne_du_bilan || '—'}</td>
              <td className="py-1 px-3 font-mono text-right">{millions(p.montant)}</td>
              <td className="py-1 px-3 text-right">{DECISIONS[p.decision] || p.decision}{p.vers ? ` → ${p.vers}` : ''}</td>
              <td className="py-1 px-3 text-right text-gray-400">{p.motif}</td>
            </tr>
          ))}
        </Tableau>
      )}
    </div>
  )
}

// ── La ventilation publiée et son périmètre ──────────────────────────────────────────────────

function Axe({ axe, v, lignes }) {
  const cellules = v.cellules.filter(c => c.axe === axe && c.origine !== 'anterieur')
  if (!cellules.length) return null
  const periodes = [...new Set(cellules.map(c => c.periode))].sort().slice(-4)
  const ligneDe = id => lignes[id] || id
  const series = {}
  for (const c of cellules) {
    const k = `${c.ligne}|${c.membre}`
    series[k] = series[k] || { ligne: c.ligne, libelle: c.libelle || c.membre, val: {} }
    series[k].val[c.periode] = c
  }
  const decoupages = v.decoupages.filter(d => d.axe === axe)
  const perimetres = v.perimetres.filter(p => p.axe === axe)
  const raccords = v.raccords.filter(r => r.axe === axe && r.niveau === 'total' && ['non_ventile', 'incomplet'].includes(r.statut))
  return (
    <div className="space-y-2">
      <p className="text-xs font-semibold text-gray-300">{axe}</p>
      <Tableau entetes={['Ligne', 'Membre', ...periodes]}>
        {Object.values(series).map((s, i) => (
          <tr key={i} className="border-t border-gray-800/60">
            <td className="py-1 px-3 text-gray-400">{ligneDe(s.ligne)}</td>
            <td className="py-1 px-3 text-gray-300">{s.libelle}</td>
            {periodes.map(p => {
              const c = s.val[p]
              return <td key={p} title={c ? `${c.origine} — ${c.concept} — dépôt ${c.depot}` : ''} className={`py-1 px-3 text-right font-mono ${c && c.origine === 'passage' ? 'text-sky-300' : ''}`}>{c ? millions(c.valeur) : '·'}</td>
            })}
          </tr>
        ))}
      </Tableau>
      {decoupages.length > 1 && (
        <p className="text-xs text-gray-400">Découpages superposés, raccordés à part, jamais additionnés : {decoupages.map(d => `${d.id} (${d.motif})`).join(' ; ')}</p>
      )}
      {perimetres.map((p, i) => (
        <p key={i} className="text-xs text-gray-400">
          Périmètre ({ligneDe(p.ligne)}) : {p.decoupages_successifs} découpage(s){p.comparable_depuis ? `, série comparable depuis le ${p.comparable_depuis}` : ''}
          {p.exclut.length ? ` ; la série exclut : ${p.exclut.join(' ; ')}` : ''}
        </p>
      ))}
      {raccords.length > 0 && (
        <p className="text-xs text-gray-500">
          Non raccordés au total publié : {raccords.map(r => `${ligneDe(r.ligne)} ${r.periode} (reste ${millions(r.reste)})`).join(' ; ')}
        </p>
      )}
    </div>
  )
}

function Ventilation({ v, lignes }) {
  if (!v) return null
  return (
    <div className="space-y-3">
      <Titre>Ventilation publiée <span className="normal-case text-gray-500">({v.statut}, {v.rapports.length} rapport(s) lu(s), millions)</span></Titre>
      {v.axes.map(a => <Axe key={a} axe={a} v={v} lignes={lignes} />)}
      {(v.non_rattaches.length > 0 || v.sous_details > 0) && (
        <p className="text-xs text-gray-500">
          {v.non_rattaches.length} fait(s) publié(s) sans ligne du gabarit (listés, jamais perdus) ; {v.sous_details} sous-détail(s) compté(s).
        </p>
      )}
      {[...v.conflits, ...v.refus].map((x, i) => <p key={i} className="text-xs text-amber-300">{x}</p>)}
    </div>
  )
}

// ── Ce qui manque, ce que les comptes ont demandé, l'historique ──────────────────────────────

function Manques({ manques, demandes }) {
  if (!manques.length && !demandes.length) return null
  return (
    <div className="space-y-2">
      <Titre>Ce qui manque et ce qui a été demandé</Titre>
      <ul className="space-y-1 text-xs text-gray-300">
        {manques.map((m, i) => <li key={i}><span className="text-amber-300">{m.libelle}</span>{m.detail ? ` — ${m.detail}` : ''}</li>)}
        {demandes.map((d, i) => <li key={`d${i}`} className="text-gray-400">Demandé à la collecte : « {d.genre} »{d.depuis ? ` depuis le ${d.depuis}` : ''} — {d.motif}</li>)}
      </ul>
    </div>
  )
}

function Historique({ versions, corrections }) {
  return (
    <div className="space-y-1 text-xs text-gray-400">
      <Titre>Versions classées</Titre>
      <p>{versions.map((h, i) => <span key={i} className="mr-3">{h.etabli_le} <span className="font-mono text-gray-600">{h.empreinte.slice(0, 8)}</span></span>)}</p>
      {corrections.length > 0 && corrections.map((c, i) => (
        <p key={i}>Correction du {c.le} par {c.auteur} : {c.famille} — {c.motif}</p>
      ))}
    </div>
  )
}

// ── La carte ─────────────────────────────────────────────────────────────────────────────────

export default function ComptesEmetteur({ emetteur }) {
  const [vue, setVue] = useState(null)
  const [err, setErr] = useState(null)

  const charger = useCallback(async () => {
    try {
      const r = await fetch(`${API}/v2/emetteurs/${encodeURIComponent(emetteur)}/comptes`)
      const data = await r.json().catch(() => ({}))
      if (!r.ok) { setErr(detailDe(data, r.status)); return }
      setVue(data); setErr(null)
    } catch (_) {
      setErr('Le serveur ne répond pas.')
    }
  }, [emetteur])

  useEffect(() => { charger() }, [charger])

  if (err) return <Card><CardBody><p className="text-xs text-red-400">Comptes : {err}</p></CardBody></Card>
  if (!vue) return null
  const e = vue.etablissement
  if (!e) {
    return (
      <Card>
        <CardHeader title="Comptes" />
        <CardBody><EmptyState title="Aucun compte établi" description="Les comptes sont établis au passage du dossier, dès que la collecte a rangé les données comptables structurées." /></CardBody>
      </Card>
    )
  }
  const c = e.comptes
  const cases = Object.fromEntries(c.cases.map(x => [`${x.ligne}|${x.periode}`, x]))
  const lignes = Object.fromEntries((vue.gabarit || []).flatMap(s => s.lignes.map(l => [l.id, l.libelle])))
  return (
    <Card>
      <CardHeader title="Comptes"
        subtitle={`Version du ${e.etabli_le} (${vue.versions.length} classée(s)) — gabarit ${c.version_gabarit || '—'}, contrat ${c.version_contrat}. Tout est calculé : personne ne juge ici.`} />
      <CardBody>
        <div className="space-y-6">
          <Famille f={c.famille} familles={vue.familles} emetteur={emetteur} onFait={setVue} />
          {c.etat !== 'reconstitues' && <p className="text-sm text-amber-300">Aucun compte reconstitué : {c.etat === 'famille_sans_gabarit' ? 'cette famille de comptes n\'a pas de gabarit (jamais des comptes industriels pour une banque)' : 'aucune période lisible dans les données structurées'}.</p>}
          {c.cases.length > 0 && <Legende />}
          {(vue.gabarit || []).map(s => <Etat key={s.id} etat={s} periodes={c.periodes} cases={cases} />)}
          {c.bouclages.length > 0 && <Bouclages bouclages={c.bouclages} />}
          <Ratios ratios={vue.ratios} />
          <Titres classements={c.classements} participations={c.participations} />
          <Ventilation v={c.ventilation} lignes={lignes} />
          <Manques manques={c.manques} demandes={e.demandes} />
          <Historique versions={vue.versions} corrections={vue.corrections} />
        </div>
      </CardBody>
    </Card>
  )
}

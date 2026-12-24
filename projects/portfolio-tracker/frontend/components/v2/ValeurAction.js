// Ce que vaut l'action d'après nos chiffres, et ce que le cours suppose (M10, `page.valeur`). Tout est calculé par le module « Valorisation » : ici, on montre.
import Repli from './Repli'

const nb = (v, d) => Number(v).toLocaleString('fr-FR', { minimumFractionDigits: 0, maximumFractionDigits: d })
const pc = (v, d = 0) => `${nb(v * 100, d)} %`

function Regle({ v, prix }) {
  const points = [v.bas, v.central, v.haut, ...(v.cours ? [v.cours.valeur] : [])]
  const max = Math.max(...points) * 1.08 || 1
  const x = z => `${Math.max(0, Math.min(100, (z / max) * 100))}%`
  return (
    <div className="pt-1 pb-6" role="img" aria-label={`Valeur entre ${prix(v.bas)} et ${prix(v.haut)}, centrale ${prix(v.central)}${v.cours ? `, cours ${prix(v.cours.valeur)}` : ''}`}>
      <div className="relative h-3 rounded bg-gray-800">
        <div className="absolute h-3 rounded bg-emerald-900" style={{ left: x(v.bas), width: `calc(${x(v.haut)} - ${x(v.bas)})` }} />
        <div className="absolute h-3 w-0.5 bg-emerald-300" style={{ left: x(v.central) }} />
        {v.cours && <div className="absolute -top-1 h-5 w-0.5 bg-amber-300" style={{ left: x(v.cours.valeur) }}>
          <span className="absolute top-5 -translate-x-1/2 whitespace-nowrap text-xs text-amber-300">cours</span></div>}
      </div>
    </div>
  )
}

const ISSUE = 'flex justify-between gap-3 border-t border-gray-800 py-1'

// Ce débat à lui seul : où faudrait-il qu'il se tranche pour que le cours soit juste ?
export function SeulDebat({ d, dollars }) {
  if (!d) return null
  const f = d.genre === 'marge' ? v => pc(v) : dollars
  const quoi = d.genre === 'marge' ? `marge d’exploitation en ${d.an}` : d.genre === 'sommet' ? `ventes au sommet (${d.an}), chances comprises` : `ventes de ${d.an}`
  if (d.il_faudrait === null) return <p className="text-sky-300">Le cours : ce débat seul, tranché au pire comme au mieux, ne suffit pas à l’expliquer.</p>
  const place = d.bas === undefined ? '' : d.il_faudrait < d.bas ? ', sous notre bas' : d.il_faudrait > d.haut ? ', au-dessus même de notre haut' : ', dans notre fourchette'
  return <p className="text-sky-300">Le cours, si tout se jouait ici, suppose {f(d.il_faudrait)} de {quoi}, contre {f(d.nous)} chez nous{place}.</p>
}

export default function ValeurAction({ v, signe, dollars }) {
  if (!v) return null
  if (!v.possible) return <p className="text-xs text-gray-500">Valeur de l’action : non conclue, {v.pourquoi}.</p>
  const prix = z => `${nb(z, z < 20 ? 1 : 0)} ${signe}`
  const s = v.suppose, m = v.morceaux
  const rapport = v.cours && v.central > 0 ? v.cours.valeur / v.central : null
  return (
    <div className="rounded-lg border border-sky-900 p-3 space-y-2 text-xs">
      <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide">Ce que vaut l’action d’après nos chiffres</p>
      <p className="text-lg text-gray-100">{prix(v.central)} <span className="text-sm text-gray-400">entre {prix(v.bas)} et {prix(v.haut)}</span>{v.avant !== undefined && v.avant !== null && <span className="text-sm text-amber-300"> · {prix(v.avant)} avant vos corrections</span>}</p>
      {v.cours && <p className="text-sm text-gray-300">Cours : {nb(v.cours.valeur, 2)} {signe} le {v.cours.le}{rapport !== null && (rapport <= 1 ? `, soit ${pc(1 - rapport)} sous notre valeur (marge de sécurité)` : `, soit ${nb(rapport, 1)} fois notre valeur : aucune marge de sécurité`)}.</p>}
      <Regle v={v} prix={prix} />
      {s && <p className="text-sm text-sky-300">Le cours paie {dollars(s.ventes)} de ventes {s.au_sommet ? `au sommet (${s.an}), chances comprises` : `en ${s.an}`} ; nous en prévoyons {dollars(s.nous)}{s.bas !== null && s.ventes < s.bas ? `, et ${dollars(s.bas)} toutes lignes au bas` : ''}.</p>}
      {v.cours && !s && <p className="text-gray-500">Aucun niveau de ventes, à nos marges, ne ramène au cours.</p>}
      {v.rendement_au_cours !== null && <p className="text-gray-400">Acheter au cours et voir nos chiffres se réaliser rapporterait {pc(v.rendement_au_cours)} par an ; nous en demandons {pc(v.taux.taux, 1)}.</p>}
      {v.alertes.map((a, i) => <p key={i} className="text-amber-300">À revoir : {a}.</p>)}
      {v.manques.map((a, i) => <p key={i} className="text-gray-500">À savoir : {a}.</p>)}

      <Repli niveau={2} ouvert titre="Ce qui déplace le plus la valeur">
        {v.leviers.map(l => <p key={l.nom} className={ISSUE}><span className="text-gray-300">{l.nom}</span><span className="whitespace-nowrap text-gray-200">−{prix(Math.abs(l.moins))} · +{prix(l.plus)}</span></p>)}
        {v.objections.map(o => <p key={o.dit} className={ISSUE}><span className="text-amber-300">Si vous acceptez {o.dit}</span><span className="whitespace-nowrap text-gray-200">{prix(o.valeur)}</span></p>)}
        <p className="text-gray-500 pt-1">Chaque ligne va seule au bas puis au haut de notre fourchette. Elles ne se trompent pas toutes le même jour : la fourchette de la valeur ne les additionne pas.{v.objections.length > 0 ? ' Tant que vous n’avez pas tranché une objection, elle élargit cette fourchette.' : ''}</p>
      </Repli>
      {(v.issues.length > 0 || v.scenarios.length > 0) && <Repli niveau={2} ouvert titre="Ce qu’elle vaudrait si…">
        {[...v.issues, ...v.scenarios].map(x => <p key={x.dit} className={ISSUE}><span className="text-gray-300">{x.dit}</span><span className="whitespace-nowrap text-gray-200">{prix(x.valeur)}</span></p>)}
        <p className="text-gray-500 pt-1">Ces cas ne sont pas dans la fourchette, et aucune probabilité ne leur est donnée.</p>
      </Repli>}
      <Repli niveau={2} titre="Comment elle se calcule">
        <div className="space-y-1 text-gray-400">
          <p>Méthode : {v.methode_dite}.</p>
          <p>Par action : {prix(m.caisse)} en caisse, {prix(m.plan)} des cinq années détaillées, {prix(m.suite)} jusqu’à la dixième, {prix(m.apres)} ensuite{v.part_apres_dix_ans !== null ? ` (${pc(v.part_apres_dix_ans)})` : ''}.</p>
          <p>Taux : {pc(v.taux.taux, 1)}, soit l’emprunt d’État à dix ans ({pc(v.taux.etat_10_ans, 2)}, {v.taux.source}, {v.taux.le}) plus {pc(v.taux.prime, 1)}. Le même pour toutes les sociétés.</p>
          {v.croissance_finale !== 0 && <p>Après la dixième année : {pc(v.croissance_finale, 1)} de croissance par an{v.marge_du_metier !== null ? ` ; la marge au-dessus de celle du métier (${pc(v.marge_du_metier)}) s’use peu à peu` : ''}.</p>}
          {v.benefice_annee_2 && <p>Bénéfice de la deuxième année : notre valeur en fait {nb(v.benefice_annee_2.valeur, 0)} fois{v.benefice_annee_2.cours ? `, le cours ${nb(v.benefice_annee_2.cours, 0)} fois` : ''}.</p>}
          <p>Les actions données aux salariés sont comptées comme un coût ; les actions futures ne sont donc pas comptées une seconde fois.</p>
          <div className="overflow-x-auto"><table className="w-full">
            <thead><tr className="text-gray-500"><th className="text-left pr-3">Année</th><th className="text-right px-2">Ventes</th><th className="text-right px-2">Résultat</th><th className="text-right px-2">Impôt</th><th className="text-right px-2">Argent dégagé</th></tr></thead>
            <tbody>{v.annees.map(a => <tr key={a.an} className="border-t border-gray-800">{[a.an, dollars(a.ventes), dollars(a.resultat), dollars(a.impot), dollars(a.flux)].map((c, i) => <td key={i} className={`py-0.5 whitespace-nowrap ${i ? 'text-right px-2' : 'pr-3'}`}>{c}</td>)}</tr>)}</tbody>
          </table></div>
        </div>
      </Repli>
    </div>
  )
}

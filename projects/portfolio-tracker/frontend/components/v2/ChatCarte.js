// LE CHAT DE LA RELECTURE — lot 5b-1 de M6 (spécification validée le 2026-12-19 ; maquette :
// https://claude.ai/artifact/ARpoPzjUYTHpiiMKBrNden). Il répond en citant les pièces du dossier — chaque extrait est
// retrouvé mot pour mot par le serveur, ou marqué « non retrouvé » — et peut proposer des corrections du tableau,
// déjà rejouées par le serveur sur vos corrections en cours. Rien ne passe du chat à la carte sans vous : une
// proposition se qualifie puis se confirme, et entre alors au journal comme un glisser-déposer. La conversation
// n'est gardée nulle part (elle vit le temps de la page) ; seule la dépense de chaque question est rangée.
// « Il manque X » (lot 5b-2) : quand aucune pièce ne parle de ce qui manque, le chat propose une recherche ciblée ;
// votre clic la range (gratuit), la tâche de fond la lance, et la carte est relevée une fois ses documents lus — même
// validée. Ce qu'elle devient s'affiche sous le chat (« Vos recherches ciblées »).
// La zone de saisie suit le dernier message : en haut au début, elle descend avec la discussion, et le fil défile
// au-delà de la hauteur de l'écran.
import { useState, useEffect, useRef } from 'react'
import { geste, versServeur, QUALIFS } from './TableauLignes'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8050'
const usd = x => `${Number(x || 0).toFixed(3).replace('.', ',')} $`

export default function ChatCarte({ vue, emetteur, journal, setJournal, demande, setRecherches }) {
  const c = vue.carte
  const [fil, setFil] = useState([])
  const [saisie, setSaisie] = useState('')
  const [attente, setAttente] = useState(false)
  const [budget, setBudget] = useState(vue.chat || null)
  const bas = useRef(null)

  useEffect(() => { if (bas.current) bas.current.scrollIntoView({ block: 'nearest' }) }, [fil, attente])
  useEffect(() => { if (demande) envoyer(demande.texte, demande.ligne) }, [demande]) // eslint-disable-line react-hooks/exhaustive-deps

  async function envoyer(texte, ligne = null) {
    const q = (texte || '').trim()
    if (!q || attente) return
    setFil(f => [...f, { qui: 'vous', texte: q }])
    setAttente(true)
    try {
      const r = await fetch(`${API}/v2/emetteurs/${encodeURIComponent(emetteur)}/carte/chat`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ carte: c.empreinte, question: q, ligne, gestes: journal.map(versServeur) }),
      })
      const data = await r.json().catch(() => null)
      if (!r.ok) {
        setFil(f => [...f, { qui: 'systeme', texte: (data && data.detail) || `erreur ${r.status}` }])
      } else {
        if (data.budget) setBudget(data.budget)
        setFil(f => [...f, { qui: 'analyste', ...data, journalVu: journal.length,
          propositions: (data.propositions || []).map(p => ({ ...p, etat: 'ouverte', qualification: '' })) }])
      }
    } catch (e) {
      setFil(f => [...f, { qui: 'systeme', texte: String(e) }])
    } finally { setAttente(false) }
  }

  function majProposition(m, k, maj) {
    setFil(f => f.map((x, i) => i !== m ? x : { ...x, propositions: x.propositions.map((p, j) => j === k ? { ...p, ...maj } : p) }))
  }
  function confirmer(m, k) {
    const p = fil[m].propositions[k]
    if (!p.qualification) { majProposition(m, k, { erreur: 'Qualifiez-la d’abord.' }); return }
    setJournal(j => [...j, geste(p.geste.genre, p.geste.ligne, { vers: p.geste.vers, noms: p.geste.noms,
      texte: `${p.description} (proposée par le chat)`, qualification: p.qualification })])
    majProposition(m, k, { etat: 'confirmee', erreur: '' })
  }

  async function chercher(m, sujet) {
    majMessage(m, { rechercheEtat: 'envoi', rechercheErreur: '' })
    try {
      const r = await fetch(`${API}/v2/emetteurs/${encodeURIComponent(emetteur)}/carte/recherche`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ carte: c.empreinte, sujet }),
      })
      const data = await r.json().catch(() => null)
      if (!r.ok) { majMessage(m, { rechercheEtat: 'refusee', rechercheErreur: (data && data.detail) || `erreur ${r.status}` }); return }
      majMessage(m, { rechercheEtat: 'demandee' })
      if (setRecherches && data && data.recherches) setRecherches(data.recherches)
    } catch (e) { majMessage(m, { rechercheEtat: 'refusee', rechercheErreur: String(e) }) }
  }
  function majMessage(m, maj) { setFil(f => f.map((x, i) => i !== m ? x : { ...x, ...maj })) }

  const soumettre = e => { e.preventDefault(); const t = saisie; setSaisie(''); envoyer(t) }
  const plein = budget && budget.depense_usd >= budget.plafond_usd

  return (
    <div className="flex flex-col gap-2 rounded-xl border border-gray-800 p-3">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <p className="text-xs font-semibold text-gray-200">Chat de l’analyste</p>
        {budget && <p className="text-[11px] text-gray-500">dépense depuis votre validation : {usd(budget.depense_usd)} sur {usd(budget.plafond_usd)}</p>}
      </div>
      <p className="text-[11px] text-gray-500">« Pourquoi ? » sur une ligne, ou votre question. Il répond en citant les pièces du dossier
        et peut proposer des corrections : rien ne change sans votre confirmation.</p>

      <div className="flex flex-col gap-2 overflow-y-auto overscroll-contain" style={{ maxHeight: 'calc(100dvh - 12rem)' }}>
        {fil.map((m, i) => <Message key={i} m={m} i={i} journal={journal} majProposition={majProposition} confirmer={confirmer}
          chercher={chercher} />)}
        {attente && <p className="text-[11px] text-gray-500">L’analyste lit les pièces…</p>}
        <div ref={bas} />
      </div>

      <form onSubmit={soumettre} className="flex gap-2">
        <label htmlFor="chat-carte" className="sr-only">Votre question</label>
        <input id="chat-carte" value={saisie} onChange={e => setSaisie(e.target.value)} disabled={attente || plein}
          placeholder={plein ? 'Plafond atteint : validez la carte pour rouvrir le chat' : 'Pourquoi… ? Que faire de… ?'}
          maxLength={600}
          className="flex-1 min-w-0 rounded-lg bg-gray-950 border border-gray-700 px-3 py-2 text-xs text-gray-200" />
        <button type="submit" disabled={attente || plein || !saisie.trim()}
          className="rounded-lg bg-blue-700 px-3 text-xs font-semibold text-white disabled:opacity-40">Envoyer</button>
      </form>
    </div>
  )
}

function Message({ m, i, journal, majProposition, confirmer, chercher }) {
  if (m.qui === 'vous') {
    return <div className="self-end max-w-[92%] rounded-lg bg-blue-900/60 px-3 py-2 text-xs text-gray-100">{m.texte}</div>
  }
  if (m.qui === 'systeme') {
    return <div className="self-start max-w-[92%] rounded-lg border border-amber-900 px-3 py-2 text-xs text-amber-300">{m.texte}</div>
  }
  return (
    <div className="self-start max-w-[96%] space-y-2 rounded-lg bg-gray-900 px-3 py-2 text-xs text-gray-200">
      {m.statut === 'en_echec' ? <p className="text-red-300">{m.raison}</p> : <p className="whitespace-pre-line">{m.reponse}</p>}
      {(m.citations || []).map((ct, k) => (
        <div key={k} className="rounded border border-gray-800 bg-gray-950 px-2 py-1.5">
          <p className="italic text-gray-300">« {ct.extrait} »</p>
          <p className={`text-[10px] ${ct.retrouvee ? 'text-emerald-400' : 'text-red-400'}`}>
            {ct.retrouvee ? 'retrouvé mot pour mot dans la pièce' : 'citation NON retrouvée dans la pièce'}
            {ct.citee && ct.citee.origines && <span className="text-gray-500"> · {ct.citee.origines.genre || 'document'}
              {ct.citee.origines.publie_le ? ` du ${ct.citee.origines.publie_le}` : ''}
              {ct.citee.origines.adresse && <> · <a className="underline" href={ct.citee.origines.adresse} target="_blank" rel="noreferrer">source</a></>}</span>}
          </p>
        </div>
      ))}
      {(m.propositions || []).map((p, k) => (
        <div key={k} className="rounded border border-amber-700 px-2 py-2 space-y-1">
          <p className="text-[10px] font-semibold text-amber-400">Correction proposée — rien n’est appliqué sans vous</p>
          <p className="font-semibold text-gray-100">{p.description}</p>
          {p.motif && <p className="text-gray-400">{p.motif}</p>}
          <p className="text-[10px] text-gray-500">{p.avant.length} ligne(s) → {p.apres.length} ligne(s)</p>
          {m.journalVu !== journal.length && p.etat === 'ouverte' && (
            <p className="text-[10px] text-amber-400">Vos corrections ont changé depuis : le serveur la rejouera, un conflit éventuel s’affichera au journal.</p>
          )}
          {p.etat === 'ouverte' ? (
            <div className="flex flex-wrap items-center gap-1.5">
              <span className="text-[10px] text-gray-500">Elle tient :</span>
              {Object.entries(QUALIFS).map(([q, l]) => (
                <button key={q} onClick={() => majProposition(i, k, { qualification: q, erreur: '' })}
                  className={`rounded px-1.5 py-0.5 border text-[11px] ${p.qualification === q ? 'border-emerald-500 text-emerald-300' : 'border-gray-700 text-gray-400 hover:text-gray-200'}`}>{l}</button>
              ))}
              <button onClick={() => confirmer(i, k)} className="rounded bg-blue-700 px-2 py-0.5 text-[11px] font-semibold text-white">Confirmer</button>
              <button onClick={() => majProposition(i, k, { etat: 'ecartee' })} className="rounded border border-gray-700 px-2 py-0.5 text-[11px] text-gray-400">Écarter</button>
              {p.erreur && <span className="text-[11px] text-red-400">{p.erreur}</span>}
            </div>
          ) : (
            <p className={`text-[11px] ${p.etat === 'confirmee' ? 'text-emerald-400' : 'text-gray-500'}`}>
              {p.etat === 'confirmee' ? 'Confirmée : ajoutée à vos corrections (journal du tableau).' : 'Écartée : rien n’a changé.'}
            </p>
          )}
        </div>
      ))}
      {m.recherche && (
        <div className="rounded border border-blue-800 px-2 py-2 space-y-1">
          <p className="text-[10px] font-semibold text-blue-300">Il manque « {m.recherche.sujet} » ?</p>
          <p className="text-[11px] text-gray-400">Aucune pièce du dossier n’en parle. Une recherche ciblée va chercher le document ;
            la carte sera relevée de nouveau à son arrivée (même validée) et vos corrections rejouées.</p>
          {!m.rechercheEtat || m.rechercheEtat === 'refusee' ? (
            <button onClick={() => chercher(i, m.recherche.sujet)} className="rounded bg-blue-700 px-2 py-0.5 text-[11px] font-semibold text-white">
              Chercher « {m.recherche.sujet} »</button>
          ) : m.rechercheEtat === 'envoi' ? <p className="text-[11px] text-gray-500">Envoi…</p> : (
            <p className="text-[11px] text-emerald-400">Demandée : suivez-la sous le chat (« Vos recherches ciblées »).</p>
          )}
          {m.rechercheErreur && <p className="text-[11px] text-amber-300">{m.rechercheErreur}</p>}
        </div>
      )}
      {m.recherche_ecartee && <p className="text-[10px] text-gray-500">Recherche non proposée : {m.recherche_ecartee}.</p>}
      {(m.ecartees || []).length > 0 && (
        <p className="text-[10px] text-gray-500">{m.ecartees.length} proposition(s) écartée(s) par le contrôle (ne s’appliquaient pas).</p>
      )}
      <p className="text-[10px] text-gray-600">{usd(m.depense_usd)}{m.renvoyee ? ' · réponse renvoyée une fois par le contrôle' : ''}</p>
    </div>
  )
}

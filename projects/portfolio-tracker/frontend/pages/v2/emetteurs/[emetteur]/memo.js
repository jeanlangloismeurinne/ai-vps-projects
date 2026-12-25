import Link from 'next/link'
import { useRouter } from 'next/router'
import MemoEmetteur from '../../../../components/v2/MemoEmetteur'

export default function PageMemo() {
  const { emetteur } = useRouter().query
  if (!emetteur) return null
  return (
    <div className="max-w-4xl mx-auto p-4 space-y-4">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h1 className="text-xl font-semibold text-gray-100">Mémo et décision — {emetteur}</h1>
        <Link href={`/v2/emetteurs/${encodeURIComponent(emetteur)}`} className="text-xs text-emerald-400 hover:text-emerald-300">Tout le dossier</Link>
      </div>
      <MemoEmetteur key={emetteur} emetteur={emetteur} />
    </div>
  )
}

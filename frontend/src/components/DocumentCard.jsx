import { Link } from 'react-router-dom'
import { getDocumentTypeMeta } from '../lib/documentTypes'

function formatDate(iso) {
  return new Date(iso).toLocaleDateString(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  })
}

export default function DocumentCard({ document, onDelete }) {
  const typeMeta = getDocumentTypeMeta(document.type)
  const preview = document.summary || document.content || ''

  return (
    <div className="group flex flex-col rounded-xl border border-slate-200 bg-white p-5 shadow-sm transition hover:shadow-md">
      <div className="flex items-start justify-between gap-2">
        <span className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${typeMeta.className}`}>
          {typeMeta.label}
        </span>
        <div className="flex items-center gap-1 opacity-0 transition group-hover:opacity-100">
          <Link
            to={`/documents/${document.id}/edit`}
            className="rounded-md p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
            aria-label="Edit"
            title="Edit"
          >
            <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor" className="h-4 w-4">
              <path d="M13.586 3.586a2 2 0 1 1 2.828 2.828l-8.5 8.5a2 2 0 0 1-.848.504l-3 .857a.5.5 0 0 1-.618-.618l.857-3a2 2 0 0 1 .504-.848l8.5-8.5Z" />
            </svg>
          </Link>
          <button
            onClick={() => onDelete(document)}
            className="rounded-md p-1.5 text-slate-400 hover:bg-red-50 hover:text-red-600"
            aria-label="Delete"
            title="Delete"
          >
            <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor" className="h-4 w-4">
              <path
                fillRule="evenodd"
                d="M8.75 1A2.75 2.75 0 0 0 6 3.75v.443c-.795.077-1.584.176-2.365.298a.75.75 0 1 0 .23 1.482l.149-.022.841 10.518A2.75 2.75 0 0 0 7.596 19h4.807a2.75 2.75 0 0 0 2.742-2.53l.841-10.52.149.023a.75.75 0 0 0 .23-1.482A41.03 41.03 0 0 0 14 4.193V3.75A2.75 2.75 0 0 0 11.25 1h-2.5ZM10 4c.84 0 1.673.025 2.5.075V3.75c0-.69-.56-1.25-1.25-1.25h-2.5c-.69 0-1.25.56-1.25 1.25v.325C8.327 4.025 9.16 4 10 4Z"
                clipRule="evenodd"
              />
            </svg>
          </button>
        </div>
      </div>

      <Link to={`/documents/${document.id}/edit`} className="mt-3 block">
        <h3 className="line-clamp-1 text-base font-semibold text-slate-900">{document.title}</h3>
        {preview && <p className="mt-1 line-clamp-2 text-sm text-slate-500">{preview}</p>}
      </Link>

      {document.tags.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-1.5">
          {document.tags.map((tag) => (
            <span key={tag} className="rounded-full bg-slate-100 px-2 py-0.5 text-xs text-slate-600">
              #{tag}
            </span>
          ))}
        </div>
      )}

      <div className="mt-4 text-xs text-slate-400">{formatDate(document.created_at)}</div>
    </div>
  )
}

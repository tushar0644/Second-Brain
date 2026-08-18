export const DOCUMENT_TYPES = [
  { value: 'note', label: 'Note', className: 'bg-sky-50 text-sky-700' },
  { value: 'pdf', label: 'PDF', className: 'bg-rose-50 text-rose-700' },
  { value: 'url', label: 'URL', className: 'bg-violet-50 text-violet-700' },
  { value: 'document', label: 'Document', className: 'bg-slate-100 text-slate-700' },
  { value: 'meeting', label: 'Meeting', className: 'bg-amber-50 text-amber-700' },
  { value: 'learning', label: 'Learning', className: 'bg-emerald-50 text-emerald-700' },
  { value: 'job_description', label: 'Job description', className: 'bg-fuchsia-50 text-fuchsia-700' },
  { value: 'project', label: 'Project', className: 'bg-indigo-50 text-indigo-700' },
]

const BY_VALUE = Object.fromEntries(DOCUMENT_TYPES.map((t) => [t.value, t]))

export function getDocumentTypeMeta(value) {
  return BY_VALUE[value] || { value, label: value, className: 'bg-slate-100 text-slate-700' }
}

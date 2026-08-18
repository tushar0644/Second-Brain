import { useState } from 'react'

export default function TagInput({ tags, onChange }) {
  const [draft, setDraft] = useState('')

  const addTag = (raw) => {
    const value = raw.trim().toLowerCase()
    if (!value || tags.includes(value)) return
    onChange([...tags, value])
  }

  const removeTag = (value) => {
    onChange(tags.filter((t) => t !== value))
  }

  const handleKeyDown = (event) => {
    if (event.key === 'Enter' || event.key === ',') {
      event.preventDefault()
      addTag(draft)
      setDraft('')
    } else if (event.key === 'Backspace' && !draft && tags.length > 0) {
      removeTag(tags[tags.length - 1])
    }
  }

  return (
    <div className="flex flex-wrap items-center gap-2 rounded-md border border-slate-300 px-3 py-2 focus-within:border-indigo-500 focus-within:ring-1 focus-within:ring-indigo-500">
      {tags.map((tag) => (
        <span
          key={tag}
          className="flex items-center gap-1 rounded-full bg-indigo-50 px-2.5 py-1 text-xs font-medium text-indigo-700"
        >
          {tag}
          <button
            type="button"
            onClick={() => removeTag(tag)}
            className="text-indigo-400 hover:text-indigo-700"
            aria-label={`Remove tag ${tag}`}
          >
            ×
          </button>
        </span>
      ))}
      <input
        type="text"
        value={draft}
        onChange={(e) => setDraft(e.target.value)}
        onKeyDown={handleKeyDown}
        onBlur={() => {
          if (draft.trim()) {
            addTag(draft)
            setDraft('')
          }
        }}
        placeholder={tags.length === 0 ? 'Add tags (press Enter)' : ''}
        className="min-w-[8rem] flex-1 border-none text-sm outline-none"
      />
    </div>
  )
}

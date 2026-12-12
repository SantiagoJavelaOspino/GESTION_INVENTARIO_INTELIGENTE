import { Sun, Moon, Monitor } from 'lucide-react'
import { useAppearance } from '../../context/AppearanceContext'

const options = [
  { value: 'day', label: 'Día', Icon: Sun },
  { value: 'night', label: 'Noche', Icon: Moon },
  { value: 'system', label: 'Sistema', Icon: Monitor },
]

export default function AppearanceSelector() {
  const { preference, choose } = useAppearance()
  return (
    <div className="px-3 py-4 border-t border-slate-700 shrink-0">
      <p id="appearance-label" className="text-xs font-semibold text-slate-300 mb-2">Apariencia</p>
      <div role="group" aria-labelledby="appearance-label" className="grid grid-cols-3 gap-1">
        {options.map(({ value, label, Icon }) => (
          <button
            key={value}
            type="button"
            aria-pressed={preference === value}
            onClick={() => choose(value)}
            className={`min-h-12 flex flex-col items-center justify-center gap-1 rounded-lg text-xs font-medium focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-400 ${preference === value ? 'bg-emerald-700 text-white' : 'text-slate-300 hover:bg-slate-800'}`}
          >
            <Icon size={16} aria-hidden="true" />
            {label}
          </button>
        ))}
      </div>
      <p className="text-xs text-slate-400 mt-2">Sistema sigue el tema de tu dispositivo.</p>
    </div>
  )
}

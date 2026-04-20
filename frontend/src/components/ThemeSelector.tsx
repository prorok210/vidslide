interface ThemeSelectorProps {
  selectedTheme: string;
  onThemeChange: (theme: string) => void;
}

const THEMES = [
  { id: 'corporate', name: 'Corporate', colors: ['#003366', '#666666', '#0066CC'] },
  { id: 'creative', name: 'Creative', colors: ['#FF6B35', '#00BFA6', '#FFD700'] },
  { id: 'minimal', name: 'Minimal', colors: ['#1A1A1A', '#666666', '#333333'] },
  { id: 'dark', name: 'Dark', colors: ['#1E1E2E', '#BB86FC', '#03DAC6'] },
  { id: 'academic', name: 'Academic', colors: ['#1B2A4A', '#8B1A1A', '#DAA520'] },
];

export function ThemeSelector({ selectedTheme, onThemeChange }: ThemeSelectorProps) {
  return (
    <div className="mb-6">
      <p className="text-sm font-medium text-white/80 mb-2">Theme</p>
      <div className="flex flex-wrap gap-2">
        {THEMES.map((theme) => (
          <button
            key={theme.id}
            type="button"
            onClick={() => onThemeChange(theme.id)}
            className={`px-3 py-2 rounded-lg cursor-pointer transition-all ${
              selectedTheme === theme.id
                ? 'ring-2 ring-purple-400 bg-white/20'
                : 'bg-white/5 hover:bg-white/10'
            }`}
          >
            <span className="text-white text-xs font-medium">{theme.name}</span>
            <div className="flex gap-1 mt-1">
              {theme.colors.map((color, i) => (
                <div
                  key={i}
                  className="w-3 h-3 rounded-full"
                  style={{ backgroundColor: color }}
                />
              ))}
            </div>
          </button>
        ))}
      </div>
    </div>
  );
}

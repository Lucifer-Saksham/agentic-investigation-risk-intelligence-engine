function applyAppearance(value) {
  document.documentElement.dataset.theme =
    value === 'system' ? (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light') : value
}
try {
  applyAppearance(localStorage.getItem('appearance') || 'system')
} catch {
  applyAppearance('system')
}

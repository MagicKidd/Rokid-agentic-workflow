const roles = { gemini: ['G', '#2c6fbf'], opus: ['C', '#995334'], codex: ['CX', '#256847'], deepseek: ['D', '#4353ad'], uxreview: ['UX', '#555c70'] };
export const AVATARS = Object.fromEntries(Object.entries(roles).map(([role, [label, color]]) => {
  const icon = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect width="100" height="100" fill="${color}"/><text x="50" y="62" text-anchor="middle" font-family="system-ui" font-size="32" fill="white">${label}</text></svg>`;
  return [role, 'data:image/svg+xml,' + encodeURIComponent(icon)];
}));

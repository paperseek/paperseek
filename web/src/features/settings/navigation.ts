const preference = "paperseek.settings.section";
export const sections = ["general", "models", "sources", "user"] as const;

export function settingsHome() {
  try {
    const last = localStorage.getItem(preference);
    return "/settings/" + (sections.find(section => section === last) || "general");
  } catch {
    return "/settings/general";
  }
}

export function rememberSection(section: string) {
  try { localStorage.setItem(preference, section); } catch { /* Storage disabled. */ }
}

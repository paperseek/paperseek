import { computed, reactive } from "vue";

export type ThemeMode = "system" | "light" | "dark";

const STORAGE_KEY = "paperseek.theme";

function initialTheme(): ThemeMode {
  try {
    const stored = globalThis.localStorage?.getItem(STORAGE_KEY);
    if (stored === "light" || stored === "dark" || stored === "system") return stored;
  } catch {
    /* Private browsing. */
  }
  return "system";
}

function prefersDark(): boolean {
  try {
    return Boolean(globalThis.matchMedia?.("(prefers-color-scheme: dark)").matches);
  } catch {
    return false;
  }
}

const state = reactive({
  mode: initialTheme() as ThemeMode,
  systemDark: prefersDark(),
});

function syncDom(): void {
  if (typeof document === "undefined") return;
  const dark = state.mode === "dark" || (state.mode === "system" && state.systemDark);
  document.documentElement.classList.toggle("dark", dark);
  document.documentElement.style.colorScheme = dark ? "dark" : "light";
}

if (typeof globalThis.matchMedia === "function") {
  try {
    const media = globalThis.matchMedia("(prefers-color-scheme: dark)");
    media.addEventListener("change", (event) => {
      state.systemDark = event.matches;
      syncDom();
    });
  } catch {
    /* Legacy WebView fallback. */
  }
}

// Apply before Vue mounts so dark-mode reloads never flash white.
syncDom();

export function useTheme() {
  const isDark = computed(() => state.mode === "dark" || (state.mode === "system" && state.systemDark));
  const setTheme = (mode: ThemeMode) => {
    state.mode = mode;
    syncDom();
    try {
      globalThis.localStorage?.setItem(STORAGE_KEY, mode);
    } catch {
      /* Ignore storage quota errors. */
    }
  };
  return {
    theme: computed(() => state.mode),
    isDark,
    setTheme,
  };
}

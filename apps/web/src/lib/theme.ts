"use client";

import { useEffect } from "react";

const KEY = "documind.theme";

export function useTheme() {
  useEffect(() => {
    const saved = localStorage.getItem(KEY);
    const dark =
      saved === "dark" ||
      (!saved && window.matchMedia("(prefers-color-scheme: dark)").matches);
    document.documentElement.classList.toggle("dark", dark);
  }, []);
}

export function toggleTheme() {
  const el = document.documentElement;
  const dark = el.classList.toggle("dark");
  localStorage.setItem(KEY, dark ? "dark" : "light");
}

export function applySavedTheme() {
  const saved = localStorage.getItem(KEY);
  const dark =
    saved === "dark" ||
      (!saved && window.matchMedia("(prefers-color-scheme: dark)").matches);
  document.documentElement.classList.toggle("dark", dark);
}

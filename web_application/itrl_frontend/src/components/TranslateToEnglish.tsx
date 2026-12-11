// "Translate to English" for the whole site.
// When switched on, every piece of Kannada text on the page is sent (in batches) to the
// backend /api/translate-batch/ and replaced with English; switching off restores it.
// New text that appears later (next quiz question, generated code ...) is translated too.
// Elements marked data-no-translate (code, the keyboard, the student's own input) are skipped.
// Translations are cached in memory, in localStorage, and on the server (translation_cache.json).
import { createContext, ReactNode, useCallback, useContext, useEffect, useRef, useState } from "react";
import { Button, Tooltip } from "@chakra-ui/react";
import { API_BASE } from "../utils/api";
import { UI_ENGLISH } from "../data/uiEnglish";
import { chapters } from "../data/course";

// chapter and page titles already have hand-written English in the course data: use it, never MT
const COURSE_ENGLISH: Record<string, string> = Object.fromEntries(
  chapters.flatMap((c) => [[c.title, c.english] as [string, string], ...c.pages.map((p) => [p.title, p.english] as [string, string])])
);

const KANNADA = /[ಀ-೿]/;
const STORE_MODE = "kalikemate-lang";
const STORE_CACHE = "kalikemate-en-cache";

type Ctx = { english: boolean; toggle: () => void; busy: boolean };
const LangContext = createContext<Ctx>({ english: false, toggle: () => {}, busy: false });
export const useLanguage = () => useContext(LangContext);

function loadCache(): Record<string, string> {
  try {
    const saved: Record<string, string> = JSON.parse(localStorage.getItem(STORE_CACHE) || "{}");
    // translations saved by older versions may say "Learnmate"
    return Object.fromEntries(Object.entries(saved).map(([k, v]) => [k, keepName(v) ?? v]));
  } catch {
    return {};
  }
}

function skip(node: Node): boolean {
  const el = node.parentElement;
  if (!el) return true;
  if (el.closest("[data-no-translate], script, style, textarea, input, code, pre, .cm-editor")) return true;
  return false;
}

/** Machine translation sometimes renders the app name as "Learnmate" / "Learning Mate": put the real name back. */
export const keepName = (s?: string) =>
  s?.replace(/\b(?:learn(?:ing)?|kalike)\s*-?\s*mate\b/gi, "KalikeMate");

export function TranslateProvider({ children }: { children: ReactNode }) {
  const [english, setEnglish] = useState<boolean>(() => localStorage.getItem(STORE_MODE) === "en");
  const [busy, setBusy] = useState(false);
  const originals = useRef(new Map<Text, string>()); // text node -> its Kannada
  const attrOriginals = useRef(new Map<Element, string>()); // placeholders
  const cache = useRef<Record<string, string>>({ ...loadCache(), ...COURSE_ENGLISH, ...UI_ENGLISH });
  const observer = useRef<MutationObserver | null>(null);
  const applying = useRef(false);
  // texts the translator gave back unchanged (offline, rate limit ...): don't ask again for them in this session,
  // otherwise every re-render asks again and the page loops (the button's spinner itself counts as a change)
  const failed = useRef(new Set<string>());
  const running = useRef(false);
  const again = useRef(false);

  const fetchMissing = useCallback(async (texts: string[]) => {
    const missing = [...new Set(texts.filter((t) => !(t in cache.current) && !failed.current.has(t)))];
    if (!missing.length) return;
    setBusy(true);
    for (let i = 0; i < missing.length; i += 60) {
      const chunk = missing.slice(i, i + 60);
      try {
        const res = await fetch(`${API_BASE}/api/translate-batch/`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          // the app's name is not a phrase to translate ("ಕಲಿಕೆ" = learning): keep it as KalikeMate
          body: JSON.stringify({ texts: chunk.map((t) => t.replace(/ಕಲಿಕೆಮೇಟ್/g, "KalikeMate")), source: "kn", target: "en" }),
        });
        const data = await res.json();
        chunk.forEach((t, j) => {
          const tr = keepName(data.translations?.[j]);
          if (tr && tr !== t) cache.current[t] = tr;
          else failed.current.add(t);
        });
      } catch {
        /* offline and nothing cached: leave the Kannada */
        chunk.forEach((t) => failed.current.add(t));
      }
    }
    setBusy(false);
    try {
      localStorage.setItem(STORE_CACHE, JSON.stringify(cache.current));
    } catch {
      /* storage full: ignore */
    }
  }, []);

  const collect = useCallback((root: Node) => {
    const nodes: Text[] = [];
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    let n: Node | null = walker.nextNode();
    while (n) {
      const t = n as Text;
      if (KANNADA.test(t.data) && !skip(t)) nodes.push(t);
      n = walker.nextNode();
    }
    return nodes;
  }, []);

  const translateOnce = useCallback(
    async (root: Node) => {
      const nodes = collect(root);
      const inputs = (root instanceof Element ? [...root.querySelectorAll("input[placeholder], textarea[placeholder]")] : []).filter(
        (el) => KANNADA.test(el.getAttribute("placeholder") || "") && !el.closest("[data-no-translate]")
      );
      if (!nodes.length && !inputs.length) return;
      const texts = [
        ...nodes.map((t) => originals.current.get(t) ?? t.data.trim()),
        ...inputs.map((el) => attrOriginals.current.get(el) ?? (el.getAttribute("placeholder") || "")),
      ];
      await fetchMissing(texts);
      applying.current = true;
      for (const t of nodes) {
        const kn = originals.current.get(t) ?? t.data;
        const tr = cache.current[kn.trim()];
        if (tr) {
          if (!originals.current.has(t)) originals.current.set(t, t.data);
          const lead = kn.match(/^\s*/)?.[0] ?? "";
          const trail = kn.match(/\s*$/)?.[0] ?? "";
          t.data = lead + tr + trail;
        }
      }
      for (const el of inputs) {
        const kn = attrOriginals.current.get(el) ?? el.getAttribute("placeholder") ?? "";
        const tr = cache.current[kn.trim()];
        if (tr) {
          attrOriginals.current.set(el, kn);
          el.setAttribute("placeholder", tr);
        }
      }
      // let the observer see our own edits as done before listening again
      setTimeout(() => (applying.current = false), 0);
    },
    [collect, fetchMissing]
  );

  const translateRoot = useCallback(
    async (root: Node) => {
      if (running.current) {
        again.current = true; // one run at a time; run once more when this one ends
        return;
      }
      running.current = true;
      try {
        await translateOnce(root);
      } finally {
        running.current = false;
      }
      if (again.current) {
        again.current = false;
        translateRoot(root);
      }
    },
    [translateOnce]
  );

  const restore = useCallback(() => {
    applying.current = true;
    originals.current.forEach((kn, node) => {
      if (node.isConnected) node.data = kn;
    });
    attrOriginals.current.forEach((kn, el) => el.setAttribute("placeholder", kn));
    originals.current.clear();
    attrOriginals.current.clear();
    setTimeout(() => (applying.current = false), 0);
  }, []);

  useEffect(() => {
    localStorage.setItem(STORE_MODE, english ? "en" : "kn");
    document.documentElement.lang = english ? "en" : "kn";
    failed.current.clear(); // switching on again retries texts that failed before
    if (!english) {
      observer.current?.disconnect();
      restore();
      return;
    }
    translateRoot(document.body);
    let pending: number | undefined;
    observer.current = new MutationObserver((muts) => {
      if (applying.current) return;
      // changes only inside untranslated parts (code, keyboard, this button's spinner) need no work
      const relevant = muts.some((m) => {
        const el = m.target instanceof Element ? m.target : m.target.parentElement;
        return !el?.closest("[data-no-translate]");
      });
      if (!relevant) return;
      // React re-rendered a translated node with Kannada again: forget the old mapping
      for (const m of muts) {
        if (m.type === "characterData" && m.target instanceof Text && KANNADA.test(m.target.data)) {
          originals.current.delete(m.target);
        }
      }
      window.clearTimeout(pending);
      pending = window.setTimeout(() => translateRoot(document.body), 150);
    });
    observer.current.observe(document.body, { childList: true, subtree: true, characterData: true });
    return () => {
      observer.current?.disconnect();
      window.clearTimeout(pending);
    };
  }, [english, translateRoot, restore]);

  const toggle = useCallback(() => setEnglish((e) => !e), []);
  return <LangContext.Provider value={{ english, toggle, busy }}>{children}</LangContext.Provider>;
}

/** The button in the nav bar. */
export function TranslateToggle() {
  const { english, toggle, busy } = useLanguage();
  return (
    <Tooltip label={english ? "ಕನ್ನಡಕ್ಕೆ ಹಿಂತಿರುಗಿ" : "Translate this site to English"}>
      <Button
        size="sm"
        onClick={toggle}
        isLoading={busy}
        // the header is white: whiteAlpha (made for the old blue bar) was white-on-white and invisible
        colorScheme={english ? "orange" : "teal"}
        variant={english ? "solid" : "outline"}
        leftIcon={<span aria-hidden>🌐</span>}
        data-no-translate
        data-testid="translate-toggle"
      >
        {english ? "ಕನ್ನಡ" : "Translate to English"}
      </Button>
    </Tooltip>
  );
}

# Bundle diet playbook

bundle_audit.py reports raw + gzip sizes (gzip approximates transfer;
brotli usually smaller), largest chunks, identical-content files, and
same-stem/different-hash groups (stale chunks shipped together).
Next.js build output ("First Load JS" per route) and webpack stats give
route-level attribution; this audit works on any dist folder.

## Fix map, biggest lever first
1. Route-level code splitting; dynamic-import below-the-fold and
   interaction-only code (modals, editors, charts, maps).
2. Heavy dependency audit: moment→date-fns/dayjs or Intl, lodash→per-
   function imports, icon libraries→per-icon, polyfills targeted by
   browserslist. Check the largest chunk's contents before micro-tuning.
3. Tree-shaking hygiene: ESM, sideEffects flags, no barrel-file imports
   that pull whole libraries.
4. Images/fonts: modern formats, responsive sizes, subset fonts,
   font-display swap; images usually outweigh JS on content pages.
5. Third parties: tag managers and widgets load late, facade embeds,
   self-host critical scripts. Budget third-party bytes separately.
6. Duplicates: two versions of one library, stale hashed chunks,
   source maps shipped to prod.

## Budgets
JS gzip ≤ 350KB and largest chunk ≤ 250KB gzip are starting caps for a
typical app shell, not standards. Set per-route budgets from your own
build, ratchet down, and gate the delta: a change that adds >5% JS needs
a named reason in the proof report.

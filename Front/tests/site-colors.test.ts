// Every colour of the public site comes from styles/site/theme.css. A colour written by hand
// is allowed only as the fallback of a theme variable (it keeps the admin panel unchanged),
// or when it is one of the theme's own colours.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";

const STYLES = new URL("../src/styles/", import.meta.url);
const read = (f: string) => readFileSync(new URL(f, STYLES), "utf8");
const theme = new Set(
  (read("site/theme.css").match(/#[0-9a-f]{6}\b/gi) ?? []).map((c) => c.toLowerCase()),
);

// Styles that only the admin panel uses, and the shared defaults that theme.css overrides.
const SKIP = /theme\.css|02-css|29-admin|3[0-2]-admin|34-|36-|37-|38-|44-orders|Management/;

test("no foreign colours (old blue, gold, slate) in the public styles", () => {
  const files = ["site", "components", "views"].flatMap((d) =>
    readdirSync(new URL(`${d}/`, STYLES)).map((f) => `${d}/${f}`),
  );
  const foreign: string[] = [];
  for (const f of files.filter((name) => name.endsWith(".css") && !SKIP.test(name))) {
    const css = read(f)
      .replace(/\/\*[\s\S]*?\*\//g, "")
      .replace(/var\(--site-[\w-]+, #[0-9a-f]{3,8}\)/gi, "")
      .replace(/var\(--[\w-]+, #[0-9a-f]{3,8}\)/gi, "");
    for (const c of css.match(/#[0-9a-f]{3,8}\b/gi) ?? []) {
      const hex = c.toLowerCase();
      if (!["#fff", "#ffffff", "#000"].includes(hex) && !theme.has(hex)) foreign.push(`${f}: ${c}`);
    }
  }
  assert.deepEqual(foreign, []);
});

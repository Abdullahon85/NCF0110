import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { categoryTotal } from "../src/utils/categoryTree.ts";

const read = (p: string) => readFileSync(new URL(`../src/${p}`, import.meta.url), "utf8");
const cat = (products_count: number, children: unknown[] = []) =>
  ({ products_count, children }) as never;

test("a section counts the products of all its subsections", () => {
  assert.equal(categoryTotal(cat(0, [cat(7), cat(0, [cat(8)])])), 15);
  assert.equal(categoryTotal(cat(3)), 3);
});

test("the menu shows subsections and correct plurals", () => {
  const header = read("components/HeaderComponent.vue");
  assert.match(header, /v-for="sub in hoveredCat\.children"/);
  assert.match(header, /itemWord\(categoryTotal\(hoveredCat\)\)/);
  assert.doesNotMatch(header, /products_count/);
});

// Two sets of rules with equal weight gave dark green text on a dark background.
test("mega menu styles live in one file and use the site colours", () => {
  assert.doesNotMatch(read("styles/site/70-face-header.css"), /\.mega-/);
  const css = read("styles/components/HeaderComponent.css");
  const mega = css.slice(css.indexOf(".mega-menu {"), css.indexOf("/* Overlay */"));
  assert.ok(mega.length > 500);
  assert.doesNotMatch(mega, /212, 165, 116|#0e1813|#1a2e22|!important/);
  const used = new Set([...header().matchAll(/class="(mega-[\w-]+)/g)].map((m) => m[1]));
  for (const c of used) assert.ok(css.includes(`.${c}`), c);
});

function header() {
  return read("components/HeaderComponent.vue");
}

test("phone menu: no veil over its own background, readable catalog button", () => {
  const face = read("styles/site/70-face-header.css");
  const drawer = face.slice(face.indexOf("/* Mobile menu (drawer) */"));
  assert.match(drawer, /^\/\*[^\n]*\n@media \(max-width: 768px\)/); // same width as in the script
  assert.match(drawer, /\.nav-menu\.active::before \{\s*content: none;/);
  assert.doesNotMatch(
    read("styles/components/HeaderComponent.css"),
    /\.catalog-menu:hover \.catalog-nav-btn,/,
  );
});

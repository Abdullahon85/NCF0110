import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const read = (p: string) => readFileSync(new URL(`../src/${p}`, import.meta.url), "utf8");
const tags = (p: string) => read(p).match(/<FormConsent\b[^>]*>/g) ?? [];

test("every public form that collects personal data has the consent checkbox", () => {
  assert.equal(tags("views/CartPage.vue").length, 1);
  assert.equal(tags("components/ContactFormComponent.vue").length, 1);
  const product = tags("views/ProductDetailPage.vue");
  assert.equal(product.length, 2);
  // reviews and questions are shown to everyone: the visitor is told so
  for (const tag of product) assert.match(tag, /publishes-name/);
});

test("the checkbox is empty by default and links to the policy", () => {
  const box = read("components/FormConsent.vue");
  assert.match(box, /type="checkbox"/);
  assert.match(box, /to="\/info\/privacy"/);
  assert.match(box, /target="_blank"/);
  assert.match(box, /defineModel<boolean>\(\{ required: true \}\)/);
  for (const p of [
    "views/CartPage.vue",
    "components/ContactFormComponent.vue",
    "views/ProductDetailPage.vue",
  ]) {
    assert.doesNotMatch(read(p), /consent: true/, p);
  }
});

test("names in reviews and questions may be pseudonyms", () => {
  const page = read("views/ProductDetailPage.vue");
  assert.equal(page.match(/Имя или псевдоним/g)?.length, 2);
});

test("footer shows the seller's legal details instead of the placeholder", () => {
  const footer = read("components/FooterComponent.vue");
  assert.doesNotMatch(footer, /Краткое описание компании/);
  for (const f of ["company_name", "tax_id", "legal_address"]) {
    assert.ok(footer.includes(`contactInfo.${f}`), f);
    assert.ok(read("views/AdminSettings.vue").includes(`contact.${f}`), f);
  }
});

import type { Category } from "@/types";

// The API counts only products put directly into a category; a section shows its whole subtree.
export function categoryTotal(cat: Category): number {
  return (cat.products_count || 0) + (cat.children || []).reduce((n, c) => n + categoryTotal(c), 0);
}

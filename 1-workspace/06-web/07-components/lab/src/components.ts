// 型を共有した部品（api.ts は tools/gen_types.py が schema から作る）
import type { MenuItem, MenuResponse } from "./api.js";

const esc = (s: string): string =>
  s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

export function Price(props: { yen: number }): string {
  return `<span class="price">${props.yen.toLocaleString("ja-JP")}円</span>`;
}

export function MenuRow(props: { item: MenuItem }): string {
  const { item } = props;
  const sold = item.soldOut ? ' aria-disabled="true"' : "";
  return `<li data-id="${esc(item.id)}"${sold}>${esc(item.name)} ${Price({ yen: item.price })}</li>`;
}

export function MenuList(props: { menu: MenuResponse }): string {
  return `<ul>${props.menu.items.map((item) => MenuRow({ item })).join("")}</ul>`;
}

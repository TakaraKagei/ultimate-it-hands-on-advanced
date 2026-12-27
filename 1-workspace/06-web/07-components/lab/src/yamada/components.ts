// 山田さんの部品：型は部品ごとに書き写し、合わないところは any にした
interface Item { id: string; name: string; price: number }

export function MenuRow(item: any): string {
  return `<li>${item.name} ${item.price}円</li>`;
}

export function MenuList(menu: any): string {
  return `<ul>${menu.items.map((i: Item) => MenuRow(i)).join("")}</ul>`;
}

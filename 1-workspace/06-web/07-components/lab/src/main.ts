import { readFileSync } from "node:fs";
import { MenuList } from "./components.js";
import { MenuList as YamadaList } from "./yamada/components.js";

const menu = JSON.parse(readFileSync("src/menu.v2.json", "utf8"));
console.log("型を共有した部品：", MenuList({ menu }));
console.log("山田さんの部品　：", YamadaList(menu));

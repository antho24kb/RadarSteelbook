// Depuis la racine du dépôt : node scripts/sync-hub.mjs [--check]
// index.html est la source du hub. L'ancienne adresse TikTok reste une copie exacte.
// Le JSON des alertes est généré depuis le même bloc pour rafraîchir les pages déjà ouvertes.
import { readFile, writeFile } from "node:fs/promises";
import { createHash } from "node:crypto";
const CHECK = process.argv.includes("--check");
const racine = new URL("../", import.meta.url);
const hub = await readFile(new URL("index.html", racine), "utf8");
if (!hub.includes("HUB-RADAR")) throw new Error("index.html n'est pas le hub Radar.");
const bloc = hub.match(/<section\b[^>]*\bid="alertes-precommandes"[^>]*>([\s\S]*?)<\/section>/);
if (!bloc) throw new Error("Bloc alertes-precommandes introuvable.");
const html = bloc[1].trim();
const hash = createHash("sha256").update(html);
// Versionner aussi les visuels si une photo change sans modification du texte.
for (const [, src] of html.matchAll(/<img\b[^>]*\bsrc="([^"]+)"/g)) {
  if (!/^(?:images|alertes)\/[a-zA-Z0-9._/-]+$/.test(src) || src.includes("..")) throw new Error("Image d'alerte non locale : " + src);
  hash.update(await readFile(new URL(src, racine)));
}
const json = JSON.stringify({ revision: hash.digest("hex").slice(0, 16), html }, null, 2) + "\n";
for (const [path, content] of [["radar-steelbook.html", hub], ["data/alertes-precommandes.json", json]]) {
  const cible = new URL(path, racine);
  if (CHECK) {
    if (await readFile(cible, "utf8") !== content) throw new Error(path + " désynchronisé : lancer node scripts/sync-hub.mjs");
  } else {
    await writeFile(cible, content);
  }
  console.log(path + (CHECK ? " : synchronisé" : " : mis à jour"));
}

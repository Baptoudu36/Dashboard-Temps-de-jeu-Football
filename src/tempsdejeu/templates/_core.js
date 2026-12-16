"use strict";
/* Socle commun aux deux tableaux de bord : lecture des données, calculs, mise en forme,
   panneaux « joueur » et « match ». Statistiques calculées sur les matchs OFFICIELS
   (championnat et coupes) : la FFF ne publie pas les feuilles des amicaux. */

const D = JSON.parse(document.getElementById("data").textContent);
const META = D.meta, R = META.regles, REF = META.date_reference;
const M = D.matchs, J = D.joueurs;
const EQ = D.equipes, EQX = Object.fromEntries(EQ.map(e => [e.code, e]));
const A = D.alertes || {};
// participations : [match, joueur, maillot, titulaire, a joué, minutes, buts, cj, cr, cb, intervalles]
const P = D.p.map(r => ({mi: r[0], ji: r[1], num: r[2], tit: r[3], part: r[4], min: r[5], b: r[6], cj: r[7], cr: r[8], cb: r[9], iv: r[10]}));

const $ = s => document.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const OFF = m => m.ct === "Championnat" || m.ct === "Coupe";
const JOURS = ["dim.", "lun.", "mar.", "mer.", "jeu.", "ven.", "sam."];
const MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."];
const dt = s => new Date(s + "T12:00:00");
// saison « 2026-2027 » : du 1er juillet 2026 au 30 juin 2027 ; une date hors saison (erreur de
// saisie, contrôle K4) est affichée avec son année pour ne pas passer pour une date de la saison
const [AN1, AN2] = META.saison.split("-");
const horsSaison = s => s < `${AN1}-07-01` || s > `${AN2}-06-30`;
const fdate = s => { const d = dt(s); return `${JOURS[d.getDay()]} ${d.getDate()} ${MOIS[d.getMonth()]}${horsSaison(s) ? " " + d.getFullYear() : ""}`; };
const fcourt = s => { const d = dt(s); return `${d.getDate()}/${String(d.getMonth() + 1).padStart(2, "0")}${horsSaison(s) ? "/" + d.getFullYear() : ""}`; };
const jours = (a, b) => Math.round((dt(b) - dt(a)) / 864e5);
const pct = (a, b) => b ? Math.round(100 * a / b) : 0;
const plur = (n, s, p) => `${n} ${n > 1 ? (p || s + "s") : s}`;
const court = code => EQX[code]?.court || code;
const grp = code => `<span class="grp" style="background:${EQX[code]?.couleur || "#888"}">${esc(court(code))}</span>`;
const resultat = m => m.bp == null || m.bc == null || !m.j ? null : m.bp > m.bc ? "V" : m.bp < m.bc ? "D" : "N";
const resPill = m => { const r = resultat(m); return `<span class="res ${r || "x"}">${r || "–"}</span>`; };
const joue = m => m.j && m.bp != null && m.bc != null;
const score = m => joue(m) ? `${m.bp} – ${m.bc}` : "–";

// index
const P_M = new Map(), P_J = new Map();
for (const p of P) {
  if (!P_M.has(p.mi)) P_M.set(p.mi, []);
  P_M.get(p.mi).push(p);
  if (!P_J.has(p.ji)) P_J.set(p.ji, []);
  P_J.get(p.ji).push(p);
}
for (const l of P_J.values()) l.sort((a, b) => (M[a.mi].d + M[a.mi].h).localeCompare(M[b.mi].d + M[b.mi].h));
const MI_OFF = M.map((m, i) => i).filter(i => OFF(M[i]));

/* ---------- statistiques */
function statsJoueur(ji, code = null) {
  const s = {ji, f: 0, mj: 0, tit: 0, ent: 0, banc: 0, min: 0, b: 0, cj: 0, cr: 0, cb: 0, dispo: 0, last: null, nums: {}, parGroupe: {}};
  for (const p of P_J.get(ji) || []) {
    const m = M[p.mi];
    if (!OFF(m) || (code && m.eq !== code)) continue;
    s.f++; s.mj += p.part; s.tit += p.tit; s.ent += (!p.tit && p.part) ? 1 : 0; s.banc += p.part ? 0 : 1;
    s.min += p.min; s.b += p.b; s.cj += p.cj; s.cr += p.cr; s.cb += p.cb; s.dispo += m.du;
    // dernier match joué : jamais une date postérieure au jour de la mise à jour (erreur de date, K4)
    if (p.part && m.d <= REF && (!s.last || m.d > s.last)) s.last = m.d;
    s.nums[p.num] = (s.nums[p.num] || 0) + 1;
    const g = s.parGroupe[m.eq] || (s.parGroupe[m.eq] = {mj: 0, min: 0, tit: 0, f: 0});
    g.f++; g.mj += p.part; g.min += p.min; g.tit += p.tit;
  }
  s.num = Object.entries(s.nums).sort((a, b) => b[1] - a[1])[0]?.[0] ?? "";
  s.principal = Object.entries(s.parGroupe).sort((a, b) => b[1].min - a[1].min || b[1].f - a[1].f)[0]?.[0] || null;
  return s;
}
const STATS = new Map([...P_J.keys()].map(ji => [ji, statsJoueur(ji)]));
const dernierePresence = ji => STATS.get(ji)?.last;

function statsGroupe(code) {
  const ms = MI_OFF.filter(i => M[i].eq === code);
  const joues = ms.filter(i => M[i].j).sort((a, b) => M[a].d.localeCompare(M[b].d));
  const feuilles = joues.filter(i => M[i].f);
  const g = {code, ms, joues, feuilles, V: 0, N: 0, D: 0, bp: 0, bc: 0, possible: 0};
  for (const i of joues) {
    const r = resultat(M[i]);
    if (r) g[r]++;
    g.bp += M[i].bp || 0; g.bc += M[i].bc || 0;
  }
  for (const i of feuilles) g.possible += M[i].du;
  g.forme = joues.slice(-5).map(i => M[i]);
  const util = new Set();
  for (const i of feuilles) for (const p of P_M.get(i) || []) if (p.part) util.add(p.ji);
  g.utilises = util;
  g.prochain = M.map((m, i) => i).filter(i => M[i].eq === code && !M[i].j && M[i].d >= REF && M[i].st === "à venir")
    .sort((a, b) => (M[a].d + M[a].h).localeCompare(M[b].d + M[b].h))[0];
  return g;
}
const GSTATS = Object.fromEntries(EQ.map(e => [e.code, statsGroupe(e.code)]));

/* ---------- info-bulle */
const tip = document.createElement("div");
tip.id = "tip";
document.body.appendChild(tip);
document.addEventListener("pointermove", e => {
  const t = e.target.closest("[data-tip]");
  if (!t) { tip.style.opacity = 0; return; }
  tip.textContent = t.dataset.tip;
  tip.style.opacity = 1;
  tip.style.left = Math.min(e.clientX + 12, innerWidth - tip.offsetWidth - 8) + "px";
  tip.style.top = (e.clientY + 14) + "px";
});

/* ---------- briques d'affichage */
const chip = ji => `<span class="chip" data-j="${ji}">${esc(J[ji])}</span>`;
function bar(v, max, couleur) {
  const w = max ? Math.min(100, 100 * v / max) : 0;
  return `<div class="bar"><i style="width:${w}%;background:${couleur}"></i></div>`;
}
function cartonsHtml(s) {
  return "<span class='card-y'></span>".repeat(Math.min(s.cj, 6)) + "<span class='card-r'></span>".repeat(s.cr) || "";
}
function cellMinutes(p, m, couleur) {
  const t = `${fdate(m.d)} · ${m.dom ? "dom." : "ext."} ${m.adv}`;
  if (!p) return `<span class="s-none" data-tip="${esc(t)} · pas sur la feuille">·</span>`;
  if (!p.part) return `<span class="s-banc" data-tip="${esc(t)} · remplaçant non entré">B</span>`;
  const a = 0.25 + 0.75 * Math.min(1, p.min / m.du);
  return `<span style="background:${couleur};opacity:${a.toFixed(2)};color:#fff" data-tip="${esc(t)} · ${p.min} min${p.tit ? " (titulaire)" : " (entré en jeu)"}">${p.min}</span>`;
}
function tableTriable(el, colonnes, lignes, tri) {
  // colonnes : [{t: titre, k: clé de tri, r: aligné à droite, h: (ligne) => html}]
  let cle = tri, sens = -1;
  const rendre = () => {
    const ls = [...lignes].sort((a, b) => {
      const x = a[cle], y = b[cle];
      return (typeof x === "string" ? x.localeCompare(y) : (x ?? -1) - (y ?? -1)) * sens;
    });
    el.innerHTML = `<div class="tw"><table><thead><tr>${colonnes.map(c => `<th class="${c.k ? "sort" : ""}${c.r ? " r" : ""}${c.k === cle ? (sens > 0 ? " asc" : " desc") : ""}" data-k="${c.k || ""}">${c.t}</th>`).join("")}</tr></thead><tbody>${ls.map(l => `<tr class="click" data-j="${l.ji}">${colonnes.map(c => `<td class="${c.r ? "r num" : ""}">${c.h(l)}</td>`).join("")}</tr>`).join("") || `<tr><td colspan="${colonnes.length}" class="empty">Aucun joueur.</td></tr>`}</tbody></table></div>`;
    el.querySelectorAll("th.sort").forEach(th => th.onclick = () => {
      if (cle === th.dataset.k) sens = -sens; else { cle = th.dataset.k; sens = typeof lignes[0]?.[cle] === "string" ? 1 : -1; }
      rendre();
    });
  };
  rendre();
}

/* ---------- panneau latéral */
const veil = document.createElement("div"), side = document.createElement("aside");
veil.className = "veil"; side.className = "side";
document.body.append(veil, side);
const fermer = () => { veil.classList.remove("on"); side.classList.remove("on"); };
veil.onclick = fermer;
document.addEventListener("keydown", e => { if (e.key === "Escape") fermer(); });
function ouvrir(titre, html) {
  side.innerHTML = `<div class="side-head"><h3>${titre}</h3><button class="x" aria-label="Fermer">Fermer</button></div><div class="side-body">${html}</div>`;
  side.querySelector(".x").onclick = fermer;
  veil.classList.add("on"); side.classList.add("on"); side.scrollTop = 0;
}
document.addEventListener("click", e => {
  const j = e.target.closest("[data-j]");
  if (j && !e.target.closest("th")) { ficheJoueur(+j.dataset.j); return; }
  const m = e.target.closest("[data-m]");
  if (m) ficheMatch(+m.dataset.m);
});

function listeMatchsJoueur(ji) {
  const lignes = (P_J.get(ji) || []).filter(p => OFF(M[p.mi])).slice().reverse().map(p => {
    const m = M[p.mi], c = EQX[m.eq]?.couleur;
    const role = p.tit ? "Titulaire" : p.part ? "Entré en jeu" : "Remplaçant non entré";
    return `<tr class="click" data-m="${p.mi}"><td>${fcourt(m.d)}</td><td>${grp(m.eq)}</td><td>${m.dom ? "" : "à "}${esc(m.adv)}</td><td>${resPill(m)} <span class="num">${score(m)}</span></td><td class="muted">${role}</td><td style="width:140px">${p.part ? bar(p.min, m.du, c) : ""}</td><td class="r num">${p.part ? p.min + "'" : "–"}</td><td>${"⚽".repeat(p.b)}${"<span class='card-y'></span>".repeat(p.cj)}${p.cr ? "<span class='card-r'></span>" : ""}</td></tr>`;
  });
  return lignes.length ? `<div class="panel tw"><table><thead><tr><th>Date</th><th>Groupe</th><th>Adversaire</th><th>Score</th><th>Rôle</th><th>Temps de jeu</th><th class="r">Min.</th><th></th></tr></thead><tbody>${lignes.join("")}</tbody></table></div>` : `<p class="empty">Aucun match officiel.</p>`;
}

function blocParGroupe(s) {
  const gs = EQ.filter(e => s.parGroupe[e.code]);
  if (gs.length < 2) return "";
  return `<section><h2>Par groupe</h2><div class="panel tw"><table><thead><tr><th>Groupe</th><th class="r">Feuilles</th><th class="r">Matchs joués</th><th class="r">Titularisations</th><th class="r">Minutes</th></tr></thead><tbody>${gs.map(e => { const g = s.parGroupe[e.code]; return `<tr><td>${grp(e.code)} ${esc(e.nom)}</td><td class="r num">${g.f}</td><td class="r num">${g.mj}</td><td class="r num">${g.tit}</td><td class="r num">${g.min}</td></tr>`; }).join("")}</tbody></table></div></section>`;
}

function ficheMatch(mi) {
  const m = M[mi], ps = (P_M.get(mi) || []).slice().sort((a, b) => b.tit - a.tit || b.min - a.min || a.num - b.num);
  const c = EQX[m.eq]?.couleur || "#888";
  const titre = `${grp(m.eq)} ${m.dom ? esc(D.meta.club) + " – " + esc(m.adv) : esc(m.adv) + " – " + esc(D.meta.club)}`;
  let html = `<p class="muted">${fdate(m.d)} ${m.h ? "· " + esc(m.h) : ""} · ${esc(m.cn || m.ct)}</p>
    <p style="font-size:26px;font-weight:800;margin:4px 0 14px">${resPill(m)} ${!joue(m) ? "–" : m.dom ? score(m) : `${m.bc} – ${m.bp}`}</p>`;
  if (!m.f) {
    html += `<p class="hint">${m.ct === "Amical" ? "Match amical : la FFF ne publie pas la feuille de match, c'est normal." : m.j ? "La feuille de ce match n'est pas en ligne : les minutes ne sont pas comptées." : "Match à venir."}</p>`;
  } else {
    const ev = m.ev.filter(e => e[2] === 1 && e[1] !== "S");
    const evx = ev.map(e => `<li><span class="num">${e[0]}'</span> ${{B: "⚽ But", J: "<span class='card-y'></span> Avertissement", R: "<span class='card-r'></span> Exclusion", W: "⬜ Carton blanc"}[e[1]] || ""} ${e[3] >= 0 ? "· " + esc(J[e[3]]) : ""}</li>`).join("");
    const lignes = ps.map(p => {
      const trs = p.iv.map(([a, b]) => `<i style="left:${100 * a / m.du}%;width:${100 * (b - a) / m.du}%;background:${c}"></i>`).join("");
      return `<span class="chip" data-j="${p.ji}" style="justify-self:start">${p.num ? `<b class="num">${p.num}</b> ` : ""}${esc(J[p.ji])}</span><div class="track" data-tip="${p.tit ? "Titulaire" : p.part ? "Entré en jeu" : "Non entré"} · ${p.min} min">${trs}</div><span class="num r">${p.part ? p.min + "'" : "–"}</span>`;
    }).join("");
    html += `<section><h2>Temps de jeu</h2><p class="hint">Barre = présence sur le terrain, de la 1re à la ${m.du}e minute.</p><div class="gantt">${lignes}</div></section>`;
    if (evx) html += `<section><h2>Faits de match (${esc(D.meta.club)})</h2><ul class="insights">${evx}</ul></section>`;
  }
  if (m.url && m.j) html += `<p class="small"><a href="${esc(m.url)}" target="_blank" rel="noopener">Voir la feuille sur le site de la FFF ↗</a></p>`;
  ouvrir(titre, html);
}

function remplirFraicheur() {
  const el = $("#fresh");
  if (!el) return;
  const d = (META.derniere_collecte || "").slice(0, 10);
  const age = d ? jours(d, REF) : 99;
  el.classList.toggle("old", age > R.fraicheur_max_jours);
  el.innerHTML = `<i></i>Données du ${d ? fdate(d) : "?"}`;
}
remplirFraicheur();

function onglets(rendus) {
  const boutons = [...document.querySelectorAll("nav.tabs button")];
  const afficher = id => {
    boutons.forEach(b => b.setAttribute("aria-selected", b.dataset.v === id));
    $("#vue").innerHTML = "";
    rendus[id]($("#vue"));
    try { sessionStorage.setItem("vue-" + META.vue, id); } catch (e) { /* stockage indisponible */ }
    scrollTo({top: 0});
  };
  boutons.forEach(b => b.onclick = () => afficher(b.dataset.v));
  let depart = boutons[0].dataset.v;
  try { depart = sessionStorage.getItem("vue-" + META.vue) || depart; } catch (e) { /* idem */ }
  afficher(rendus[depart] ? depart : boutons[0].dataset.v);
  return afficher;
}

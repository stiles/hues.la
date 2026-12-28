const {colors, cards, fullNames, descriptions} = __PALETTE_DATA__;
const gallery = document.querySelector("#gallery");
const search = document.querySelector("input");
const intro = document.querySelector("#intro");
const dialog = document.querySelector("dialog");
const tabs = document.querySelectorAll(".tabs a[data-view]");
const byName = new Map(colors.map(c => [c.name,c]));
const groups = Array.from(new Set(colors.map(c => c.group)), title => ({
  title, items:colors.filter(c => c.group === title)
}));
const stories = cards.map(c => ({...c, items:c.names.map(n => byName.get(n))}));
let story = false;
function declaration(c) { return c.variable + ": " + c.hex + ";" }
function groupCSS(items) {
  return ":root {\n  " + items.map(declaration).join("\n  ") + "\n}";
}
function fold(text) {
  return text.normalize("NFD").toLowerCase().replace(/[^a-z0-9]+/g,"");
}
function words(text) {
  return " " + text.normalize("NFD").toLowerCase().replace(/[\u0300-\u036f'’]/g,"").replace(/[^a-z0-9]+/g," ").trim();
}
function luminance(hex) {
  const [r,g,b] = hex.slice(1).match(/../g).map(part => {
    const s = parseInt(part,16) / 255;
    return s <= .04045 ? s / 12.92 : ((s + .055) / 1.055) ** 2.4;
  });
  return .2126*r + .7152*g + .0722*b;
}
const darkIcon = "#111111";
const darkLuminance = luminance(darkIcon);
function contrast(hex) {
  const background = luminance(hex);
  const darkRatio = (background + .05) / (darkLuminance + .05);
  const whiteRatio = 1.05 / (background + .05);
  return darkRatio > whiteRatio ? darkIcon : "#fff";
}
const chevron = '<svg width="11" height="11" viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2.5 4.5 6 8l3.5-3.5"/></svg>';
function cardLabel(name) {
  // Keep compact three-word labels on at most two lines without forcing wide columns.
  const words = name.split(" ");
  if (words.length !== 3) return name;
  const [first, middle, last] = words;
  const pairLeft = first.length + 1 + middle.length;
  const pairRight = middle.length + 1 + last.length;
  if (first.length <= last.length && middle !== "al" && pairLeft <= 12) {
    return first + "\u00a0" + middle + " " + last;
  }
  if (pairRight <= 10) {
    return first + " " + middle + "\u00a0" + last;
  }
  return name;
}
function chip(c) {
  const label = fullNames[c.name] || c.name;
  const pale = luminance(c.hex) > .65 ? " pale" : "";
  if (story) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "chip" + pale;
    b.title = label + " · Copy " + c.hex;
    b.setAttribute("aria-label", c.name + " · Copy " + c.hex);
    Object.assign(b.dataset, {copy:c.hex, label:c.hex, hex:c.hex});
    b.innerHTML = '<span class="bar">' + icon + '</span><span class="meta"><span class="token"></span><span class="hex"></span></span>';
    b.firstChild.style.backgroundColor = "var(" + c.variable + ")";
    b.style.setProperty("--on", contrast(c.hex));
    // A soft hyphen keeps the longest word inside its column on phones.
    b.querySelector(".token").textContent = cardLabel(c.name).replace("Observatory","Observa\u00adtory");
    b.querySelector(".hex").textContent = c.hex;
    return b;
  }
  const el = document.createElement("div");
  el.className = "chip" + pale;
  el.style.setProperty("--on", contrast(c.hex));
  el.innerHTML = '<button type="button" class="bar">' + icon + '</button><div class="meta"><button type="button" class="name" aria-expanded="false"><span></span>' + chevron + '</button><button type="button" class="token"></button><button type="button" class="hex"></button></div>';
  const bar = el.querySelector(".bar");
  const token = el.querySelector(".token");
  const hex = el.querySelector(".hex");
  const cssVar = "var(" + c.variable + ")";
  bar.style.backgroundColor = cssVar;
  bar.title = label + " · Copy " + c.hex;
  bar.setAttribute("aria-label", label + " · Copy " + c.hex);
  el.querySelector(".name span").textContent = c.name;
  token.textContent = c.variable;
  token.title = label + " · Copy " + cssVar;
  token.setAttribute("aria-label", label + " · Copy " + cssVar);
  hex.textContent = c.hex;
  hex.title = label + " · Copy " + c.hex;
  hex.setAttribute("aria-label", label + " · Copy " + c.hex);
  const copyHex = async accentEl => {
    if (await copy(c.hex, c.hex, c.hex)) flashCopied(el, check, icon, null, accentEl);
  };
  bar.onclick = () => copyHex();
  hex.onclick = () => copyHex(hex);
  token.onclick = async () => {
    if (await copy(cssVar, cssVar, c.hex)) flashCopied(el, check, icon, null, token);
  };
  return el;
}
function setOpen(name, panel, open) {
  name.setAttribute("aria-expanded",open);
  // Closed text stays findable with the browser's own search, where that's supported.
  if (open) panel.removeAttribute("hidden");
  else panel.setAttribute("hidden","until-found");
}
// The panel follows its color in the DOM, so it's read next. Dense grid placement lets the
// rest of the row fill in above it.
function withDescription(c, open) {
  const el = chip(c);
  const name = el.querySelector(".name");
  if (!descriptions[c.name]) {
    name.disabled = true;
    name.querySelector("svg").remove();
    return [el];
  }
  const panel = document.createElement("div");
  panel.className = "description";
  panel.style.setProperty("--color","var(" + c.variable + ")");
  panel.innerHTML = '<div><b></b><p></p></div>';
  panel.querySelector("b").textContent = fullNames[c.name] || c.name;
  panel.querySelector("p").textContent = descriptions[c.name];
  setOpen(name, panel, open);
  name.onclick = () => {
    const opening = panel.hasAttribute("hidden");
    const top = el.getBoundingClientRect().top;
    // One at a time while browsing. A search can open several.
    if (opening && !search.value) {
      const other = gallery.querySelector(".description:not([hidden])");
      if (other) setOpen(other.previousElementSibling.querySelector(".name"), other, false);
    }
    setOpen(name, panel, opening);
    // Closing a panel higher up would otherwise move the color just picked.
    scrollBy({top:el.getBoundingClientRect().top - top, behavior:"instant"});
  };
  panel.addEventListener("beforematch",() => setOpen(name, panel, true));
  return [el, panel];
}
function colorSection(group, q) {
  const all = fold(group.title).includes(q);
  const found = c => !all && !matches(c,q) && describes(c);
  const items = group.items.filter(c => all || matches(c,q) || found(c));
  if (!items.length) return null;
  const section = document.createElement("section");
  section.innerHTML = '<div class="topline"><h2></h2><span class="rule"></span><button type="button" class="copy-set">' + iconSm + '<span>Copy CSS</span></button></div><div class="swatches"></div>';
  section.querySelector("h2").textContent = group.title;
  const button = section.querySelector("button");
  button.setAttribute("aria-label","Copy CSS for " + group.title);
  Object.assign(button.dataset, {copy:groupCSS(items), label:group.title + " CSS"});
  section.querySelector(".swatches").append(...items.flatMap(c => withDescription(c, found(c))));
  return section;
}
function cardSection(card, q) {
  if (![card.title,card.note].some(v => fold(v).includes(q)) && !card.items.some(c => matches(c,q))) return null;
  const section = document.createElement("section");
  section.innerHTML = '<div class="card-head"><div><h2><a></a></h2><p class="note"></p></div>' + card.stamp + '</div><div class="swatches"></div>' +
    '<div class="card-actions"><button type="button" class="copy-set">' + iconSm + '<span>Copy CSS</span></button><a class="copy-set">' + linkSm + '<span>Share link</span></a></div>';
  const url = "palettes/" + card.slug + "/";
  const title = section.querySelector("h2 a");
  title.href = url;
  title.textContent = card.title;
  if (card.title.startsWith("“")) title.parentElement.classList.add("quoted");
  section.querySelector(".note").textContent = card.note;
  section.querySelector(".swatches").append(...card.items.map(chip));
  const [button, link] = section.querySelectorAll(".card-actions > *");
  link.href = url;
  link.dataset.share = card.title;
  link.setAttribute("aria-label","Share link to " + card.title);
  button.setAttribute("aria-label","Copy CSS for " + card.title);
  Object.assign(button.dataset, {copy:card.css, label:card.title + " CSS"});
  return section;
}
function matches(c, q) {
  return [c.name,c.variable,c.hex,c.group,fullNames[c.name] || ""].some(v => fold(v).includes(q));
}
function describes(c) {
  // Match from the start of a word, once there are enough letters to mean something.
  const q = words(search.value);
  return q.length > 3 && words(descriptions[c.name] || "").includes(q);
}
function render() {
  const q = fold(search.value);
  gallery.classList.toggle("stories",story);
  intro.hidden = !story;
  const sections = story ? stories.map(c => cardSection(c,q)) : groups.map(g => colorSection(g,q));
  gallery.replaceChildren(...sections.filter(Boolean));
  if (!gallery.childElementCount) {
    gallery.innerHTML = '<p id="empty" role="status"><span>No matches. Try a place, a variable or a hex code.</span><button type="button" id="clear-search">Clear search</button></p>';
    document.querySelector("#clear-search").onclick = () => { search.value = ""; render(); search.focus(); };
  }
}
function show(palettes) {
  story = palettes;
  for (const tab of tabs) {
    if ((tab.dataset.view === "palettes") === story) tab.setAttribute("aria-current","page");
    else tab.removeAttribute("aria-current");
  }
  search.value = "";
  search.placeholder = story ? "Find a palette" : "Find a color";
  render();
}
// The view lives in the address, so #palettes and #usage can be linked and Back works.
function route() {
  if (location.hash === "#usage") {
    if (!dialog.open) dialog.showModal();
    return;
  }
  dialog.close();
  if (location.hash !== "#main" && (location.hash === "#palettes") !== story) show(!story);
}
dialog.onclose = () => {
  if (location.hash === "#usage") history.replaceState(null,"",story ? "#palettes" : "#colors");
};
dialog.onclick = e => { if (e.target === dialog) dialog.close(); };
if (location.protocol === "file:") {
  const cssUrl = URL.createObjectURL(new Blob(
    [document.querySelector("#palette").textContent], {type:"text/css;charset=utf-8"}
  ));
  for (const link of document.querySelectorAll('a[href="los-angeles.css"]')) link.href = cssUrl;
}
search.oninput = render;
show(location.hash === "#palettes");
addEventListener("hashchange",route);
route();

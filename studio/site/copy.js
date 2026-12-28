// Shared by every page: copy buttons, share links and the "Copied" notice.
const notice = document.querySelector("#notice");
const copyPath = '<rect x="7" y="7" width="11" height="11" rx="1.6"/><path d="M13 6V3.6A1.6 1.6 0 0 0 11.4 2H3.6A1.6 1.6 0 0 0 2 3.6v7.8A1.6 1.6 0 0 0 3.6 13H6"/>';
const checkPath = '<path d="M4.5 10.5 8.5 14.5 16 6.2"/>';
const svgIcon = (size, weight, inner) => '<svg width="' + size + '" height="' + size + '" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="' + weight + '" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + inner + '</svg>';
const icon = svgIcon(18, 1.6, copyPath);
const iconSm = svgIcon(15, 1.65, copyPath);
const check = svgIcon(18, 1.9, checkPath);
const linkSm = svgIcon(15, 1.65, '<path d="M8.5 11.5a3.5 3.5 0 0 0 5 0l3-3a3.5 3.5 0 0 0-5-5l-1 1M11.5 8.5a3.5 3.5 0 0 0-5 0l-3 3a3.5 3.5 0 0 0 5 5l1-1"/>');
const checkSm = svgIcon(15, 1.9, checkPath);
let timeout, noticeClear;
function flashCopied(el, nextIcon, prevIcon, labelEl, accentEl) {
  clearTimeout(el._timer);
  if (labelEl) labelEl._text ??= labelEl.textContent;
  const target = el.querySelector("svg");
  if (target) target.outerHTML = nextIcon;
  el.classList.add("copied");
  if (el._accent && el._accent !== accentEl) el._accent.classList.remove("copied");
  el._accent = accentEl || null;
  if (accentEl) accentEl.classList.add("copied");
  if (labelEl) labelEl.textContent = "Copied";
  el._timer = setTimeout(() => {
    el.classList.remove("copied");
    if (el._accent) { el._accent.classList.remove("copied"); el._accent = null; }
    const cur = el.querySelector("svg");
    if (cur) cur.outerHTML = prevIcon;
    if (labelEl) labelEl.textContent = labelEl._text;
  }, 1150);
}
async function copy(text, message, hex) {
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    const area = document.createElement("textarea");
    area.value = text;
    area.style.cssText = "position:fixed;top:0;opacity:0";
    const prev = document.activeElement;
    document.body.append(area);
    area.select();
    let ok = false;
    try { ok = document.execCommand("copy") } catch {}
    area.remove();
    prev?.focus({preventScroll:true});
    if (!ok) { window.prompt("Copy this text",text); return false }
  }
  clearTimeout(timeout);
  clearTimeout(noticeClear);
  notice.replaceChildren();
  if (hex) {
    const dot = document.createElement("span");
    dot.className = "swatch-dot";
    dot.style.backgroundColor = hex;
    notice.append(dot);
  }
  const msg = document.createElement("span");
  msg.textContent = "Copied " + message;
  notice.append(msg);
  notice.classList.add("show");
  timeout = setTimeout(() => {
    notice.classList.remove("show");
    noticeClear = setTimeout(() => notice.replaceChildren(), 200);
  }, 2200);
  return true;
}
async function share(link) {
  // Phones get the system share sheet. Everyone else gets the link on the clipboard.
  const label = link.querySelector("span");
  if (navigator.share && matchMedia("(pointer:coarse)").matches) {
    try { await navigator.share({title:link.dataset.share, url:link.href}); return }
    catch (error) { if (error.name === "AbortError") return }
  }
  if (await copy(link.href, "link to " + link.dataset.share)) flashCopied(link, checkSm, linkSm, label);
}
document.addEventListener("click", async event => {
  const link = event.target.closest("a[data-share]");
  if (link && !event.metaKey && !event.ctrlKey && !event.shiftKey) {
    event.preventDefault();
    share(link);
    return;
  }
  const button = event.target.closest("button[data-copy]");
  if (!button) return;
  const {copy:text, label, hex} = button.dataset;
  if (await copy(text, label, hex)) {
    if (hex) flashCopied(button, check, icon);
    else flashCopied(button, checkSm, iconSm, button.querySelector("span"));
  }
});

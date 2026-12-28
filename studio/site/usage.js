const dialog = document.querySelector("dialog");
function route() {
  if (location.hash === "#usage") {
    if (!dialog.open) dialog.showModal();
    return;
  }
  if (dialog.open) dialog.close();
}
dialog.onclose = () => {
  if (location.hash === "#usage") history.replaceState(null, "", location.pathname + location.search);
};
dialog.onclick = e => { if (e.target === dialog) dialog.close(); };
addEventListener("hashchange", route);
route();

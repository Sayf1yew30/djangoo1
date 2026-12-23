document.querySelectorAll(".heart").forEach(button => {
  button.addEventListener("click", () => {
    button.classList.toggle("liked");
    button.textContent = button.classList.contains("liked") ? "♥" : "♡";
  });
});

const catalogBtn = document.getElementById("catalogBtn");
const catalogMenu = document.getElementById("catalogMenu");
const closeMenu = document.getElementById("closeMenu");
const overlay = document.getElementById("overlay");

function setMenu(open) {
  if (catalogMenu) catalogMenu.classList.toggle("open", open);
  if (overlay) overlay.classList.toggle("show", open);
}
if (catalogBtn) catalogBtn.addEventListener("click", () => setMenu(true));
if (closeMenu) closeMenu.addEventListener("click", () => setMenu(false));
if (overlay) overlay.addEventListener("click", () => setMenu(false));

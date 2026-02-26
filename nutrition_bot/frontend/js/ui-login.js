export function initRolePicker({ defaultRole="XOJALIK_MUDIRI" } = {}) {
  const cards = document.querySelectorAll("[data-role]");
  const roleInput = document.getElementById("role");

  function setRole(role) {
    roleInput.value = role;
    cards.forEach(c => c.classList.toggle("active", c.getAttribute("data-role") === role));
  }

  cards.forEach(c => c.addEventListener("click", () => setRole(c.getAttribute("data-role"))));
  setRole(defaultRole);

  return { getRole: () => roleInput.value };
}

export function showLoginError(msg="") {
  const el = document.getElementById("loginError");
  if (!el) return;
  if (!msg) { el.style.display = "none"; el.textContent = ""; return; }
  el.style.display = "block";
  el.textContent = msg;
}

export function setLoading(isLoading) {
  const btn = document.getElementById("loginBtn");
  if (!btn) return;
  btn.disabled = isLoading;
  btn.style.opacity = isLoading ? ".7" : "1";
  btn.textContent = isLoading ? "Kirilmoqda..." : "Kirish";
}

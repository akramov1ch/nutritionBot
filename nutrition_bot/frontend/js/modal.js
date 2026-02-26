export const modal = {
  init({ backdropId="modalBackdrop", titleId="modalTitle", bodyId="modalBody", closeId="modalClose" } = {}) {
    this.backdrop = document.getElementById(backdropId);
    this.titleEl = document.getElementById(titleId);
    this.bodyEl = document.getElementById(bodyId);
    this.closeEl = document.getElementById(closeId);

    if (!this.backdrop || !this.titleEl || !this.bodyEl) return;

    if (this.closeEl) this.closeEl.addEventListener("click", () => this.close());
    this.backdrop.addEventListener("click", (e) => {
      if (e.target === this.backdrop) this.close();
    });
  },

  open({ title="", html="" } = {}) {
    if (!this.backdrop) return;
    this.titleEl.textContent = title;
    this.bodyEl.innerHTML = html;
    this.backdrop.style.display = "flex";
  },

  close() {
    if (!this.backdrop) return;
    this.backdrop.style.display = "none";
  }
};

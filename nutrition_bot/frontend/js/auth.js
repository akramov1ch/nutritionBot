// path: frontend/js/auth.js
import { CONFIG } from "./config.js";

export const auth = {
  /**
   * Foydalanuvchi sessiyasini saqlash
   */
  setSession({ token, username, role, student_count }) {
    console.log("Auth: Sessiya saqlanmoqda...", { username, role, student_count });
    
    localStorage.setItem(CONFIG.STORAGE_KEYS.TOKEN, token);
    localStorage.setItem(CONFIG.STORAGE_KEYS.USERNAME, username || "");
    localStorage.setItem(CONFIG.STORAGE_KEYS.ROLE, role || "");
    
    // O'quvchilar sonini alohida kalit bilan saqlaymiz
    localStorage.setItem("yuksalish_student_count", student_count || 0);
  },

  /**
   * Sessiyani tozalash (Chiqish)
   */
  clearSession() {
    localStorage.removeItem(CONFIG.STORAGE_KEYS.TOKEN);
    localStorage.removeItem(CONFIG.STORAGE_KEYS.USERNAME);
    localStorage.removeItem(CONFIG.STORAGE_KEYS.ROLE);
    localStorage.removeItem("yuksalish_student_count");
    console.log("Auth: Sessiya tozalandi.");
  },

  getToken() {
    return localStorage.getItem(CONFIG.STORAGE_KEYS.TOKEN);
  },

  getUsername() {
    return localStorage.getItem(CONFIG.STORAGE_KEYS.USERNAME) || "";
  },

  getRole() {
    return localStorage.getItem(CONFIG.STORAGE_KEYS.ROLE) || "";
  },

  /**
   * Saqlangan o'quvchilar sonini olish
   */
  getStudentCount() {
    const count = localStorage.getItem("yuksalish_student_count");
    console.log("Auth: LocalStorage'dan olingan student_count:", count);
    return count ? parseInt(count) : 0;
  },

  isLoggedIn() {
    return Boolean(this.getToken());
  },

  requireAuthOrRedirect() {
    if (!this.isLoggedIn()) {
      window.location.href = "../pages/login.html";
    }
  },

  logout() {
    this.clearSession();
    window.location.href = "../pages/login.html";
  }
};
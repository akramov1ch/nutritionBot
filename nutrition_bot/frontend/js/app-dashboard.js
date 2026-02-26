// /js/app-dashboard.js
(() => {
  "use strict";

  const APP_VERSION = "2026-02-23 v6-bot-notify";
  console.log("APP VERSION:", APP_VERSION);

  // ===== Helpers =====
  const $ = (id) => document.getElementById(id);

  function toInt(v, fallback = 0) {
    const n = Number(v);
    return Number.isFinite(n) ? Math.trunc(n) : fallback;
  }

  function roundInt(v, fallback = 0) {
    const n = Number(v);
    return Number.isFinite(n) ? Math.round(n) : fallback;
  }

  function setNumber(el, val) {
    if (!el) return false;
    el.value = String(val);
    el.dispatchEvent(new Event("input", { bubbles: true }));
    el.dispatchEvent(new Event("change", { bubbles: true }));
    return true;
  }

  function getStudentCount() {
    const fromAuth = localStorage.getItem("yuksalish_student_count");
    return toInt(fromAuth, 100); // Default 100 agar bo'lmasa
  }

  // ===== Elements (HTML dagi ID larni ishlatamiz) =====
  const elStartDate = $("start-date");
  const elEndDate = $("end-date");
  const elCountNonushta = $("count-nonushta");
  const elCountTushlik = $("count-tushlik");
  const elCountTolmaChoy = $("count-tolma_choy"); // dash emas, underscore
  const elCountKechkiOvqat = $("count-kechki_ovqat"); // dash emas, underscore

  const elStatDays = $("stat-days");
  const elStatStudents = $("stat-students");

  const elBtnCalc = $("btn-calc");

  // ===== UI Calculations =====
  function computeCounts(studentCount) {
    return {
      nonushta: roundInt(studentCount * 0.3, 0),
      tushlik: toInt(studentCount, 0),
      tolmaChoy: toInt(studentCount, 0),
      kechkiOvqat: 0,
    };
  }

  function updateStatsUI() {
    const n = toInt(elCountNonushta?.value, 0);
    const t = toInt(elCountTushlik?.value, 0);
    const tc = toInt(elCountTolmaChoy?.value, 0);
    const k = toInt(elCountKechkiOvqat?.value, 0);

    if (elStatStudents) elStatStudents.textContent = String(n + t + tc + k);

    if (elStatDays && elStartDate) {
      const s = elStartDate.value;
      const e = elEndDate?.value || s;
      if (s) {
        const diff = Math.round((new Date(e) - new Date(s)) / (1000 * 60 * 60 * 24)) + 1;
        elStatDays.textContent = String(diff > 0 ? diff : 0);
      }
    }
  }

  async function autoFillStudentCounts() {
    const username = localStorage.getItem("yuksalish_username");

    if (username) {
      try {
        const res = await fetch(`/api/branch/student-count?username=${encodeURIComponent(username)}`);
        if (res.ok) {
          const data = await res.json();
          // Yangi qiymatlarni localStorage ga ham saqlaymiz
          localStorage.setItem("yuksalish_student_count", String(data.student_count));
          if (data.branch_name) localStorage.setItem("yuksalish_branch_name", data.branch_name);

          setNumber(elCountNonushta, data.nonushta);
          setNumber(elCountTushlik, data.tushlik);
          setNumber(elCountTolmaChoy, data.tolma_choy);
          setNumber(elCountKechkiOvqat, data.kechki_ovqat);
          updateStatsUI();
          return;
        }
      } catch (err) {
        console.warn("API dan ma'lumot olishda xato, localStorage dan olinmoqda:", err);
      }
    }

    // Fallback: localStorage dan
    const studentCount = getStudentCount();
    const computed = computeCounts(studentCount);
    setNumber(elCountNonushta, computed.nonushta);
    setNumber(elCountTushlik, computed.tushlik);
    setNumber(elCountTolmaChoy, computed.tolmaChoy);
    setNumber(elCountKechkiOvqat, computed.kechkiOvqat);
    updateStatsUI();
  }


  // ===== Backend & Bot Notification =====
  async function sendBotNotification() {
    const branchName = localStorage.getItem("yuksalish_branch_name") || "Noma'lum filial";
    const payload = {
      date: elStartDate?.value,
      branch_name: branchName,
      student_count: toInt(elStatStudents?.textContent, 0),
      nonushta: toInt(elCountNonushta?.value, 0),
      tushlik: toInt(elCountTushlik?.value, 0),
      tolma_choy: toInt(elCountTolmaChoy?.value, 0),
      kechki_ovqat: toInt(elCountKechkiOvqat?.value, 0),
    };

    try {
      await fetch("/api/notify", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      console.log("Botga xabar yuborildi");
    } catch (err) {
      console.error("Bot xabarnoma xatosi:", err);
    }
  }

  async function handleCalculate() {
    const sDate = elStartDate?.value;
    const eDate = elEndDate?.value || sDate;

    if (!sDate) {
      alert("Iltimos, sanani tanlang!");
      return;
    }

    // 1. Botga xabar yuboramiz
    await sendBotNotification();

    // 2. Backenddan taomnomani olamiz (agar kerak bo'lsa)
    try {
      const qs = new URLSearchParams({ start_date: sDate, end_date: eDate });
      const res = await fetch(`/api/calculate?${qs.toString()}`);
      if (res.ok) {
        const menus = await res.json();
        // Global UI rendering funksiyasini chaqirish (agar ui-dashboard.js yuklangan bo'lsa)
        if (window.renderDashboardResults) {
          window.renderDashboardResults(menus);
          window.renderRequiredProducts(menus);
        } else {
          // Agar modul sifatida bo'lsa, import qilingan bo'lishi kerak, 
          // lekin bu yerda oddiy fetch natijasini konsolga chiqaramiz.
          console.log("Ma'lumotlar keldi:", menus);
          location.reload(); // Soddalik uchun sahifani yangilash
        }
      }
    } catch (err) {
      console.warn("Backenddan ma'lumot olishda xato:", err);
    }
  }

  // ===== Bindings =====
  function bindEvents() {
    if (elStartDate) elStartDate.addEventListener("change", updateStatsUI);
    if (elEndDate) elEndDate.addEventListener("change", updateStatsUI);

    [elCountNonushta, elCountTushlik, elCountTolmaChoy, elCountKechkiOvqat].forEach(el => {
      if (el) el.addEventListener("input", updateStatsUI);
    });

    if (elBtnCalc) {
      elBtnCalc.addEventListener("click", async (e) => {
        e.preventDefault();
        elBtnCalc.disabled = true;
        elBtnCalc.textContent = "⏳ Yuborilmoqda...";
        await handleCalculate();
        elBtnCalc.disabled = false;
        elBtnCalc.textContent = "📊 Hisoblash";
      });
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    autoFillStudentCounts();
    bindEvents();
  });
})();
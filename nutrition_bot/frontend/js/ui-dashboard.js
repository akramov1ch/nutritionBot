import { modal } from "./modal.js";

export function setDashboardAvatar() {
  const el = document.getElementById("user-avatar");
  if (!el) return;
  const name = (localStorage.getItem("yuksalish_username") || "U").trim();
  el.textContent = name[0] ? name[0].toUpperCase() : "U";
}

export function updateStats(menus) {
  const n = parseInt(document.getElementById("count-nonushta").value || 0);
  const t = parseInt(document.getElementById("count-tushlik").value || 0);
  const tc = parseInt(document.getElementById("count-tolma_choy").value || 0);
  const k = parseInt(document.getElementById("count-kechki_ovqat").value || 0);
  document.getElementById("stat-days").textContent = new Set(menus.map(m => m.date)).size;
  document.getElementById("stat-students").textContent = n + t + tc + k;
}

export function renderDashboardEmpty(state="choose") {
  const res = document.getElementById("results");
  const summaryCard = document.getElementById("products-summary-card");
  
  if (summaryCard) summaryCard.style.display = "none"; // Bo'sh holatda jadvalni yashirish

  if (state === "loading") {
    res.innerHTML = `<div class="center-empty">Yuklanmoqda...</div>`;
  } else {
    const icon = state === 'notfound' ? '🏜️' : '📅';
    const text = state === 'notfound' ? 'Taomnoma topilmadi' : 'Sana tanlab Hisoblashni bosing';
    res.innerHTML = `<div class="center-empty"><div style="font-size:42px">${icon}</div><div>${text}</div></div>`;
  }
}

export function renderDashboardResults(menus) {
  const res = document.getElementById("results");
  const grouped = {};
  menus.forEach(m => { grouped[m.date] ??= []; grouped[m.date].push(m); });
  
  const sortedDates = Object.keys(grouped).sort();

  res.innerHTML = sortedDates.map(date => {
    const dayTitle = formatUzDateLong(date);
    const blocks = grouped[date].map(menu => renderMealCard(menu)).join("");
    return `<div class="grid" style="gap:12px"><div class="day-header">${dayTitle}</div><div class="grid" style="gap:12px">${blocks}</div></div>`;
  }).join("");
}

/**
 * JAMI MAHSULOTLARNI HISOBLASH VA JADVALNI CHIZISH
 */
export function renderRequiredProducts(menus) {
  const card = document.getElementById("products-summary-card");
  const tbody = document.getElementById("products-table-body");
  
  if (!card || !tbody) return;

  const totals = {}; // { prod_id: { name, qty, unit } }
  let hasData = false;

  menus.forEach(menu => {
    const mType = String(menu.meal_type).toLowerCase();
    const countId = `count-${mType}`;
    const studentCount = parseInt(document.getElementById(countId)?.value || 0);

    if (studentCount > 0) {
      menu.items.forEach(item => {
        if (item.dish && item.dish.ingredients) {
          item.dish.ingredients.forEach(ing => {
            hasData = true;
            const p = ing.product;
            if (!totals[p.id]) totals[p.id] = { name: p.name, qty: 0, unit: p.unit };
            totals[p.id].qty += (parseFloat(ing.amount) * studentCount);
          });
        }
      });

      // Non hisobi
      if (menu.bread) {
        hasData = true;
        const bId = `b_${menu.bread.id}`;
        if (!totals[bId]) totals[bId] = { name: `Non (${menu.bread.weight} gr)`, qty: 0, unit: "dona" };
        totals[bId].qty += studentCount;
      }
    }
  });

  if (!hasData) {
    card.style.display = "none";
    return;
  }

  const sortedItems = Object.values(totals).sort((a, b) => a.name.localeCompare(b.name));
  
  tbody.innerHTML = sortedItems.map(i => `
    <tr>
      <td>${escapeHtml(i.name)}</td>
      <td class="qty-cell">${i.qty.toFixed(2)}</td>
      <td class="unit-cell">${escapeHtml(i.unit)}</td>
    </tr>
  `).join("");

  card.style.display = "block";
}

/**
 * EVENT DELEGATION: Bosishlarni eshitish
 */
export function initDashboardEventListeners() {
  const res = document.getElementById("results");
  if (!res) return;

  // Eski listenerni tozalab, yangisini qo'shish
  res.onclick = (e) => {
    const dishRow = e.target.closest(".dish-row");
    const viewBtn = e.target.closest(".small-btn");

    if (dishRow) {
      const dish = JSON.parse(dishRow.getAttribute("data-dish"));
      const mealType = dishRow.getAttribute("data-mealtype");
      openDishIngredients(dish, mealType);
    } else if (viewBtn) {
      const menu = JSON.parse(viewBtn.getAttribute("data-meal"));
      openMealDetails(menu);
    }
  };
}

function renderMealCard(menu) {
  const icon = { NONUSHTA:"☕", TUSHLIK:"🍲", TOLMA_CHOY:"🍰", KECHKI_OVQAT:"🌙" }[menu.meal_type] || "🍽️";
  const items = (menu.items || []).map(item => `
    <div class="dish-row" data-dish='${escapeAttr(JSON.stringify(item.dish))}' data-mealtype="${escapeAttr(menu.meal_type)}">
      <div class="dish-name">${escapeHtml(item.dish.name)}</div>
      <div class="dish-go">›</div>
    </div>
  `).join("");

  return `
    <div class="meal-card">
      <div class="meal-head">
        <div class="meal-left"><div class="meal-icon">${icon}</div><div class="meal-title">${menu.meal_type}</div></div>
        <button class="small-btn" data-meal='${escapeAttr(JSON.stringify(menu))}'>Ko‘rish</button>
      </div>
      <div class="meal-body">${items}</div>
    </div>
  `;
}

function openMealDetails(menu) {
  const items = (menu.items || []).map(x => `<li>${escapeHtml(x.dish.name)}</li>`).join("");
  const html = `
    <div class="badge"><b>Sana:</b> ${formatUzDateLong(menu.date)}</div>
    <div style="height:10px"></div>
    <ul style="color:var(--text); padding-left:20px;">${items}</ul>
  `;
  modal.open({ title: menu.meal_type, html });
}

function openDishIngredients(dish, mealType) {
  const mType = String(mealType).toLowerCase();
  const countId = `count-${mType}`;
  const studentCount = parseInt(document.getElementById(countId)?.value || 0);

  const top = `<div class="badge" style="width:100%;justify-content:space-between"><span>O‘quvchilar:</span><b>${studentCount} ta</b></div><div style="height:12px"></div>`;
  
  const rows = (dish.ingredients || []).map(ing => {
    const total = (parseFloat(ing.amount) * studentCount).toFixed(2);
    return `
      <div style="display:flex;justify-content:space-between;padding:10px 0;border-bottom:1px solid var(--border)">
        <div><b>${escapeHtml(ing.product.name)}</b><div style="font-size:12px;color:var(--muted)">${ing.amount} ${ing.product.unit} / porsiya</div></div>
        <b style="color:var(--brand2)">${total} ${ing.product.unit}</b>
      </div>`;
  }).join("");

  modal.open({ title: dish.name, html: top + (rows || "Retsept kiritilmagan") });
}

function formatUzDateLong(s) { return new Date(s).toLocaleDateString("uz-UZ", { weekday:"long", day:"numeric", month:"long", year:"numeric" }); }
function escapeHtml(s="") { return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;"); }
function escapeAttr(s="") { return escapeHtml(s).replace(/\n/g, " "); }
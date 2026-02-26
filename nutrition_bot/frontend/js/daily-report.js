// path: frontend/js/daily-report.js

// Auth tekshiruvi
if (!localStorage.getItem("yuksalish_token")) {
    window.location.href = "/pages/login.html";
}

const username = localStorage.getItem("yuksalish_username") || "";
const branchName = localStorage.getItem("yuksalish_branch_name") || "Filial";
let currentDate = "";

// --- INIT ---
const avatarEl = document.getElementById("avatarEl");
const branchLbl = document.getElementById("branchLabel");
if (avatarEl) avatarEl.textContent = branchName.charAt(0).toUpperCase();
if (branchLbl) branchLbl.textContent = branchName;

// Bugungi sana
const today = new Date().toISOString().split("T")[0];
document.getElementById("reportDate").value = today;

function logout() {
    localStorage.clear();
    window.location.href = "/pages/login.html";
}
function resetDate() {
    document.getElementById("reportDate").value = new Date().toISOString().split("T")[0];
    loadReport();
}

// --- LOAD REPORT ---
async function loadReport() {
    const date = document.getElementById("reportDate").value;
    if (!date) { alert("Sana tanlang!"); return; }
    currentDate = date;

    const statusEl = document.getElementById("statusMsg");
    const tableEl = document.getElementById("reportTable");
    const bodyEl = document.getElementById("reportBody");
    const sigEl = document.getElementById("sigSection");
    const actionBar = document.getElementById("actionBar");
    const statsRow = document.getElementById("statsRow");
    const badge = document.getElementById("tableCountBadge");

    // Reset
    statusEl.textContent = "⏳ Yuklanmoqda...";
    statusEl.className = "status-msg";
    statusEl.style.display = "block";
    tableEl.style.display = "none";
    sigEl.style.display = "none";
    actionBar.style.display = "none";
    statsRow.style.display = "none";
    badge.textContent = "";

    try {
        const res = await fetch(`/api/daily-report?username=${encodeURIComponent(username)}&date=${date}`);
        if (!res.ok) throw new Error(await res.text());
        const data = await res.json();

        // Stats
        document.getElementById("statProducts").textContent = data.items.length;
        document.getElementById("statStudents").textContent = data.student_count;
        document.getElementById("statMenus").textContent = data.branch_name.charAt(0);
        document.getElementById("statBranchName").textContent = data.branch_name;
        document.getElementById("statDate").textContent = data.date_uz;
        document.getElementById("topSub").textContent =
            `${data.branch_name}  ·  ${data.date_uz}  ·  ${data.student_count} ta o'quvchi`;
        statsRow.style.display = "grid";

        // Badge
        badge.innerHTML = data.items.length
            ? `<span class="badge">${data.items.length} ta mahsulot</span>`
            : "";

        // Jadval
        bodyEl.innerHTML = "";
        if (!data.items.length) {
            const emptyMsg = data.menu_count === 0
                ? "📅 Bu kun uchun <b>taomnoma kiritilmagan</b>"
                : "⚠️ Taomnoma bor, lekin <b>retseptlar kiritilmagan</b>.<br>Botda 📖 <b>Retseptlar</b> bo'limiga o'ting va har bir taomga masalliqlarni qo'shing.";
            bodyEl.innerHTML = `<tr><td colspan="3" class="empty-cell">${emptyMsg}</td></tr>`;
        } else {
            data.items.forEach((item, i) => {
                const tr = document.createElement("tr");
                tr.innerHTML = `
          <td>${i + 1}</td>
          <td>${item.product}</td>
          <td>${parseFloat(item.amount).toFixed(2)} ${item.unit}</td>`;
                bodyEl.appendChild(tr);
            });
        }

        statusEl.style.display = "none";
        tableEl.style.display = "table";
        sigEl.style.display = "block";
        actionBar.style.display = "flex";

    } catch (err) {
        statusEl.textContent = "❌ Xatolik: " + (err.message || "Server bilan bog'lanib bo'lmadi");
        statusEl.className = "status-msg error";
    }
}

// --- DOWNLOAD ---
async function downloadFile(type) {
    if (!currentDate) { alert("Avval hisobotni yuklang!"); return; }
    const url = `/api/daily-report/${type}?username=${encodeURIComponent(username)}&date=${currentDate}`;

    const btn = event.currentTarget;
    const orig = btn.innerHTML;
    btn.innerHTML = "⏳ ...";
    btn.disabled = true;

    try {
        const res = await fetch(url);
        if (!res.ok) throw new Error(await res.text());
        const blob = await res.blob();
        const link = document.createElement("a");
        link.href = URL.createObjectURL(blob);
        link.download = `hisobot_${branchName}_${currentDate}.${type === "pdf" ? "pdf" : "docx"}`;
        link.click();
        URL.revokeObjectURL(link.href);
    } catch (err) {
        alert("Yuklab olishda xato: " + err.message);
    } finally {
        btn.innerHTML = orig;
        btn.disabled = false;
    }
}

// Sahifa ochilsa bugun uchun auto-load
loadReport();

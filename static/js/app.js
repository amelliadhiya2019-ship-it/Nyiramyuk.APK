/**
 * NyiramYuk Client Motion & Interactive Helpers
 */
(function () {
  const progressBar = document.getElementById("top-progress-bar");
  const toastContainer = document.getElementById("toast-container");

  window.NyiramProgress = {
    start() {
      if (!progressBar) return;
      progressBar.classList.add("is-active");
      progressBar.style.width = "35%";
      setTimeout(() => {
        if (progressBar.classList.contains("is-active")) {
          progressBar.style.width = "72%";
        }
      }, 140);
    },
    done() {
      if (!progressBar) return;
      progressBar.style.width = "100%";
      setTimeout(() => {
        progressBar.classList.remove("is-active");
        progressBar.style.width = "0%";
      }, 220);
    },
  };

  window.showToast = function (message, type = "success") {
    if (!toastContainer) return;
    const toast = document.createElement("div");
    toast.className = `toast toast-${type}`;
    const icon = type === "error" ? "error" : "check_circle";
    toast.innerHTML = `<span class="material-symbols-outlined" style="font-size:18px;">${icon}</span><span></span>`;
    toast.querySelector("span:last-child").textContent = message;
    toastContainer.appendChild(toast);

    setTimeout(() => {
      toast.style.opacity = "0";
      toast.style.transform = "translateX(14px)";
      toast.style.transition = "all 180ms ease";
      setTimeout(() => toast.remove(), 200);
    }, 3800);
  };

  window.openModal = function (modalId) {
    const el = document.getElementById(modalId);
    if (!el) return;
    el.hidden = false;
    requestAnimationFrame(() => {
      el.classList.add("is-open");
    });
    document.body.style.overflow = "hidden";
  };

  window.closeModal = function (modalId) {
    const el = document.getElementById(modalId);
    if (!el) return;
    el.classList.remove("is-open");
    document.body.style.overflow = "";
    setTimeout(() => {
      if (!el.classList.contains("is-open")) {
        el.hidden = true;
      }
    }, 260);
  };

  // Close modal on backdrop click or Escape key
  document.addEventListener("click", (e) => {
    if (e.target.classList && e.target.classList.contains("modal-backdrop")) {
      closeModal(e.target.id);
    }
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      document.querySelectorAll(".modal-backdrop.is-open").forEach((m) => closeModal(m.id));
    }
  });

  // Animated Tabs
  window.switchTab = function (group, tabKey) {
    document.querySelectorAll(`[data-tab-group="${group}"]`).forEach((btn) => {
      btn.classList.toggle("is-active", btn.dataset.tab === tabKey);
    });
    document.querySelectorAll(`[data-panel-group="${group}"]`).forEach((panel) => {
      const active = panel.dataset.panel === tabKey;
      panel.hidden = !active;
      if (active) {
        panel.style.animation = "none";
        panel.offsetHeight; // reflow
        panel.style.animation = "";
      }
    });
  };

  // Instant Image Preview
  window.previewImage = function (inputEl, imgId) {
    const img = document.getElementById(imgId);
    if (!img || !inputEl.files || !inputEl.files[0]) return;
    const reader = new FileReader();
    reader.onload = (ev) => {
      img.src = ev.target.result;
      img.hidden = false;
    };
    reader.readAsDataURL(inputEl.files[0]);
  };

  // Quick Action: Tandai Selesai (AJAX)
  window.completeCareTask = async function (btn, plantId, careType) {
    const card = btn.closest(".schedule-item");
    if (btn.disabled) return;

    btn.disabled = true;
    const origHTML = btn.innerHTML;
    btn.innerHTML = `<span class="material-symbols-outlined" style="font-size:16px;">hourglass_top</span><span>Menyimpan...</span>`;
    if (card) card.classList.add("is-completing");
    NyiramProgress.start();

    try {
      const res = await fetch("/api/care/complete", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ plant_id: plantId, care_type: careType }),
      });
      const data = await res.json();
      if (!res.ok || !data.ok) {
        throw new Error(data.error || "Gagal mencatat perawatan.");
      }

      showToast(data.message || "Perawatan dicatat!", "success");

      // Update summary counters if present on dashboard
      if (data.counts) {
        const map = {
          "stat-overdue": data.counts["Overdue"],
          "stat-today": data.counts["Due Today"],
          "stat-upcoming": data.counts["Upcoming"],
        };
        Object.entries(map).forEach(([id, val]) => {
          const el = document.getElementById(id);
          if (el && val !== undefined) el.textContent = val;
        });
      }

      // Smoothly refresh page state or update card badge
      setTimeout(() => {
        window.location.reload();
      }, 420);
    } catch (err) {
      if (card) card.classList.remove("is-completing");
      btn.disabled = false;
      btn.innerHTML = origHTML;
      showToast(err.message || "Terjadi kesalahan.", "error");
    } finally {
      NyiramProgress.done();
    }
  };

  // Show progress bar on form submits
  document.addEventListener("submit", () => {
    NyiramProgress.start();
  });

  // Auto-hide server flash toasts
  document.querySelectorAll(".toast[data-auto-dismiss]").forEach((t) => {
    setTimeout(() => {
      t.style.opacity = "0";
      t.style.transition = "opacity 200ms ease";
      setTimeout(() => t.remove(), 220);
    }, 4000);
  });
})();

(function () {
  const tokenKey = "holipath_token";
  const publicPages = ["login", "register", "password-reset-request", "password-reset"];

  function pageId() {
    return document.body.dataset.page || "";
  }

  function showAlert(message, type = "success") {
    const box = document.getElementById("alertBox");
    if (!box) return;
    box.innerHTML = `<div class="alert alert-${type}" role="alert">${message}</div>`;
  }

  function getCookie(name) {
    const cookies = document.cookie.split(";").map((value) => value.trim());
    const cookie = cookies.find((entry) => entry.startsWith(`${name}=`));
    return cookie ? decodeURIComponent(cookie.split("=")[1]) : "";
  }

  function authToken() {
    return localStorage.getItem(tokenKey);
  }

  function setAuthToken(token) {
    localStorage.setItem(tokenKey, token);
  }

  function clearAuthToken() {
    localStorage.removeItem(tokenKey);
  }

  function toIsoFromDatetimeLocal(value) {
    if (!value) return null;
    return new Date(value).toISOString();
  }

  async function api(path, options = {}, requireAuth = true) {
    const headers = {
      "Content-Type": "application/json",
      "X-CSRFToken": getCookie("csrf_token"),
      ...(options.headers || {}),
    };

    if (requireAuth && authToken()) {
      headers.Authorization = `Bearer ${authToken()}`;
    }

    const response = await fetch(path, { ...options, headers });
    const payload = await response.json().catch(() => ({}));

    if (!response.ok) {
      const error = payload.error || payload.message || "Request failed";
      throw new Error(error);
    }

    return payload;
  }

  function guardPage() {
    const id = pageId();
    const hasToken = Boolean(authToken());
    const isPublic = publicPages.includes(id);

    const authNav = document.getElementById("authNav");
    if (authNav && isPublic) authNav.classList.add("d-none");

    if (!isPublic && !hasToken) {
      window.location.href = "/login";
    }
    if (isPublic && hasToken && id !== "password-reset") {
      window.location.href = "/dashboard";
    }
  }

  function setupLogout() {
    const logoutBtn = document.getElementById("logoutBtn");
    if (!logoutBtn) return;
    logoutBtn.addEventListener("click", () => {
      clearAuthToken();
      window.location.href = "/login";
    });
  }

  function renderSimpleList(containerId, items, mapper) {
    const target = document.getElementById(containerId);
    if (!target) return;

    if (!items.length) {
      target.innerHTML = "<p class='text-muted mb-0'>No records yet.</p>";
      return;
    }

    target.innerHTML = items.map(mapper).join("");
  }

  async function initLogin() {
    const form = document.getElementById("loginForm");
    if (!form) return;

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const formData = new FormData(form);

      try {
        const result = await api(
          "/api/auth/login",
          {
            method: "POST",
            body: JSON.stringify({
              email: formData.get("email"),
              password: formData.get("password"),
            }),
          },
          false
        );
        setAuthToken(result.access_token);
        window.location.href = "/dashboard";
      } catch (error) {
        showAlert(error.message, "danger");
      }
    });
  }

  async function initRegister() {
    const form = document.getElementById("registerForm");
    if (!form) return;

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const formData = new FormData(form);

      try {
        const result = await api(
          "/api/auth/register",
          {
            method: "POST",
            body: JSON.stringify({
              name: formData.get("name"),
              email: formData.get("email"),
              password: formData.get("password"),
            }),
          },
          false
        );
        setAuthToken(result.access_token);
        window.location.href = "/dashboard";
      } catch (error) {
        showAlert(error.message, "danger");
      }
    });
  }

  async function initResetRequest() {
    const form = document.getElementById("resetRequestForm");
    if (!form) return;

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const formData = new FormData(form);

      try {
        const result = await api(
          "/api/auth/request-password-reset",
          {
            method: "POST",
            body: JSON.stringify({ email: formData.get("email") }),
          },
          false
        );
        showAlert(result.message, "success");
        form.reset();
      } catch (error) {
        showAlert(error.message, "danger");
      }
    });
  }

  async function initResetPassword() {
    const form = document.getElementById("resetPasswordForm");
    if (!form) return;

    const token = form.dataset.token;
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const formData = new FormData(form);

      try {
        const result = await api(
          `/api/auth/reset-password/${token}`,
          {
            method: "POST",
            body: JSON.stringify({ password: formData.get("password") }),
          },
          false
        );
        showAlert(result.message, "success");
        setTimeout(() => {
          window.location.href = "/login";
        }, 1000);
      } catch (error) {
        showAlert(error.message, "danger");
      }
    });
  }

  async function listAddictions() {
    const tableBody = document.querySelector("#addictionsTable tbody");
    if (!tableBody) return;

    const result = await api("/api/addictions");
    tableBody.innerHTML = result.items
      .map(
        (item) => `
      <tr>
        <td>${item.name}</td>
        <td>${item.start_date}</td>
        <td>${item.last_relapse || "-"}</td>
        <td>${item.streak}</td>
        <td>
          <a class="btn btn-sm btn-outline-primary" href="/addictions/${item.id}">View</a>
          <button class="btn btn-sm btn-outline-danger" data-delete-id="${item.id}" type="button">Delete</button>
        </td>
      </tr>
    `
      )
      .join("");

    tableBody.querySelectorAll("button[data-delete-id]").forEach((button) => {
      button.addEventListener("click", async () => {
        try {
          await api(`/api/addictions/${button.dataset.deleteId}`, { method: "DELETE" });
          await listAddictions();
          showAlert("Addiction deleted", "success");
        } catch (error) {
          showAlert(error.message, "danger");
        }
      });
    });
  }

  async function initDashboard() {
    const form = document.getElementById("addictionForm");
    if (!form) return;

    await listAddictions();

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const formData = new FormData(form);

      try {
        await api("/api/addictions", {
          method: "POST",
          body: JSON.stringify({
            name: formData.get("name"),
            start_date: formData.get("start_date"),
            last_relapse: formData.get("last_relapse") || null,
            description: formData.get("description") || null,
          }),
        });
        form.reset();
        await listAddictions();
        showAlert("Addiction saved", "success");
      } catch (error) {
        showAlert(error.message, "danger");
      }
    });
  }

  async function loadAddictionOptions(selectId) {
    const select = document.getElementById(selectId);
    if (!select) return;

    const result = await api("/api/addictions");
    select.innerHTML = `<option value="">Select addiction</option>${result.items
      .map((item) => `<option value="${item.id}">${item.name}</option>`)
      .join("")}`;
  }

  async function initCheckins() {
    const form = document.getElementById("checkinForm");
    if (!form) return;

    await loadAddictionOptions("checkinAddictionSelect");

    async function refresh() {
      const result = await api("/api/checkins");
      renderSimpleList("checkinsList", result.items, (item) => {
        return `<div class="border rounded p-2 mb-2">
          <strong>${item.date}</strong> | Mood: ${item.mood}/10 | Cravings: ${item.cravings}/10
          <div>${item.journal_text || ""}</div>
        </div>`;
      });
    }

    await refresh();

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const formData = new FormData(form);
      try {
        await api("/api/checkins", {
          method: "POST",
          body: JSON.stringify({
            addiction_id: Number(formData.get("addiction_id")),
            mood: Number(formData.get("mood")),
            cravings: Number(formData.get("cravings")),
            date: formData.get("date") || null,
            journal_text: formData.get("journal_text") || null,
          }),
        });
        form.reset();
        await refresh();
        showAlert("Check-in saved", "success");
      } catch (error) {
        showAlert(error.message, "danger");
      }
    });
  }

  async function initGoals() {
    const form = document.getElementById("goalForm");
    if (!form) return;

    await loadAddictionOptions("goalAddictionSelect");

    async function refresh() {
      const result = await api("/api/goals");
      renderSimpleList("goalsList", result.items, (item) => {
        return `<div class="border rounded p-2 mb-2 d-flex justify-content-between align-items-center">
          <div>
            <strong>${item.title}</strong> ${item.is_milestone ? "<span class='badge text-bg-info'>Milestone</span>" : ""}
            <div class="small text-muted">Target: ${item.target_date || "-"}</div>
          </div>
          <button class="btn btn-sm ${item.completed ? "btn-success" : "btn-outline-success"}" data-goal-id="${item.id}" data-completed="${item.completed}">
            ${item.completed ? "Completed" : "Mark done"}
          </button>
        </div>`;
      });

      document.querySelectorAll("button[data-goal-id]").forEach((button) => {
        button.addEventListener("click", async () => {
          try {
            await api(`/api/goals/${button.dataset.goalId}`, {
              method: "PUT",
              body: JSON.stringify({ completed: button.dataset.completed !== "true" }),
            });
            await refresh();
          } catch (error) {
            showAlert(error.message, "danger");
          }
        });
      });
    }

    await refresh();

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const formData = new FormData(form);
      try {
        await api("/api/goals", {
          method: "POST",
          body: JSON.stringify({
            addiction_id: Number(formData.get("addiction_id")),
            title: formData.get("title"),
            target_date: formData.get("target_date") || null,
            is_milestone: formData.get("is_milestone") === "on",
            notes: formData.get("notes") || null,
          }),
        });
        form.reset();
        await refresh();
        showAlert("Goal saved", "success");
      } catch (error) {
        showAlert(error.message, "danger");
      }
    });
  }

  async function initGuidance() {
    const form = document.getElementById("guidanceForm");
    if (!form) return;

    async function refresh() {
      const result = await api("/api/queries");
      renderSimpleList("guidanceList", result.items, (item) => {
        const sources = (item.source_urls || [])
          .map((url) => `<li><a href="${url}" target="_blank" rel="noopener noreferrer">${url}</a></li>`)
          .join("");
        return `<div class="border rounded p-3 mb-2">
          <div><strong>Q:</strong> ${item.question}</div>
          <div><strong>A:</strong> ${item.response}</div>
          <ul class="small mb-0 mt-2">${sources}</ul>
        </div>`;
      });
    }

    await refresh();

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const formData = new FormData(form);
      try {
        await api("/api/queries", {
          method: "POST",
          body: JSON.stringify({ question: formData.get("question") }),
        });
        form.reset();
        await refresh();
        showAlert("Guidance generated", "success");
      } catch (error) {
        showAlert(error.message, "danger");
      }
    });
  }

  async function initNotifications() {
    const form = document.getElementById("notificationForm");
    if (!form) return;

    async function refresh() {
      const result = await api("/api/notifications");
      renderSimpleList("notificationsList", result.items, (item) => {
        return `<div class="border rounded p-2 mb-2 d-flex justify-content-between align-items-center">
          <div>
            <strong>${item.title}</strong> <span class="badge text-bg-secondary">${item.kind}</span>
            <div>${item.message}</div>
            <div class="small text-muted">Send at: ${item.send_at || "-"}</div>
          </div>
          <button class="btn btn-sm ${item.is_read ? "btn-success" : "btn-outline-secondary"}" data-read-id="${item.id}" data-is-read="${item.is_read}">
            ${item.is_read ? "Read" : "Mark read"}
          </button>
        </div>`;
      });

      document.querySelectorAll("button[data-read-id]").forEach((button) => {
        button.addEventListener("click", async () => {
          try {
            await api(`/api/notifications/${button.dataset.readId}`, {
              method: "PUT",
              body: JSON.stringify({ is_read: button.dataset.isRead !== "true" }),
            });
            await refresh();
          } catch (error) {
            showAlert(error.message, "danger");
          }
        });
      });
    }

    await refresh();

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const formData = new FormData(form);
      try {
        await api("/api/notifications", {
          method: "POST",
          body: JSON.stringify({
            title: formData.get("title"),
            message: formData.get("message"),
            kind: formData.get("kind"),
            send_at: toIsoFromDatetimeLocal(formData.get("send_at")),
          }),
        });
        form.reset();
        await refresh();
        showAlert("Notification saved", "success");
      } catch (error) {
        showAlert(error.message, "danger");
      }
    });

    const sendRemindersBtn = document.getElementById("sendRemindersBtn");
    if (sendRemindersBtn) {
      sendRemindersBtn.addEventListener("click", async () => {
        try {
          const result = await api("/api/notifications/send-reminders", { method: "POST", body: JSON.stringify({}) });
          showAlert(`Reminder emails sent: ${result.sent}`, "success");
        } catch (error) {
          showAlert(error.message, "danger");
        }
      });
    }
  }

  async function initAddictionDetail() {
    const hidden = document.getElementById("addictionId");
    if (!hidden) return;

    const addictionId = hidden.value;
    const relapseForm = document.getElementById("relapseForm");

    async function refresh() {
      const addiction = await api(`/api/addictions/${addictionId}`);
      const relapses = await api(`/api/addictions/${addictionId}/relapses`);

      renderSimpleList("relapseList", relapses.items, (item) => {
        return `<div class="border rounded p-2 mb-2"><strong>${item.date}</strong> - ${item.trigger}<div>${item.notes || ""}</div></div>`;
      });

      const canvas = document.getElementById("streakChart");
      if (canvas) {
        const values = [addiction.item.streak, Math.max(addiction.item.streak - 1, 0), Math.max(addiction.item.streak - 2, 0)];
        const existing = Chart.getChart(canvas);
        if (existing) existing.destroy();
        new Chart(canvas, {
          type: "line",
          data: {
            labels: ["Today", "Yesterday", "2 days ago"],
            datasets: [
              {
                label: "Streak days",
                data: values,
                borderColor: "#0d6efd",
                tension: 0.25,
              },
            ],
          },
        });
      }
    }

    await refresh();

    relapseForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const formData = new FormData(relapseForm);
      try {
        await api(`/api/addictions/${addictionId}/relapses`, {
          method: "POST",
          body: JSON.stringify({
            trigger: formData.get("trigger"),
            date: formData.get("date") || null,
            notes: formData.get("notes") || null,
          }),
        });
        relapseForm.reset();
        await refresh();
        showAlert("Relapse saved", "success");
      } catch (error) {
        showAlert(error.message, "danger");
      }
    });
  }

  async function bootstrap() {
    guardPage();
    setupLogout();

    const id = pageId();
    if (id === "login") await initLogin();
    if (id === "register") await initRegister();
    if (id === "password-reset-request") await initResetRequest();
    if (id === "password-reset") await initResetPassword();
    if (id === "dashboard") await initDashboard();
    if (id === "checkins") await initCheckins();
    if (id === "goals") await initGoals();
    if (id === "guidance") await initGuidance();
    if (id === "notifications") await initNotifications();
    if (id === "addiction-detail") await initAddictionDetail();
  }

  bootstrap().catch((error) => {
    if (error.message.includes("Missing Authorization Header") || error.message.includes("Token has expired")) {
      clearAuthToken();
      window.location.href = "/login";
      return;
    }
    showAlert(error.message, "danger");
  });
})();

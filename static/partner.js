document.addEventListener("DOMContentLoaded", async () => {
  let user = null;

  try {
    const res = await fetch("/whoami", { credentials: "include" });
    if (!res.ok) throw new Error("Не авторизован");
    user = await res.json();
  } catch {
    return window.location.href = "/login.html";
  }

  const partnerSummary = document.getElementById("partner-summary");
  const partnerSearch = document.getElementById("partner-search");
  const sharedFormContent = document.getElementById("sharedFormContent");
  const searchInput = document.getElementById("searchInput");
  const searchResults = document.getElementById("searchResults");
  const toastBox = document.getElementById("toast");
  const btnForBoth = document.getElementById("btnForBoth");
  const btnPersonal = document.getElementById("btnPersonal");
  const btnDeletePartner = document.getElementById("btnDeletePartner");
  const confirmModal = document.getElementById("confirmModal");
  const confirmBreakup = document.getElementById("confirmBreakup");
  const cancelBreakup = document.getElementById("cancelBreakup");

  let partnerGender = null;

  const fieldNames = {
    together_since: "Дата начала отношений",
    important_date_desc: "Описание важной даты",
    have_children: "Есть ли дети (да/нет)",
    love_language: "Язык любви",
    important_reminders: "Важные напоминания",
    traditions: "Традиции",
    important_places: "Важные места",
    shared_dream: "Общая мечта",
    goals_year: "Цели на год",
    custom_reminders: "Пользовательские напоминания",
    wants_recommendations: "Хочет рекомендации (да/нет)"
  };

  function showToast(message) {
    toastBox.textContent = message;
    toastBox.classList.add("show");
    setTimeout(() => toastBox.classList.remove("show"), 15000);
  }

  function calculateAge(birthDateStr) {
    const birthDate = new Date(birthDateStr);
    const today = new Date();
    let age = today.getFullYear() - birthDate.getFullYear();
    const m = today.getMonth() - birthDate.getMonth();
    if (m < 0 || (m === 0 && today.getDate() < birthDate.getDate())) {
      age--;
    }
    return age;
  }

  async function fetchPartnerStatus() {
    const res = await fetch(`/partner/status`, {
      credentials: "include"
    });
    const data = await res.json();

   if (data.has_partner) {
  partnerSummary.classList.remove("hidden");

  await fetch(`/partner/summary/${data.partner_id}`, {
    credentials: "include"
  });

  await fetch(`/partner/shared/${data.partner_id}`, {
    credentials: "include"
  });

  btnForBoth.classList.remove("hidden");
  btnPersonal.classList.remove("hidden");
} else {
      partnerSearch.classList.remove("hidden");
      sharedFormContent.innerHTML = '<p class="text-gray-500 italic">Нет партнёра</p>';
      btnForBoth.classList.add("hidden");
      btnPersonal.classList.add("hidden");
    }
  }

  async function fetchPartnerSummary(partnerId) {
    const res = await fetch(`/profile`, {
      credentials: "include"
    });
    const data = await res.json();

    partnerGender = data.user_gender;
    document.getElementById("partnerAvatar").src = data.user_avatar;
    document.getElementById("partnerName").textContent = data.username;
    const birthDate = data.user_age || null;
    const age = birthDate ? calculateAge(birthDate) : "—";
    document.getElementById("partnerBirth").textContent = birthDate ? `Дата рождения: ${birthDate}` : "Дата рождения: —";
    document.getElementById("partnerAgeCity").textContent = `${age} лет, ${data.user_city || '—'}, ${data.user_country || '—'}`;
    document.getElementById("partnerPurpose").textContent = `Цель: ${data.user_purpose || '—'}`;
  }

  async function fetchSharedProfile(partnerId) {
    const res = await fetch(`/partner/profile/shared`, {
      credentials: "include"
    });
    const data = await res.json();

    sharedFormContent.innerHTML = "";
    const editableFields = Object.keys(fieldNames);
    const selectFields = {
      have_children: ["", "да", "нет"],
      wants_recommendations: ["", "да", "нет"]
    };

    function renderReadOnlyView() {
      sharedFormContent.innerHTML = "";
      editableFields.forEach((key) => {
        const label = fieldNames[key];
        const value = data[key];

        const wrapper = document.createElement("div");
        wrapper.classList.add("flex", "flex-col");

        const labelEl = document.createElement("label");
        labelEl.textContent = label;

        const valueEl = document.createElement("p");
        valueEl.className = "mt-1 text-gray-700";
        valueEl.textContent = value === true ? "да" : value === false ? "нет" : (value || "—");

        wrapper.appendChild(labelEl);
        wrapper.appendChild(valueEl);
        sharedFormContent.appendChild(wrapper);
      });

      const editBtn = document.createElement("button");
      editBtn.textContent = "Редактировать";
      editBtn.className = "mt-4 bg-pink-500 text-white px-4 py-2 rounded hover:bg-pink-600";
      editBtn.addEventListener("click", renderEditForm);
      sharedFormContent.appendChild(editBtn);
    }

    function renderEditForm() {
      sharedFormContent.innerHTML = "";
      const form = document.createElement("form");
      form.classList.add("space-y-3", "text-sm", "text-gray-800");

      editableFields.forEach((key) => {
        const label = fieldNames[key];
        const value = data[key] || "";

        const wrapper = document.createElement("div");
        wrapper.classList.add("flex", "flex-col");

        const labelEl = document.createElement("label");
        labelEl.textContent = label;
        labelEl.setAttribute("for", key);

        let input;

        if (selectFields[key]) {
          input = document.createElement("select");
          input.id = key;
          input.name = key;
          input.className = "border rounded px-3 py-2 mt-1";
          selectFields[key].forEach(optionValue => {
            const opt = document.createElement("option");
            opt.value = optionValue;
            opt.textContent = optionValue === "" ? "—" : optionValue;
            if (value?.toLowerCase?.() === optionValue.toLowerCase()) {
              opt.selected = true;
            }
            input.appendChild(opt);
          });
        } else {
          input = document.createElement("input");
          input.type = key === "together_since" ? "date" : "text";
          input.id = key;
          input.name = key;
          input.value = value;
          input.className = "border rounded px-3 py-2 mt-1";
        }

        wrapper.appendChild(labelEl);
        wrapper.appendChild(input);
        form.appendChild(wrapper);
      });

      const submitBtn = document.createElement("button");
      submitBtn.type = "submit";
      submitBtn.textContent = "Сохранить";
      submitBtn.className = "mt-4 bg-pink-600 text-white px-4 py-2 rounded hover:bg-pink-700";
      form.appendChild(submitBtn);

      form.addEventListener("submit", async (e) => {
        e.preventDefault();
        const payload = {};

        editableFields.forEach((key) => {
          const input = document.getElementById(key);
          if (!input) return;
          let value = input.value.trim();

          if (key === "have_children" || key === "wants_recommendations") {
            value = value.toLowerCase() === "да" ? true : value.toLowerCase() === "нет" ? false : null;
          }

          payload[key] = value || null;
        });

        const updateRes = await fetch("/partner/profile/update", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
          credentials: "include"
        });

        const result = await updateRes.json();
        showToast(result.detail || "Обновлено");
        Object.assign(data, payload);
        renderReadOnlyView();
      });

      sharedFormContent.appendChild(form);
    }

    renderReadOnlyView();
  }

  async function sendPartnerRequest(username) {
    const res = await fetch("/partner/request", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ sender_id: user.user_id, partner_username: username }),
      credentials: "include"
    });
    const data = await res.json();
    showToast(data.detail || "Заявка отправлена");
  }

  cancelBreakup?.addEventListener("click", () => {
    confirmModal.classList.add("hidden");
  });

  confirmBreakup?.addEventListener("click", async () => {
    confirmModal.classList.add("hidden");
    const res = await fetch("/partner/remove", {
      method: "DELETE",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user_id: user.user_id }),
      credentials: "include"
    });
    const result = await res.json();
    showToast(result.detail);
    setTimeout(() => location.reload(), 1000);
  });

  btnDeletePartner?.addEventListener("click", () => {
    confirmModal.classList.remove("hidden");
  });

  searchInput?.addEventListener("input", async (e) => {
    const query = e.target.value.trim();
    if (!query) return (searchResults.innerHTML = "");

    const res = await fetch("/partner/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query }),
      credentials: "include"
    });

    const data = await res.json();
    searchResults.innerHTML = "";

    if (data.length === 0) {
      searchResults.innerHTML = '<li class="text-gray-500">Никого не найдено</li>';
      return;
    }

    data.forEach((userItem) => {
      const li = document.createElement("li");
      li.className = "p-2 bg-gray-100 rounded hover:bg-gray-200 cursor-pointer";
      li.textContent = userItem.username;
      li.addEventListener("click", () => sendPartnerRequest(userItem.username));
      searchResults.appendChild(li);
    });
  });

  fetchPartnerStatus();
});

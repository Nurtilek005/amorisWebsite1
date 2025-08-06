document.addEventListener("DOMContentLoaded", async () => {
  let currentUser = null;
  let currentProfile = null;

  const toastBox = document.getElementById("toast");
  const nameEl = document.getElementById("infoName");
  const inputEl = document.getElementById("usernameInput");
  const cooldownEl = document.getElementById("usernameCooldown");
  const editBtn = document.getElementById("editUsernameBtn");
  const saveBtn = document.getElementById("saveUsernameBtn");
  let originalName = nameEl?.textContent;

  function showToast(message) {
    if (!toastBox) return;
    toastBox.innerText = message;
    toastBox.classList.add("toast", "show");
    setTimeout(() => {
      toastBox.classList.remove("show");
      toastBox.innerText = "";
    }, 3000);
  }

  function formatCooldown(hours) {
    const days = Math.floor(hours / 24);
    const hrs = Math.floor(hours % 24);
    return `${days}д ${hrs}ч`;
  }

  function calculateAge(birthdate) {
    const birth = new Date(birthdate);
    const today = new Date();
    let age = today.getFullYear() - birth.getFullYear();
    const m = today.getMonth() - birth.getMonth();
    if (m < 0 || (m === 0 && today.getDate() < birth.getDate())) age--;
    return age;
  }

  async function getCurrentUser() {
    try {
      const res = await fetch("/whoami", { credentials: "include" });
      if (!res.ok) throw new Error();
      return await res.json();
    } catch {
      window.location.href = "/login.html";
    }
  }

  async function getProfile(userId) {
    const res = await fetch("/profile", { credentials: "include" });
    if (!res.ok) throw new Error("Не удалось получить профиль");
    return await res.json();
  }

  function toggleEdit() {
    const fields = [
      { id: "infoGender", key: "user_gender", type: "select" },
      { id: "infoCountry", key: "user_country", type: "country" },
      { id: "infoCity", key: "user_city", type: "city" },
      { id: "infoBirthdate", key: "user_age", type: "date" },
      { id: "infoHeight", key: "user_height" },
      { id: "infoAboutMe", key: "user_about_me" }
    ];

    fields.forEach(({ id, key, type }) => {
      const el = document.getElementById(id);
      const value = currentProfile?.[key] || "";

      if (!el) return;

      if (type === "select") {
        el.innerHTML = `<select class="bg-white text-black border rounded px-3 py-2 w-full">
          <option value="">Не указан</option>
          <option value="Мужской" ${value === "Мужской" ? "selected" : ""}>Мужской</option>
          <option value="Женский" ${value === "Женский" ? "selected" : ""}>Женский</option>
        </select>`;
      } else if (type === "date") {
        el.innerHTML = `<input type="date" class="bg-white text-black border rounded px-3 py-2 w-full" value="${value}" />`;
        const birthInput = el.querySelector("input");
        birthInput?.addEventListener("change", () => {
          const age = calculateAge(birthInput.value);
          document.getElementById("infoAge").textContent = isNaN(age) ? "-" : `${age} лет`;
        });
      } else if (type === "country") {
        el.innerHTML = `<input type="text" id="countryInput" class="bg-white text-black border rounded px-3 py-2 w-full" value="${value}" />`;
      } else if (type === "city") {
        el.innerHTML = `<input type="text" id="cityInput" class="bg-white text-black border rounded px-3 py-2 w-full" value="${value}" />`;
      } else if (id === "infoAboutMe") {
        el.innerHTML = `<textarea class="bg-white text-black border rounded px-3 py-2 w-full min-h-[100px] resize-y">${value}</textarea>`;
      } else {
        el.innerHTML = `<input type="text" class="bg-white text-black border rounded px-3 py-2 w-full" value="${value}" />`;
      }
    });

    setTimeout(() => {
      const countryInput = document.getElementById("countryInput");
      const cityInput = document.getElementById("cityInput");

      if (countryInput) {
        $(countryInput).autocomplete({
          source: async (request, response) => {
            try {
const res = await fetch(`/api/search-countries?q=${encodeURIComponent(request.term)}`, {
  credentials: "include"
});
              const countries = await res.json();
              response(countries);
            } catch {
              response([]);
            }
          },
          minLength: 0,
          delay: 100
        }).focus(() => $(countryInput).autocomplete("search", ""));
      }

      if (cityInput) {
        $(cityInput).autocomplete({
          source: async (request, response) => {
            const country = countryInput?.value.trim();
            if (!country) return response([]);
            try {
const res = await fetch(`/api/search-cities?q=${encodeURIComponent(request.term)}&country=${encodeURIComponent(country)}`, {
  credentials: "include"
});
              const cities = await res.json();
              response(cities);
            } catch {
              response([]);
            }
          },
          minLength: 0,
          delay: 100
        }).focus(() => $(cityInput).autocomplete("search", ""));
      }

      document.getElementById("editProfileBtn")?.classList.add("hidden");
      const saveButton = document.getElementById("saveProfileBtn");
      if (saveButton) {
        saveButton.classList.remove("hidden");
        saveButton.onclick = saveProfile;
      }
    }, 200);
  }

  async function saveProfile() {
    const gender = document.querySelector("#infoGender select")?.value;
    if (!gender) return showToast("Пожалуйста, выберите пол");

    const payload = {
      user_id: currentUser.user_id,
      user_gender: gender,
      user_country: document.querySelector("#countryInput")?.value || "",
      user_city: document.querySelector("#cityInput")?.value || "",
      user_age: document.querySelector("#infoBirthdate input")?.value,
      user_height: document.querySelector("#infoHeight input")?.value,
      user_about_me: document.querySelector("#infoAboutMe textarea")?.value || "",
      user_avatar: null
    };

    const res = await fetch("/profile", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(payload),
  credentials: "include"
});


    if (res.ok) {
      showToast("Анкета обновлена");
      setTimeout(() => location.reload(), 1000);
    } else {
      const data = await res.json();
      showToast("Ошибка при сохранении: " + JSON.stringify(data));
    }
  }

  saveBtn?.addEventListener("click", async () => {
    const newUsername = inputEl.value.trim();
    if (!newUsername || newUsername === originalName) return;

    try {
      const res = await fetch("/update-username", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ user_id: currentUser.user_id, new_username: newUsername }),
        credentials: "include"
      });

      const data = await res.json();

      if (!res.ok) {
        if (data.remaining_hours) {
          cooldownEl.textContent = `можно через ${formatCooldown(data.remaining_hours)}`;
          cooldownEl.classList.remove("hidden");
          showToast("Сменить имя можно раз в 7 дней");
        } else {
          showToast(data.detail || "Ошибка смены имени");
        }
        return;
      }

      nameEl.textContent = newUsername;
      originalName = newUsername;
      nameEl.classList.remove("hidden");
      inputEl.classList.add("hidden");
      saveBtn.classList.add("hidden");
      editBtn.classList.remove("hidden");
      cooldownEl.textContent = "можно через 7д 0ч";
      cooldownEl.classList.remove("hidden");

      showToast("Имя обновлено");
    } catch {
      showToast("Ошибка сети");
    }
  });

  editBtn?.addEventListener("click", () => {
    inputEl.value = originalName;
    nameEl.classList.add("hidden");
    inputEl.classList.remove("hidden");
    editBtn.classList.add("hidden");
    saveBtn.classList.remove("hidden");
  });

  document.getElementById("editProfileBtn")?.addEventListener("click", toggleEdit);

  window.logout = function () {
    window.location.href = "/login.html";
  };

  currentUser = await getCurrentUser();
  currentProfile = await getProfile(currentUser.user_id);

  nameEl.textContent = currentProfile.username || "—";
  originalName = currentProfile.username;
  if (currentProfile.last_username_change) {
    const lastChange = new Date(currentProfile.last_username_change);
    const now = new Date();
    const hoursSince = (now - lastChange) / (1000 * 60 * 60);
    if (hoursSince < 168) {
      const remaining = 168 - hoursSince;
      cooldownEl.textContent = `можно через ${formatCooldown(remaining)}`;
      cooldownEl.classList.remove("hidden");
      editBtn?.setAttribute("disabled", true);
      editBtn?.classList.add("opacity-30", "cursor-not-allowed");
    }
  }

  document.getElementById("infoGender").textContent = currentProfile.user_gender || "-";
  document.getElementById("infoCountry").textContent = currentProfile.user_country || "-";
  document.getElementById("infoCity").textContent = currentProfile.user_city || "-";
  document.getElementById("infoBirthdate").textContent = currentProfile.user_age || "-";
  document.getElementById("infoAge").textContent = currentProfile.user_age ? `${calculateAge(currentProfile.user_age)} лет` : "-";
  document.getElementById("infoHeight").textContent = currentProfile.user_height || "-";
  document.getElementById("infoAboutMe").textContent = currentProfile.user_about_me || "-";

  const avatarImg = document.getElementById("profileAvatar");
  if (currentProfile.user_avatar && avatarImg) {
    avatarImg.src = currentProfile.user_avatar;
  }

  const navInterval = setInterval(() => {
    const el = document.getElementById("userGreeting");
    if (el) {
      el.textContent = `Привет, ${currentUser.username}`;
      clearInterval(navInterval);
    }
  }, 100);
    // 📸 Открытие модалки аватара
  const avatarImg = document.getElementById("avatar");
  const avatarView = document.getElementById("avatarView");
  const avatarModal = document.getElementById("avatarModal");
  const modalAvatarImage = document.getElementById("modalAvatarImage");

  avatarView?.addEventListener("click", () => {
    modalAvatarImage.src = avatarImg?.src || "/static/avatars/default.png";
    avatarModal?.classList.remove("hidden");
  });

  // ❌ Закрытие модалки
  document.getElementById("closeAvatarModal")?.addEventListener("click", () => {
    avatarModal?.classList.add("hidden");
  });

  // 📤 Обновление аватара
  const avatarFileInput = document.createElement("input");
  avatarFileInput.type = "file";
  avatarFileInput.accept = "image/*";
  avatarFileInput.classList.add("hidden");
  document.body.appendChild(avatarFileInput);

  document.getElementById("updateAvatarBtn")?.addEventListener("click", () => {
    avatarFileInput.click();
  });

  avatarFileInput.addEventListener("change", async () => {
    const file = avatarFileInput.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append("user_id", currentUser.user_id);
    formData.append("file", file);
try {
    const res = await fetch("/upload-avatar/", {
      method: "POST",
      body: formData,
      credentials: "include"
    });
} catch (error) {
  console.error("Ошибка сети:", error);
  showToast("Ошибка при отправке запроса");
}
    if (res.ok) {
      const data = await res.json();
      avatarImg.src = data.avatar_url;
      avatarModal.classList.add("hidden");
      showToast("Аватар обновлён");
    } else {
      showToast("Ошибка при загрузке аватара");
    }
  });

  // 🗑 Удаление аватара
  document.getElementById("removeAvatarBtn")?.addEventListener("click", async () => {
    const res = await fetch("/remove-avatar", {
      method: "DELETE",
      credentials: "include"
    });

    if (res.ok) {
      avatarImg.src = "/static/avatars/default.png";
      avatarModal.classList.add("hidden");
      showToast("Аватар удалён");
    } else {
      showToast("Ошибка при удалении аватара");
    }
  });

});

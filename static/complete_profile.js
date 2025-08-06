document.addEventListener("DOMContentLoaded", async () => {
  const toastBox = document.getElementById("toast");

  function showToast(message) {
    toastBox.innerText = message;
    toastBox.classList.add("toast", "show");
    setTimeout(() => {
      toastBox.classList.remove("show");
      toastBox.innerText = "";
    }, 3000);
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
      if (!res.ok) throw new Error("Не авторизован");
      return await res.json();
    } catch (e) {
      window.location.href = "/login.html";
    }
  }

  const user = await getCurrentUser();

  function toggleEdit() {
    const fields = [
      { id: "infoGender", type: "select" },
      { id: "infoCountry", type: "country" },
      { id: "infoCity", type: "city" },
      { id: "infoBirthdate", type: "date" },
      { id: "infoHeight" },
      { id: "infoAboutMe" }
    ];

    fields.forEach(({ id, type }) => {
      const el = document.getElementById(id);
      const value = el.textContent === "-" ? "" : el.textContent;

      if (type === "select") {
        el.innerHTML = `<select class="border rounded px-2 py-1 w-full">
                          <option value="">Не указан</option>
                          <option value="Мужской" ${value === "Мужской" ? "selected" : ""}>Мужской</option>
                          <option value="Женский" ${value === "Женский" ? "selected" : ""}>Женский</option>
                        </select>`;
      } else if (type === "date") {
        el.innerHTML = `<input type="date" class="border rounded px-2 py-1 w-full" value="${value}" />`;
        const birthInput = el.querySelector("input");
        birthInput?.addEventListener("change", () => {
          const age = calculateAge(birthInput.value);
          document.getElementById("infoAge").textContent = isNaN(age) ? "-" : `${age} лет`;
        });
      } else if (type === "country") {
        el.innerHTML = `<input type="text" id="countryInput" class="border rounded px-2 py-1 w-full" placeholder="Введите страну" value="${value}" />`;
      } else if (type === "city") {
        el.innerHTML = `<input type="text" id="cityInput" class="border rounded px-2 py-1 w-full" placeholder="Введите город" value="${value}" />`;
      } else {
        el.innerHTML = `<input type="text" class="border rounded px-2 py-1 w-full" value="${value}" />`;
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
        }).focus(() => {
          $(countryInput).autocomplete("search", "");
        });
      }

      if (cityInput) {
        $(cityInput).autocomplete({
          source: async (request, response) => {
            const country = countryInput?.value.trim();
            if (!country) return response([]);
            try {
const res = await fetch(
  `/api/search-cities?q=${encodeURIComponent(request.term)}&country=${encodeURIComponent(country)}`,
  {
    credentials: "include"
  }
);              const cities = await res.json();
              response(cities);
            } catch {
              response([]);
            }
          },
          minLength: 0,
          delay: 100
        }).focus(() => {
          $(cityInput).autocomplete("search", "");
        });
      }
    }, 200);
  }

  async function saveProfile() {
    const gender = document.querySelector("#infoGender select")?.value;
    if (!gender) return showToast("Пожалуйста, выберите пол");

    const payload = {
      user_id: user.user_id,
      user_gender: gender,
      user_country: document.querySelector("#countryInput")?.value || "",
      user_city: document.querySelector("#cityInput")?.value || "",
      user_age: document.querySelector("#infoBirthdate input")?.value || "",
      user_height: document.querySelector("#infoHeight input")?.value || "",
      user_about_me: document.querySelector("#infoAboutMe input, #infoAboutMe textarea")?.value || "",
      user_avatar: null
    };

    try {
      const res = await fetch("/profile", {
        method: "POST",
        credentials: "include",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify(payload)
      });

      if (res.ok) {
        showToast("Анкета заполнена");
        setTimeout(() => window.location.href = "/main_menu.html", 1000);
      } else {
        const data = await res.json();
        showToast("Ошибка: " + JSON.stringify(data));
      }
    } catch (err) {
      showToast("Ошибка при сохранении анкеты");
    }
  }

  // Активируем редактирование
  toggleEdit();

  // Кнопка "Сохранить"
  const saveButton = document.getElementById("saveProfileBtn");
  if (saveButton) {
    saveButton.addEventListener("click", saveProfile);
  }

  // Логика аватара
  fetch(`/profile`, {
    credentials: "include"
  })
    .then((res) => res.json())
    .then((profile) => {
      const avatarView = document.getElementById("avatarView");
      if (profile.user_avatar) {
        avatarView.innerHTML = `<img src="${profile.user_avatar}" alt="avatar" class="w-full h-full object-cover rounded-full" />`;
      }

      const avatarInput = document.createElement("input");
      avatarInput.type = "file";
      avatarInput.accept = "image/*";
      avatarInput.style.display = "none";
      document.body.appendChild(avatarInput);

      const avatarModal = document.getElementById("avatarModal");
      const modalAvatarImage = document.getElementById("modalAvatarImage");

      avatarView.addEventListener("click", () => {
        const img = avatarView.querySelector("img");
        modalAvatarImage.src = img?.src || "/static/default-avatar.png";
        avatarModal.classList.remove("hidden");
      });

      document.getElementById("closeAvatarModal").addEventListener("click", () => {
        avatarModal.classList.add("hidden");
      });

      document.getElementById("updateAvatarBtn").addEventListener("click", () => {
        avatarModal.classList.add("hidden");
        avatarInput.click();
      });

      document.getElementById("removeAvatarBtn").addEventListener("click", async () => {
        avatarModal.classList.add("hidden");
        await fetch(`/remove-avatar/${user.user_id}`, {
          method: "DELETE",
          credentials: "include"
        });
        location.reload();
      });

      avatarInput.addEventListener("change", async (e) => {
        const file = e.target.files[0];
        if (!file) return;
        const formData = new FormData();
        formData.append("user_id", user.user_id);
        formData.append("file", file);
        await fetch("/upload-avatar/", {
          method: "POST",
          credentials: "include",
          body: formData
        });
        location.reload();
      });
    });
});

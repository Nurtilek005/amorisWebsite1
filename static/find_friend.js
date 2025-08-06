// ✅ Файл: find_friend.js
console.log("✅ find_friend.js загружен");

let skip = 0;

async function loadProfile() {
  const ageFrom = document.getElementById("ageFrom")?.value || 18;
  const ageTo = document.getElementById("ageTo")?.value || 99;
  const country = document.getElementById("countryFilter")?.value || "";
  const city = document.getElementById("cityFilter")?.value || "";
  const gender = document.getElementById("genderFilter")?.value || "";

  // Скрыть старые элементы
  document.getElementById("profileCard")?.classList.add("hidden");
  document.getElementById("notFoundMessage")?.classList.add("hidden");

  try {
    const res = await fetch(`/find/next?skip=${skip}&age_from=${ageFrom}&age_to=${ageTo}&country=${country}&city=${city}&gender=${gender}`, {
      method: "GET",
      credentials: "include"
    });

    if (!res.ok) {
      if (res.status === 403) {
        alert("Вы не авторизованы");
      } else if (res.status === 404) {
        document.getElementById("notFoundMessage")?.classList.remove("hidden");
      } else {
        alert(`Ошибка загрузки данных: ${res.status}`);
      }
      return;
    }

    const data = await res.json();

    const avatarEl = document.getElementById("avatar");
    if (avatarEl) {
      avatarEl.onerror = () => avatarEl.src = "/static/default_avatar.png";
      if (data.avatar) {
  avatarEl.src = data.avatar.includes("/static/avatars/")
    ? data.avatar
    : `/static/avatars/${data.avatar}`;
} else {
  avatarEl.src = "/static/avatars/default_avatar.png";
}


    }

    document.getElementById("name").textContent = data.name || "Неизвестно";
    document.getElementById("age").textContent = `Возраст: ${data.age || "-"}`;
    document.getElementById("hobby").textContent = `Хобби: ${data.hobby || "-"}`;
    document.getElementById("city").textContent = `Город: ${data.city || "-"}`;
document.getElementById("country").textContent = `Страна: ${data.country || "-"}`;
    document.getElementById("gender").textContent = `Пол: ${data.gender || "-"}`;

    if (data.user_id) {
      document.getElementById("sendRequestBtn")?.setAttribute("data-user-id", data.user_id);
    }

    document.getElementById("profileCard")?.classList.remove("hidden");
  } catch (err) {
    console.error("Ошибка при загрузке анкеты:", err);
    alert("Произошла ошибка при загрузке профиля");
  }
}

async function sendRequest(userId) {
  try {
    const res = await fetch(`/find/send-request/${userId}`, {
      method: "POST",
      credentials: "include"
    });

    const data = await res.json();

    if (!res.ok) {
      alert(data.detail || "Произошла ошибка при отправке запроса");
      return;
    }

    alert(data.message || "Запрос отправлен");
  } catch (err) {
    alert("Ошибка: " + err.message);
  }
}

function toggleFilter() {
  const filterBlock = document.getElementById("filterBlock");
  const toggleBtn = document.getElementById("toggleFilterBtn");
  if (!filterBlock || !toggleBtn) return;

  if (filterBlock.style.display === "none") {
    filterBlock.style.display = "block";
    toggleBtn.innerText = "Свернуть фильтр ▲";
  } else {
    filterBlock.style.display = "none";
    toggleBtn.innerText = "Развернуть фильтр ▼";
  }
}

document.addEventListener("DOMContentLoaded", () => {
  console.log("✅ DOM полностью загружен");

  const countryInput = document.getElementById("countryFilter");
  const cityInput = document.getElementById("cityFilter");

  if (countryInput) {
    $(countryInput).autocomplete({
      source: async (request, response) => {
        try {
          const res = await fetch(`/api/search-countries?q=${encodeURIComponent(request.term)}`, {
            credentials: "include"
          });
          const data = await res.json();
          response(data);
        } catch (err) {
          console.error("Ошибка загрузки стран:", err);
          response([]);
        }
      },
      minLength: 0
    }).focus(() => $(countryInput).autocomplete("search", ""));
  }

  if (cityInput) {
    $(cityInput).autocomplete({
      source: async (request, response) => {
        try {
          const country = countryInput.value.trim();
          const res = await fetch(`/api/search-cities?q=${encodeURIComponent(request.term)}&country=${encodeURIComponent(country)}`, {
            credentials: "include"
          });
          const data = await res.json();
          response(data);
        } catch (err) {
          console.error("Ошибка загрузки городов:", err);
          response([]);
        }
      },
      minLength: 0
    }).focus(() => $(cityInput).autocomplete("search", ""));
  }

  document.getElementById("applyFilterBtn")?.addEventListener("click", () => {
    skip = 0;
    loadProfile();
  });

  document.getElementById("nextBtn")?.addEventListener("click", () => {
    skip += 1;
    loadProfile();
  });

  document.getElementById("sendRequestBtn")?.addEventListener("click", async (e) => {
    const targetUserId = e.target.getAttribute("data-user-id");
    if (!targetUserId) return;
    await sendRequest(targetUserId);
  });

  document.getElementById("toggleFilterBtn")?.addEventListener("click", toggleFilter);

  loadProfile();
});

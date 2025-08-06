document.addEventListener("DOMContentLoaded", async () => {
  const currentPage = window.location.pathname;
  console.log("🧭 Текущий путь:", currentPage);

  let userId = null;

  try {
    const res = await fetch("/whoami", {
      method: "GET",
      credentials: "include"
    });

    if (!res.ok) throw new Error("Пользователь не авторизован");

    const data = await res.json();
    userId = data.user_id;
  } catch (err) {
    console.warn("⛔ Не авторизован, переход на /login.html");
    window.location.href = "/login.html";
    return;
  }

  if (currentPage.startsWith("/profile") || currentPage === "/profile.html") {
    console.log("🟢 Находимся на странице профиля, проверка не требуется");
    return;
  }

  try {
    const res = await fetch(`/profile`, {
      credentials: "include"
    });
    console.log("📡 Ответ от /profile:", res.status, res.ok);

    if (res.status === 404 || !res.ok) {
      console.warn("🔁 Анкета не найдена, перенаправление на /profile.html");
      window.location.href = "/profile.html";
    }
  } catch (err) {
    console.error("❌ Ошибка при fetch профиля:", err);
    window.location.href = "/profile.html";
  }
});

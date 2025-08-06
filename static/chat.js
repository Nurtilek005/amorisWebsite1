document.addEventListener("DOMContentLoaded", async () => {
  const container = document.getElementById("chatList");

  let user = null;
  try {
    const res = await fetch("/whoami", { credentials: "include" });  // <-- исправлено
    if (!res.ok) throw new Error("Не авторизован");
    user = await res.json();
  } catch {
    container.innerHTML = "<p>Вы не вошли в систему</p>";
    return;
  }

  // Загружаем список диалогов
  try {
    const res = await fetch("/friends/dialogs", { credentials: "include" });  // <-- авторизация через cookie
    if (!res.ok) throw new Error("Ошибка запроса");

    const data = await res.json();

    if (data.length === 0) {
      container.innerHTML = "<p>Нет активных чатов</p>";
      return;
    }

    data.forEach(dialog => {
      const el = document.createElement("div");
      el.className = "bg-white p-4 shadow rounded-xl cursor-pointer hover:bg-gray-100 transition";
      el.innerText = `Чат с: ${dialog.friend_username}`;
      el.onclick = () => {
        window.location.href = `/chat_with.html?with=${dialog.friend_id}`;
      };
      container.appendChild(el);
    });
  } catch (err) {
    container.innerHTML = "<p>Ошибка загрузки чатов</p>";
    console.error(err);
  }
});

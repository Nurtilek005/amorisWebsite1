document.addEventListener("DOMContentLoaded", async () => {
  let user = null;

  // 🔐 Получаем текущего пользователя
  try {
    const res = await fetch("/whoami", { credentials: "include" });
    if (!res.ok) throw new Error("Не авторизован");
    user = await res.json();
  } catch (err) {
    return window.location.href = "/login.html";
  }

  const list = document.getElementById("notificationList");

  // 1. 🔔 Заявки от партнёров
  try {
    const res = await fetch(`/partner/requests/${user.user_id}`, {
      credentials: "include"
    });
    const data = await res.json();

    data.forEach((notif) => {
      const item = document.createElement("div");
      item.className = "bg-white p-4 rounded-xl shadow flex flex-col md:flex-row md:items-center md:justify-between";

      const message = document.createElement("p");
      message.innerText = notif.message;
      item.appendChild(message);

      if (notif.action_buttons) {
        const btnContainer = document.createElement("div");
        btnContainer.className = "mt-4 md:mt-0 flex gap-3";

        const acceptBtn = document.createElement("button");
        acceptBtn.innerText = "Принять";
        acceptBtn.className = "bg-green-500 text-white px-4 py-1 rounded";
        acceptBtn.onclick = () => handleAction(notif.id, "accept");

        const rejectBtn = document.createElement("button");
        rejectBtn.innerText = "Отклонить";
        rejectBtn.className = "bg-red-500 text-white px-4 py-1 rounded";
        rejectBtn.onclick = () => handleAction(notif.id, "reject");

        btnContainer.appendChild(acceptBtn);
        btnContainer.appendChild(rejectBtn);
        item.appendChild(btnContainer);
      }

      list.appendChild(item);
    });
  } catch (err) {
    console.error("Ошибка при загрузке заявок от партнёров:", err);
  }

  // 2. 📨 Новые сообщения от друзей
  try {
    const resMsg = await fetch(`/friends/unread-messages`, {
      credentials: "include"
    });
    const messages = await resMsg.json();

    messages.forEach((msg) => {
      const item = document.createElement("div");
      item.className = "bg-white p-4 rounded-xl shadow flex flex-col md:flex-row md:items-center md:justify-between";

      const text = document.createElement("p");
      text.innerText = `${msg.from_username} отправил(а) вам ${msg.count} сообщ.`;
      item.appendChild(text);

      const btn = document.createElement("button");
      btn.innerText = "Открыть чат";
      btn.className = "mt-3 md:mt-0 bg-blue-500 text-white px-4 py-1 rounded";
      btn.onclick = () => {
        window.location.href = `/chat.html?with=${msg.from_user_id}`;
      };

      item.appendChild(btn);
      list.appendChild(item);
    });
  } catch (err) {
    console.error("Ошибка при загрузке новых сообщений:", err);
  }

  // 3. 🧍 Запросы в друзья
  try {
    const res = await fetch("/notifications", {
      credentials: "include"
    });
    const data = await res.json();

    data.forEach((notif) => {
      const item = document.createElement("div");
      item.className = "bg-white p-4 rounded-xl shadow";

      const message = document.createElement("p");
      message.className = "text-sm";
      message.innerText = notif.message;
      item.appendChild(message);

      const buttons = document.createElement("div");
      buttons.className = "mt-2 flex gap-3";

      const acceptBtn = document.createElement("button");
      acceptBtn.innerText = "Принять";
      acceptBtn.className = "bg-green-500 text-white px-3 py-1 rounded";
      acceptBtn.onclick = () => respondFriendRequest(notif.sender_id, "accept");

      const rejectBtn = document.createElement("button");
      rejectBtn.innerText = "Отклонить";
      rejectBtn.className = "bg-red-500 text-white px-3 py-1 rounded";
      rejectBtn.onclick = () => respondFriendRequest(notif.sender_id, "reject");

      const profileBtn = document.createElement("a");
      profileBtn.href = `/profile`;
      profileBtn.className = "bg-blue-500 text-white px-3 py-1 rounded";
      profileBtn.innerText = "Профиль";

      buttons.appendChild(acceptBtn);
      buttons.appendChild(rejectBtn);
      buttons.appendChild(profileBtn);
      item.appendChild(buttons);

      list.appendChild(item);
    });
  } catch (err) {
    console.error("Ошибка при загрузке уведомлений о друзьях:", err);
  }
});

// 🟢 Партнёрство
async function handleAction(requestId, action) {
  try {
    const res = await fetch("/partner/request/act", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ request_id: requestId, action }),
      credentials: "include"
    });

    const data = await res.json();
    alert(data.detail);
    window.location.reload();
  } catch (err) {
    alert("Ошибка: " + err.message);
  }
}

// 🟢 Друзья
async function respondFriendRequest(senderId, action) {
  try {
    await fetch(`/friends/${action}/${senderId}`, {
      method: "POST",
      credentials: "include"
    });
    window.location.reload();
  } catch (err) {
    alert("Ошибка: " + err.message);
  }
}

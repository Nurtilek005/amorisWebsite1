document.addEventListener("DOMContentLoaded", async () => {
  const input = document.getElementById("searchInput");
  const resultsList = document.getElementById("results");
  const message = document.getElementById("message");

  let currentUser = null;
  try {
    const res = await fetch("/whoami", { credentials: "include" });
    if (!res.ok) throw new Error("Не авторизован");
    currentUser = await res.json();
  } catch {
    window.location.href = "/login.html";
    return;
  }

  input.addEventListener("input", async () => {
    const query = input.value.trim();
    resultsList.innerHTML = "";
    message.textContent = "";

    if (query.length < 2) return;

    try {
      const res = await fetch("/partner/search", {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query })
      });

      const users = await res.json();

      if (users.length === 0) {
        resultsList.innerHTML = "<li>Ничего не найдено</li>";
        return;
      }

      users.forEach(user => {
        const li = document.createElement("li");
        li.textContent = user.username;
        li.onclick = () => addPartner(user.username);
        resultsList.appendChild(li);
      });
    } catch (err) {
      message.textContent = "Ошибка поиска";
    }
  });

  async function addPartner(username) {
    try {
      const res = await fetch("/partner/add", {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          user_id: currentUser.user_id,
          partner_username: username
        })
      });

      const data = await res.json();
      if (res.ok) {
        message.textContent = data.detail;
        resultsList.innerHTML = "";
        input.value = "";
      } else {
        message.textContent = data.detail || "Ошибка добавления";
      }
    } catch (err) {
      message.textContent = "Ошибка при запросе";
    }
  }
});

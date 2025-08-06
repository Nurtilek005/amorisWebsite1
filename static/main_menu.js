document.addEventListener("DOMContentLoaded", async () => {
  try {
    const res = await fetch("/whoami", {
      method: "GET",
      credentials: "include"
    });

    if (!res.ok) throw new Error("Не авторизован");
    const user = await res.json(); // ← если нужно, можешь использовать user дальше

    const addFriendBtn = document.querySelector("#addFriend .btn-main");
    if (addFriendBtn) {
      addFriendBtn.addEventListener("click", () => {
        window.location.href = "/add_friend.html";
      });
    }

    const findFriendBtn = document.querySelector("#findFriend .btn-main");
    if (findFriendBtn) {
      findFriendBtn.addEventListener("click", () => {
        window.location.href = "/reels.html";
      });
    }
  } catch {
    window.location.href = "/login.html"; // если токен невалиден — перенаправляем
  }
});

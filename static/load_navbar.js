document.addEventListener("DOMContentLoaded", () => {
  const container = document.getElementById("navbar-placeholder");

  fetch("/navbar.html", { credentials: "include" })
  .then((res) => {
    if (!res.ok) throw new Error("Не удалось загрузить navbar");
    return res.text();
  })

    .then((html) => {
      container.innerHTML = html;

      // === Подсветка активного пункта меню ===
      const currentPath = window.location.pathname;
      const links = container.querySelectorAll("a[href]");

      links.forEach(link => {
        if (link.getAttribute("href") === currentPath) {
          link.classList.add("active");
        }
      });

      // === Получение текущего пользователя ===
      fetch("/whoami", { credentials: "include" })
        .then((res) => {
          if (!res.ok) throw new Error("Не авторизован");
          return res.json();
        })
        .then((user) => {
          const navAvatar = document.getElementById("navAvatar");
          const mobileNavAvatar = document.getElementById("mobileNavAvatar");
          const navUsername = document.getElementById("navUsername");
          const mobileNavUsername = document.getElementById("mobileNavUsername");

          if (navUsername) navUsername.textContent = user.username;
          if (mobileNavUsername) mobileNavUsername.textContent = user.username;

          const setAvatars = (url) => {
            if (navAvatar) navAvatar.src = url;
            if (mobileNavAvatar) mobileNavAvatar.src = url;
          };

          fetch(`/profile`, { credentials: "include" })
            .then(res => res.json())
            .then(profile => {
              const avatarUrl = profile.user_avatar || "/static/default_avatar.png";
              setAvatars(avatarUrl);
            })
            .catch(() => setAvatars("/static/default_avatar.png"));

          // Подключаем проверку уведомлений
          checkNotifications(user.user_id);
          setInterval(() => checkNotifications(user.user_id), 15000);
        })
        .catch(() => {
          // Не авторизован — не отображаем уведомления и прочее
        });

      // === Обработчик нажатия на гамбургер ===
      const toggle = document.getElementById("menuToggle");
      const mobileMenu = document.getElementById("mobileMenu");

      if (toggle && mobileMenu) {
        toggle.addEventListener("click", () => {
          mobileMenu.classList.toggle("translate-x-full");
        });
      }

    })
    .catch((err) => {
      console.error("❌ Ошибка загрузки navbar:", err);
    });

  // === Уведомления о партнёрстве ===
  function checkNotifications(userId) {
    fetch(`/partner/requests/${userId}`, { credentials: "include" })
      .then((res) => res.json())
      .then((data) => {
        const navNotifLink = document.getElementById("notifLink");
        if (!navNotifLink) return;

        let badge = navNotifLink.querySelector(".notification-badge");

        if (data.length > 0) {
          if (!badge) {
            badge = document.createElement("span");
            badge.className =
              "notification-badge absolute -top-2 -right-3 px-2 py-1 text-xs font-bold text-white bg-green-500 rounded-full";
            badge.textContent = data.length;
            navNotifLink.classList.add("relative");
            navNotifLink.appendChild(badge);
          } else {
            badge.textContent = data.length;
            badge.classList.remove("hidden");
          }
        } else {
          if (badge) badge.classList.add("hidden");
        }
      })
      .catch((err) => console.error("❌ Ошибка при проверке уведомлений:", err));
  }
});

// login.js

document.addEventListener("DOMContentLoaded", () => {
  const toastBox = document.getElementById("toast");

  function showToast(message) {
    toastBox.innerText = message;
    toastBox.classList.add("toast", "show");
    setTimeout(() => {
      toastBox.classList.remove("show");
      toastBox.innerText = "";
    }, 3000);
  }

  function animateStepTransition(hideEl, showEl) {
    hideEl.classList.add("fade-out");
    setTimeout(() => {
      hideEl.classList.add("hidden");
      showEl.classList.remove("hidden");
      showEl.classList.add("fade-in");
      setTimeout(() => {
        hideEl.classList.remove("fade-out");
        showEl.classList.remove("fade-in");
      }, 500);
    }, 300);
  }

  // ===== РЕГИСТРАЦИЯ =====
  let regData = {};

  document.getElementById("nextStep").addEventListener("click", async () => {
    const firstName = document.getElementById("regName").value.trim();
    const surname = document.getElementById("regSurname").value.trim();
    const username = document.getElementById("regUsername").value.trim();
    const password = document.getElementById("regPassword").value;
    const usernameRegex = /^[a-zA-Z0-9]+$/;
    const passwordRegex = /^[a-zA-Z0-9]+$/;

    if (!usernameRegex.test(username)) {
      return showToast("Имя пользователя должно содержать только латинские буквы и цифры");
    }

    if (password.length < 8) {
        return showToast("Пароль должен содержать минимум 8 символов");
      }

    if (!passwordRegex.test(password)) {
      return showToast("Пароль может содержать только латинские буквы и/или цифры без символов");
    }


    if (!firstName || !surname || !username) return showToast("Заполните все поля");

    if (document.getElementById("regPassword") && !password) {
  return showToast("Пароль обязателен");
}


    try {
      const res = await fetch("/check-user", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ username }),
  credentials: "include" // ← добавляем
});


      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail);
      }

      regData = { first_name: firstName, surname, username, password, login_provider: "local" };
      animateStepTransition(document.getElementById("step1"), document.getElementById("step2"));
    } catch (err) {
      showToast(err.message);
    }
  });

  document.getElementById("sendCodeBtn").addEventListener("click", async () => {
    const email = document.getElementById("regEmail").value.trim();
    if (!email) return showToast("Введите email");

    try {
      const checkRes = await fetch("/check-email", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ email }),
  credentials: "include"  // ← добавлено
});

      if (!checkRes.ok) {
        const err = await checkRes.json();
        throw new Error(err.detail);
      }

      const res = await fetch("/send-code", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ email }),
  credentials: "include" // ← добавлено
});

      const data = await res.json();
      if (!res.ok) throw new Error(data.detail);
      showToast("Код отправлен на почту");
    } catch (err) {
      showToast(err.message);
    }
  });

  document.getElementById("verifyBtn").addEventListener("click", async () => {
    const email = document.getElementById("regEmail").value.trim();
    const code = document.getElementById("emailCode").value.trim();

    if (!email || !code) return showToast("Введите email и код");

    try {
      const res = await fetch("/confirm/verify", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ email, code }),
  credentials: "include"
});

      const data = await res.json();
      if (!res.ok || data.detail !== "Почта подтверждена") throw new Error(data.detail);
      regData.email = email;
      regData.code = code;
      regData.login_provider = "local";
      document.getElementById("finalSubmit").disabled = false;
      showToast("Код подтверждён");
    } catch (err) {
      showToast(err.message);
    }
  });

  document.getElementById("finalSubmit").addEventListener("click", async () => {
    try {
      const res = await fetch("/register", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(regData),
  credentials: "include"
});

      const data = await res.json();
      if (!res.ok) throw new Error(data.detail);
      console.log("Ответ от сервера:", data);
      showToast("Регистрация успешна");
      setTimeout(() => window.location.href = "/complete_profile.html", 1000);
    } catch (err) {
      showToast(err.message);
    }
  });

  // ===== ВХОД =====
  document.getElementById("loginBtn").addEventListener("click", async () => {
    const login = document.getElementById("loginInput").value.trim();
    const password = document.getElementById("loginPassword").value;
    if (!login || !password) return showToast("Введите логин и пароль");

    try {
      const res = await fetch("/login", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ login, password, login_provider: "local" }),
  credentials: "include"
});

      const data = await res.json();
      if (!res.ok) throw new Error(data.detail);
      console.log("Ответ от сервера:", data);
      showToast("Вход выполнен");
      setTimeout(() => window.location.href = "/main_menu.html", 1000);

    } catch (err) {
      showToast(err.message);
    }
  });

  // ===== ВОССТАНОВЛЕНИЕ ПАРОЛЯ =====
  document.getElementById("forgotPasswordLink").addEventListener("click", () => {
    document.getElementById("loginStep1").classList.add("hidden");
    document.getElementById("forgotStep").classList.remove("hidden");
  });

  document.getElementById("sendResetCodeBtn").addEventListener("click", async () => {
    const email = document.getElementById("resetEmail").value.trim();
    if (!email) return showToast("Введите email");

    try {
      const res = await fetch("/forgot-password", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ email }),
  credentials: "include"
});

      const data = await res.json();
      if (!res.ok) throw new Error(data.detail);
      showToast("Код отправлен на почту");
    } catch (err) {
      showToast(err.message);
    }
  });

  document.getElementById("verifyResetBtn").addEventListener("click", async () => {
    const email = document.getElementById("resetEmail").value.trim();
    const code = document.getElementById("resetCode").value.trim();
    if (!email || !code) return showToast("Введите email и код");

    try {
      const res = await fetch("/confirm/verify", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ email, code }),
  credentials: "include"
});

      const data = await res.json();
      if (!res.ok || data.detail !== "Почта подтверждена") throw new Error(data.detail);
      document.getElementById("newPassword").classList.remove("hidden");
      document.getElementById("confirmNewPasswordBtn").classList.remove("hidden");
      showToast("Код подтверждён");
    } catch (err) {
      showToast(err.message);
    }
  });

  document.getElementById("confirmNewPasswordBtn").addEventListener("click", async () => {
    const email = document.getElementById("resetEmail").value.trim();
    const newPassword = document.getElementById("newPassword").value;
    const passwordRegex = /^[a-zA-Z0-9]+$/;
    if (newPassword.length < 8) {
        return showToast("Пароль должен содержать минимум 8 символов");
      }
    if (!passwordRegex.test(newPassword)) {
      return showToast("Пароль может содержать только латинские буквы и/или цифры без символов");
    }

    if (!newPassword) return showToast("Введите новый пароль");

    try {
      const res = await fetch("/reset-password", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ email, new_password: newPassword }),
  credentials: "include"
});

      const data = await res.json();
      if (!res.ok) throw new Error(data.detail);
      showToast("Пароль обновлён");
      setTimeout(() => window.location.reload(), 1500);
    } catch (err) {
      showToast(err.message);
    }

  });
  // ===== ВХОД (Enter по логину или паролю) → "Войти"
  document.getElementById("loginInput").addEventListener("keydown", e => {
    if (e.key === "Enter") {
      e.preventDefault();
      document.getElementById("loginPassword").focus();
    }
  });
  document.getElementById("loginPassword").addEventListener("keydown", e => {
    if (e.key === "Enter") {
      e.preventDefault();
      document.getElementById("loginBtn").click();
    }
  });

  // ===== РЕГИСТРАЦИЯ ШАГ 1 (Enter по каждому полю → фокус дальше → в конце → "Далее")
  document.getElementById("regName").addEventListener("keydown", e => {
    if (e.key === "Enter") {
      e.preventDefault();
      document.getElementById("regSurname").focus();
    }
  });
  document.getElementById("regSurname").addEventListener("keydown", e => {
    if (e.key === "Enter") {
      e.preventDefault();
      document.getElementById("regUsername").focus();
    }
  });
  document.getElementById("regUsername").addEventListener("keydown", e => {
    if (e.key === "Enter") {
      e.preventDefault();
      document.getElementById("regPassword").focus();
    }
  });
  document.getElementById("regPassword").addEventListener("keydown", e => {
    if (e.key === "Enter") {
      e.preventDefault();
      document.getElementById("nextStep").click();
    }
  });

  // ===== РЕГИСТРАЦИЯ ШАГ 2 (Enter по email → код → "Подтвердить" → "Завершить регистрацию")
  document.getElementById("regEmail").addEventListener("keydown", e => {
    if (e.key === "Enter") {
      e.preventDefault();
      document.getElementById("sendCodeBtn").click();
      setTimeout(() => {
        document.getElementById("emailCode").focus();
      }, 300); // пауза для UX
    }
  });

  document.getElementById("emailCode").addEventListener("keydown", e => {
    if (e.key === "Enter") {
      e.preventDefault();
      const finalBtn = document.getElementById("finalSubmit");
      if (!finalBtn.disabled) {
        finalBtn.click();
      } else {
        document.getElementById("verifyBtn").click();
      }
    }
  });

});

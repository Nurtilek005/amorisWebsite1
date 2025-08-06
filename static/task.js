document.addEventListener("DOMContentLoaded", async () => {
  let user = null;

  try {
    const res = await fetch("/whoami", { credentials: "include" });
    if (!res.ok) throw new Error("Не авторизован");
    user = await res.json();
  } catch {
    return window.location.href = "/login.html";
  }

  const taskList = document.getElementById("taskList");
  const taskItems = document.getElementById("taskItems");
  const btnForBoth = document.getElementById("btnForBoth");
  const btnPersonal = document.getElementById("btnPersonal");
  const toastBox = document.getElementById("toast");

  let partnerGender = null;
  let fullTaskList = [];
  let currentPage = 1;
  const tasksPerPage = 5;

  const tasksForMale = [...];
  const tasksForFemale = [...];
  const sharedTasks = [...];

  function showToast(message) {
    toastBox.textContent = message;
    toastBox.classList.add("show");
    setTimeout(() => toastBox.classList.remove("show"), 3000);
  }

  function renderTask(task, container) {
    const li = document.createElement("li");
    li.className = "bg-gray-100 p-4 rounded shadow-sm";

    const content = document.createElement("p");
    content.textContent = task.content;
    content.className = "text-sm";

    const meta = document.createElement("p");
    meta.className = "text-xs text-gray-500 mt-1";
    meta.textContent = `Тип: ${task.type === "shared" ? "Общее" : "Персональное"}`;

    li.appendChild(content);
    li.appendChild(meta);

    if (task.status !== "done") {
      const button = document.createElement("button");
      button.textContent = "Выполнено";
      button.className = "mt-2 bg-green-500 hover:bg-green-600 text-white px-3 py-1 rounded text-xs";
      button.onclick = () => updateTaskStatus(task.id);
      li.appendChild(button);
    }

    container.appendChild(li);
  }

  async function updateTaskStatus(taskId) {
    const res = await fetch("/tasks/status", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ task_id: taskId }),
      credentials: "include"
    });
    const data = await res.json();
    showToast(data.detail);
    fetchTasks();
  }

  async function fetchPartnerGender() {
    const res = await fetch(`/profile`, { credentials: "include" });
    const data = await res.json();
    partnerGender = data.user_gender;
  }

  async function fetchTasks() {
    const res = await fetch("/tasks", { credentials: "include" });
    const data = await res.json();

    const allTasks = [...data.personal_tasks, ...data.shared_tasks];
    allTasks.sort((a, b) => {
      if (a.status === "done" && b.status !== "done") return 1;
      if (a.status !== "done" && b.status === "done") return -1;
      return new Date(b.created_at) - new Date(a.created_at);
    });

    fullTaskList = allTasks;

    taskItems.innerHTML = "";
    if (allTasks.length === 0) {
      taskItems.innerHTML = '<li class="text-gray-500 italic">Заданий пока нет</li>';
      taskList.classList.add("hidden");
      return;
    }

    taskList.classList.remove("hidden");
    allTasks.slice(0, 3).forEach(task => renderTask(task, taskItems));

    const showMoreBtn = document.createElement("button");
    showMoreBtn.textContent = "Показать ещё";
    showMoreBtn.className = "mt-4 w-full bg-pink-400 hover:bg-pink-500 text-white py-2 rounded-full";
    showMoreBtn.onclick = () => {
      document.getElementById("taskModal").classList.remove("hidden");
      renderPaginatedTasks();
    };
    taskItems.appendChild(showMoreBtn);
  }

  function filteredTasks() {
    const statusFilter = document.getElementById("filterStatus").value;
    const typeFilter = document.getElementById("filterType").value;

    return fullTaskList.filter(task => {
      const statusMatch = statusFilter === "all" || (statusFilter === "done" ? task.status === "done" : task.status !== "done");
      const typeMatch = typeFilter === "all" || task.type === typeFilter;
      return statusMatch && typeMatch;
    });
  }

  function renderPaginatedTasks() {
    const list = document.getElementById("modalTaskList");
    list.innerHTML = "";

    const tasks = filteredTasks();
    const maxPage = Math.ceil(tasks.length / tasksPerPage);
    const start = (currentPage - 1) * tasksPerPage;
    const end = start + tasksPerPage;

    tasks.slice(start, end).forEach(task => renderTask(task, list));
    document.getElementById("pageInfo").textContent = `Страница ${currentPage} из ${maxPage}`;
  }

  document.getElementById("filterStatus")?.addEventListener("change", () => {
    currentPage = 1;
    renderPaginatedTasks();
  });
  document.getElementById("filterType")?.addEventListener("change", () => {
    currentPage = 1;
    renderPaginatedTasks();
  });
  document.getElementById("prevPage")?.addEventListener("click", () => {
    if (currentPage > 1) {
      currentPage--;
      renderPaginatedTasks();
    }
  });
  document.getElementById("nextPage")?.addEventListener("click", () => {
    const maxPage = Math.ceil(filteredTasks().length / tasksPerPage);
    if (currentPage < maxPage) {
      currentPage++;
      renderPaginatedTasks();
    }
  });

  async function sendRandomTask() {
    await fetchPartnerGender();
    const statusRes = await fetch(`/partner/status`, { credentials: "include" });
    const statusData = await statusRes.json();
    const partnerId = statusData.partner_id;

    let selected;
    if (partnerGender === "Мужской") {
      selected = tasksForMale[Math.floor(Math.random() * tasksForMale.length)];
    } else if (partnerGender === "Женский") {
      selected = tasksForFemale[Math.floor(Math.random() * tasksForFemale.length)];
    } else {
      showToast("Пол партнёра не определён");
      return;
    }

    const payload = {
      receiver_id: partnerId,
      type: "personal",
      content: selected
    };

    const res = await fetch("/tasks/send", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      credentials: "include"
    });

    const result = await res.json();
    showToast(result.detail);
    fetchTasks();
  }

  async function sendTask(type) {
    const statusRes = await fetch(`/partner/status/${user.user_id}`, { credentials: "include" });
    const statusData = await statusRes.json();
    const partnerId = statusData.partner_id;

    let content = "";
    if (type === "personal") {
      return sendRandomTask();
    } else if (type === "shared") {
      content = sharedTasks[Math.floor(Math.random() * sharedTasks.length)];
    }

    const payload = {
      sender_id: user.user_id,
      receiver_id: partnerId,
      content,
      type
    };

    const res = await fetch("/tasks/send", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      credentials: "include"
    });

    const result = await res.json();
    showToast(result.detail);
    fetchTasks();
  }

  btnPersonal?.addEventListener("click", () => sendTask("personal"));
  btnForBoth?.addEventListener("click", () => sendTask("shared"));

  fetchTasks();
  setInterval(fetchTasks, 15000);
});

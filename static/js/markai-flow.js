document.addEventListener("DOMContentLoaded", () => {
  const choices = document.querySelectorAll("[data-product-choice]");
  const category = document.getElementById("product-category");
  const channel = document.getElementById("campaign-channel");

  choices.forEach((choice) => {
    choice.addEventListener("click", () => {
      choices.forEach((item) => {
        const selected = item === choice;
        item.classList.toggle("selected", selected);
        item.setAttribute("aria-pressed", String(selected));
      });
      if (category) category.value = choice.dataset.productChoice;
      if (channel && choice.dataset.defaultChannel) channel.value = choice.dataset.defaultChannel;
    });
  });

  document.querySelectorAll("[data-open-about], [data-open-login]").forEach((link) => {
    link.addEventListener("click", (event) => {
      const dialog = document.querySelector(link.getAttribute("href"));
      if (!dialog || typeof dialog.showModal !== "function") return;
      event.preventDefault();
      dialog.showModal();
    });
  });

  document.querySelectorAll(".site-dialog").forEach((dialog) => {
    dialog.addEventListener("click", (event) => {
      if (event.target === dialog) dialog.close();
    });
  });

  const mybotPanel = document.getElementById("mybot-panel");
  const mybotToggle = document.querySelector("[data-mybot-toggle]");
  const setMybotOpen = (open) => {
    if (!mybotPanel || !mybotToggle) return;
    mybotPanel.hidden = !open;
    mybotToggle.setAttribute("aria-expanded", String(open));
    if (open) {
      const history = document.querySelector("[data-mybot-messages]");
      if (history) history.scrollTop = history.scrollHeight;
      document.getElementById("mybot-question")?.focus();
    }
  };
  mybotToggle?.addEventListener("click", () => setMybotOpen(mybotPanel.hidden));
  document.querySelector("[data-mybot-close]")?.addEventListener("click", () => setMybotOpen(false));
  document.querySelectorAll("[data-mybot-prompt]").forEach((button) => {
    button.addEventListener("click", () => {
      const input = document.getElementById("mybot-question");
      if (!input) return;
      input.value = button.dataset.mybotPrompt;
      input.focus();
    });
  });
  document.querySelector("[data-mybot-form]")?.addEventListener("submit", async (event) => {
    const form = event.currentTarget;
    const input = form.querySelector('textarea[name="message"]');
    const submit = form.querySelector("button[type='submit'], button:not([type])");
    const history = document.querySelector("[data-mybot-messages]");
    if (!input || !history || !input.value.trim()) return;
    event.preventDefault();
    const message = input.value.trim();
    const userBubble = document.createElement("article");
    userBubble.className = "mybot-message user";
    userBubble.innerHTML = "<span>You</span><p></p>";
    userBubble.querySelector("p").textContent = message;
    history.append(userBubble);
    const pending = document.createElement("article");
    pending.className = "mybot-message";
    pending.innerHTML = "<span>Mybot</span><p>Thinking through it…</p>";
    history.append(pending);
    history.scrollTop = history.scrollHeight;
    if (submit) submit.disabled = true;
    try {
      const response = await fetch(form.action, {
        method: "POST",
        body: new FormData(form),
        headers: { "X-Requested-With": "XMLHttpRequest", "Accept": "application/json" },
      });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(payload.error || `Mybot couldn't respond (${response.status}). Reload and try again.`);
      const bubble = document.createElement("article");
      bubble.className = "mybot-message";
      bubble.innerHTML = "<span></span><p></p>";
      bubble.querySelector("span").textContent = `Mybot · ${payload.model}`;
      bubble.querySelector("p").textContent = payload.assistant;
      pending.replaceWith(bubble);
      input.value = "";
    } catch (error) {
      pending.querySelector("p").textContent = error.message || "Mybot couldn't respond. Please try again.";
      pending.classList.add("error");
    } finally {
      if (submit) submit.disabled = false;
      history.scrollTop = history.scrollHeight;
    }
  });
  if (window.location.hash === "#mybot-panel") setMybotOpen(true);
});

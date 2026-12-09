const form = document.querySelector("#receipt-form");

const zone = form.elements.purchase_timezone;
const browserZone = Intl.DateTimeFormat().resolvedOptions().timeZone;
if (Array.from(zone.options).some((option) => option.value === browserZone))
  zone.value = browserZone;

function showError(name, message) {
  const hint = document.getElementById("error-" + name);
  if (hint) {
    hint.textContent = message;
    form.elements[name].setAttribute("aria-invalid", String(Boolean(message)));
  } else {
    document.getElementById("form-error").textContent = message;
  }
}

form.addEventListener(
  "invalid",
  (event) => showError(event.target.name, event.target.validationMessage),
  true,
);

form.addEventListener("input", (event) => showError(event.target.name, ""));

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = form.querySelector('button[type="submit"]');
  if (button.disabled) return;

  for (const hint of form.querySelectorAll('.error[id^="error-"]')) {
    showError(hint.id.slice(6), "");
  }
  showError("form", "");
  
  button.disabled = true;
  
  try {
    const response = await fetch(form.action, {
      method: "POST",
      body: new FormData(form),
      headers: { Accept: "application/json" },
    });
    if (response.redirected) {
      location.assign(response.url);
      return;
    }
    if (response.status === 403) {
      showError("form", "Обновите страницу и повторите отправку.");
      return;
    }

    const data = await response.json();
    if (!response.ok) {
      for (const [name, message] of Object.entries(data.errors)) {
        showError(name, message);
      }
      form.querySelector('[aria-invalid="true"]')?.focus();
      return;
    }
    
    document.getElementById("entry").hidden = true;
    const success = document.getElementById("success");
    success.hidden = false;
    success.focus();
  } catch {
    showError(
      "form",
      "Не удалось получить ответ сервера. Проверьте соединение и историю чеков.",
    );
  } finally {
    button.disabled = false;
  }
});

/** v28.75.0 (этап 16): повторное подтверждение опасных действий.
 *  Сервер отвечает 428 на опасное действие без свежего подтверждения этой сессии; панель показывает окно,
 *  принимает код двухфакторной защиты (или пароль, если 2FA выключена), подтверждает и повторяет запрос.
 *  Подтверждение действует 10 минут и только в этой сессии (services/backend/app/admin_stepup.py). */
import {t} from "./i18n";

type Call = (path: string, opts?: RequestInit) => Promise<any>;

let pending: Promise<boolean> | null = null;

function dialog(method: "totp" | "password", submit: (value: string) => Promise<string | null>): Promise<boolean> {
  return new Promise(resolve => {
    const box = document.createElement("dialog");
    box.className = "stepup-dialog";
    box.setAttribute("aria-labelledby", "stepup-title");
    box.setAttribute("aria-describedby", "stepup-description");
    const totp = method === "totp";
    box.innerHTML = `<form method="dialog" class="card">
      <h3 id="stepup-title">${t("Подтвердите действие")}</h3>
      <p id="stepup-description" class="muted">${t("Это действие меняет серверы, деньги, доступы или данные.")}
        ${t(totp ? "Введите код из приложения двухфакторной защиты." : "Введите пароль своей учётной записи.")}
        ${t("Подтверждение действует 10 минут в этой сессии.")}</p>
      <label>${t(totp ? "Код" : "Пароль")}<input name="value" ${totp ? 'inputmode="numeric" autocomplete="one-time-code" pattern="[0-9 ]{6,8}" maxlength="8"' : 'type="password" autocomplete="current-password"'} required></label>
      <p class="error" role="alert" hidden></p>
      <div class="toolbar"><span class="muted" role="status"></span><button type="submit" class="primary">${t("Подтвердить")}</button><button type="button" data-cancel>${t("Отмена")}</button></div>
    </form>`;
    const form = box.querySelector("form") as HTMLFormElement;
    const input = box.querySelector("input") as HTMLInputElement;
    const confirm = form.querySelector<HTMLButtonElement>('button[type="submit"]')!;
    const status = form.querySelector<HTMLSpanElement>('[role="status"]')!;
    const error = box.querySelector(".error") as HTMLParagraphElement;
    const close = (ok: boolean) => { box.close(); box.remove(); resolve(ok); };
    (box.querySelector("[data-cancel]") as HTMLButtonElement).onclick = () => close(false);
    box.addEventListener("cancel", () => close(false));
    box.addEventListener("keydown", event => {
      if (event.key !== "Escape") return;
      event.preventDefault();
      close(false);
    });
    let submitting = false;
    form.onsubmit = async event => {
      event.preventDefault();
      if (submitting) return;
      submitting = true;
      confirm.setAttribute("aria-disabled", "true");
      input.readOnly = true;
      error.hidden = true;
      status.textContent = t("Проверяем подтверждение…");
      const failure = await submit(totp ? input.value.replace(/\s+/g, "") : input.value);
      if (!box.open) return; // Cancelled while the request was in flight.
      if (!failure) return close(true);
      status.textContent = "";
      submitting = false;
      confirm.removeAttribute("aria-disabled");
      input.readOnly = false;
      error.textContent = t(failure);
      error.hidden = false;
      input.value = "";
      input.focus();
    };
    document.body.appendChild(box);
    box.showModal();
    input.focus();
  });
}

/** Ask once even when several requests need it at the same time. */
export function stepUp(request: Call): Promise<boolean> {
  if (pending) return pending;
  pending = (async () => {
    try {
      const state = await request("/api/admin/security/step-up");
      if (state?.fresh) return true;
      return await dialog(state?.method === "totp" ? "totp" : "password", async value => {
        try {
          await request("/api/admin/security/step-up", {method: "POST",
            body: JSON.stringify(state?.method === "totp" ? {code: value} : {password: value})});
          return null;
        } catch (e: any) {
          return e?.message || "Действие не подтверждено";
        }
      });
    } finally {
      pending = null;
    }
  })();
  return pending;
}

export const isStepUp = (status: number, message: string) => status === 428 && message.startsWith("STEP_UP_REQUIRED");

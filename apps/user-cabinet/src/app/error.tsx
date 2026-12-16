"use client";
import {useEffect, useRef, useState} from "react";
import {detectLang, translate, type Lang} from "../i18n";

/** Recovery screen shared by the cabinet and Telegram Mini App. */
export default function CabinetError({error, reset}: {error: Error & {digest?: string}; reset: () => void}) {
  const [language, setLanguage] = useState<Lang | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const lang = language ?? "ru";

  useEffect(() => {
    setLanguage(detectLang());
  }, []);
  useEffect(() => {
    if (language) heading.current?.focus();
  }, [language]);
  useEffect(() => {
    console.error("cabinet render failed", error);
  }, [error]);

  return (
    <main className="boot" lang={lang} aria-labelledby="cabinet-error-heading">
      <div className="boot-body">
        <div className="form-card">
          <h1 id="cabinet-error-heading" ref={heading} tabIndex={-1}>{translate(lang, "Кабинет не открылся")}</h1>
          <p className="muted">{translate(lang, "Попробуйте открыть экран ещё раз. Если ошибка повторится, перезагрузите кабинет.")}</p>
          <div className="btn-row">
            <button type="button" className="btn-primary" onClick={reset}>{translate(lang, "Попробовать снова")}</button>
            <button type="button" className="btn-ghost" onClick={() => window.location.reload()}>{translate(lang, "Перезагрузить кабинет")}</button>
          </div>
        </div>
      </div>
    </main>
  );
}

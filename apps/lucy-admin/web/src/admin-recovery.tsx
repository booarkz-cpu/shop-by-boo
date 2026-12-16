"use client";
import {useEffect, useId, useRef, useState} from "react";
import {detectLang, translate, type Lang} from "./i18n";

type RecoveryProps = {
  retry: () => void;
  scope?: "panel" | "section";
  language?: Lang;
};

export function AdminRecovery({retry, scope = "panel", language}: RecoveryProps) {
  const [detectedLang, setDetectedLang] = useState<Lang | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const titleId = useId();
  const isSection = scope === "section";
  const lang = language ?? detectedLang ?? "ru";
  const readyToFocus = language !== undefined || detectedLang !== null;

  useEffect(() => {
    if (language === undefined) setDetectedLang(detectLang());
  }, [language]);
  useEffect(() => {
    if (readyToFocus) heading.current?.focus();
  }, [readyToFocus]);

  const Heading = isSection ? "h2" : "h1";
  const title = isSection ? "Раздел не удалось открыть" : "Панель не открылась";
  const content = (
    <>
      <Heading id={titleId} ref={heading} tabIndex={-1}>{translate(lang, title)}</Heading>
      <p className="muted">{translate(lang, "Попробуйте открыть раздел ещё раз. Если ошибка повторится, перезагрузите панель.")}</p>
      <div className="btn-row">
        <button type="button" className="primary" onClick={retry}>{translate(lang, "Попробовать снова")}</button>
        <button type="button" className="btn-ghost" onClick={() => window.location.reload()}>{translate(lang, "Перезагрузить панель")}</button>
      </div>
    </>
  );
  if (isSection) {
    return <section className="card" lang={lang} aria-labelledby={titleId}>{content}</section>;
  }
  return (
    <main className="loading-screen" lang={lang} aria-labelledby={titleId}>
      <div className="card" style={{maxWidth: 720, width: "calc(100% - 32px)"}}>{content}</div>
    </main>
  );
}

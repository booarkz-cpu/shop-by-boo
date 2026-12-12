import {translate, type Lang} from "./i18n";

export function durationLabel(days: number, lang: Lang): string {
  return new Intl.NumberFormat(lang, {style: "unit", unit: "day", unitDisplay: "long"}).format(days);
}

export function deviceLimitLabel(limit: number | null | undefined, lang: Lang): string {
  if (limit == null) return translate(lang, "Лимит устройств по настройке сервиса");
  const plural = new Intl.PluralRules(lang).select(limit);
  const unit = plural === "one" ? "устройство" : plural === "few" ? "устройства" : "устройств";
  return `${limit} ${translate(lang, unit)}`;
}

export function subscriptionLimitsLabel(state: {traffic_gb?: number | null; devices?: number | null}, lang: Lang): string {
  const traffic = state.traffic_gb == null
    ? translate(lang, "Безлимитный трафик")
    : `${state.traffic_gb} ${translate(lang, "ГБ трафика")}`;
  return `${traffic} · ${deviceLimitLabel(state.devices, lang)}`;
}

import {serverDate} from "./dates";
import {useLang} from "./i18n";

type Timestamp = string | number | Date | null | undefined;

// The API supplies UTC instants. Keep the device time zone and use the cabinet language.
export function useServerDates() {
  const {lang} = useLang();
  function format(value: Timestamp, part: "day" | "time" | "both") {
    const date = serverDate(value);
    if (!Number.isFinite(date.getTime())) return "—";
    if (part === "day") return date.toLocaleDateString(lang);
    if (part === "time") return date.toLocaleTimeString(lang);
    return date.toLocaleString(lang);
  }
  return {
    day: (value: Timestamp) => format(value, "day"),
    time: (value: Timestamp) => format(value, "time"),
    dateTime: (value: Timestamp) => format(value, "both"),
  };
}

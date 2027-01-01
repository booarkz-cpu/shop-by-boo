import { Languages, Moon, Sun } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { isAdminLanguage, translate, useLang } from "../i18n";
type Theme = "dark" | "light";
interface PreferencesMenuProps {
  theme: Theme;
  onThemeChange: (theme: Theme) => void;
}
export function LanguageMenu() {
  const { lang, setLang } = useLang();
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          variant="ghost"
          size="icon"
          className="round-btn language-button"
          aria-label={translate(lang, "Выбрать язык")}
        >
          <Languages aria-hidden="true" />
          <span>{lang.toUpperCase()}</span>
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end">
        <DropdownMenuLabel className="px-2 py-1 text-xs text-muted-foreground">
          {translate(lang, "Язык интерфейса")}
        </DropdownMenuLabel>
        <DropdownMenuRadioGroup
          value={lang}
          onValueChange={(value) => {
            if (isAdminLanguage(value)) setLang(value);
          }}
        >
          <DropdownMenuRadioItem value="ru">
            <Languages aria-hidden="true" />
            Русский
          </DropdownMenuRadioItem>
          <DropdownMenuRadioItem value="en">
            <Languages aria-hidden="true" />
            English
          </DropdownMenuRadioItem>
          <DropdownMenuRadioItem value="uk">
            <Languages aria-hidden="true" />
            <span lang="uk" translate="no">Українська (частково)</span>
          </DropdownMenuRadioItem>
        </DropdownMenuRadioGroup>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
export function PreferencesMenu({
  theme,
  onThemeChange,
}: PreferencesMenuProps) {
  const { lang } = useLang();
  return (
    <>
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button
            variant="ghost"
            size="icon"
            className="round-btn"
            aria-label={translate(lang, "Сменить тему")}
          >
            {theme === "dark" ? (
              <Moon aria-hidden="true" />
            ) : (
              <Sun aria-hidden="true" />
            )}
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end">
          <DropdownMenuLabel className="px-2 py-1 text-xs text-muted-foreground">
            {translate(lang, "Тема оформления")}
          </DropdownMenuLabel>
          <DropdownMenuRadioGroup
            value={theme}
            onValueChange={(value) => {
              if (value === "dark" || value === "light") onThemeChange(value);
            }}
          >
            <DropdownMenuRadioItem value="dark">
              <Moon aria-hidden="true" />
              {translate(lang, "Тёмная")}
            </DropdownMenuRadioItem>
            <DropdownMenuRadioItem value="light">
              <Sun aria-hidden="true" />
              {translate(lang, "Светлая")}
            </DropdownMenuRadioItem>
          </DropdownMenuRadioGroup>
        </DropdownMenuContent>
      </DropdownMenu>
      <LanguageMenu />
    </>
  );
}

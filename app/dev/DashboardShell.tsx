"use client";

import React, { ReactNode, useEffect, useMemo, useState } from "react";
import { usePathname } from "next/navigation";
import Sidebar from "./modules/sidebar";
import Header from "./modules/topbar";

const getCookie = (name: string): string | null => {
  if (typeof document === "undefined") return null;
  const nameEQ = name + "=";
  const cookies = document.cookie.split(";");
  for (let i = 0; i < cookies.length; i += 1) {
    const cookie = cookies[i].trim();
    if (cookie.indexOf(nameEQ) === 0) return cookie.substring(nameEQ.length);
  }
  return null;
};

const setCookie = (name: string, value: string, days: number = 365) => {
  if (typeof document === "undefined") return;
  const date = new Date();
  date.setTime(date.getTime() + days * 24 * 60 * 60 * 1000);
  const expires = "expires=" + date.toUTCString();
  document.cookie = name + "=" + value + ";" + expires + ";path=/";
};

const translations = {
  en: {
    title: "Overview",
    menu: { dev: "Home", token: "Tokens", article: "Users", data: "API Logs", tools: "Tools", apidoc: "API Docs", form: "Database" },
    general: { settings: "Settings", help: "Help", logout: "Logout" },
  },
} as const;

export default function devShell({ children }: { children: ReactNode }) {
  const [isDark, setIsDark] = useState(false);
  const pathname = usePathname();
  const t = translations.en;

  useEffect(() => {
    const savedTheme = getCookie("theme");
    const isSavedDark = savedTheme === "dark";
    setIsDark(isSavedDark);
    document.documentElement.classList.toggle("dark", isSavedDark);
    document.documentElement.setAttribute("lang", "en");
  }, []);

  const toggleTheme = () => {
    const newIsDark = !isDark;
    setIsDark(newIsDark);
    setCookie("theme", newIsDark ? "dark" : "light");
    document.documentElement.classList.toggle("dark", newIsDark);
  };

  const navItems = useMemo(
    () => [
      { label: t.menu.dev, icon: <img src="/home.png" alt="" className="max-w-[18px] max-h-[18px]" />, active: pathname === "/dev", link: "/dev" },
      { label: t.menu.token, icon: <img src="/token.png" alt="" className="max-w-[18px] max-h-[18px]" />, badge: "12+", active: pathname === "/dev/token", link: "/dev/token" },
      { label: t.menu.article, icon: <img src="/users.png" alt="" className="max-w-[18px] max-h-[18px]" />, active: pathname === "/dev/users", link: "/dev/users" },
      { label: t.menu.data, icon: <img src="/log.png" alt="" className="max-w-[18px] max-h-[18px]" />, active: pathname === "/dev/data", link: "/dev/data" },
      { label: t.menu.tools, icon: <img src="/support.png" alt="" className="max-w-[18px] max-h-[18px]" />, active: pathname === "/dev/tools", link: "/dev/tools" },
      { label: t.menu.apidoc, icon: <img src="/doc.png" alt="" className="max-w-[18px] max-h-[18px]" />, active: pathname === "/dev/apidoc", link: "/dev/apidoc" },
      { label: t.menu.form, icon: <img src="/database.png" alt="" className="max-w-[18px] max-h-[18px]" />, active: pathname === "/dev/database", link: "/dev/database" },
    ],
    [pathname]
  );

  const generalItems = useMemo(
    () => [
      { label: t.general.settings, icon: <img src="/settings.png" alt="" className="max-w-[18px] max-h-[18px]" />, active: pathname === "/dev/settings", link: "/dev/settings" },
      { label: t.general.help, icon: <img src="/help.png" alt="" className="max-w-[18px] max-h-[18px]" />, active: pathname === "/dev/help", link: "/dev/help" },
      { label: t.general.logout, icon: <img src="/logout.png" alt="" className="max-w-[18px] max-h-[18px]" />, link: "/dev/logout" },
    ],
    [pathname]
  );

  const pageTitle = useMemo(() => {
    switch (pathname) {
      case "/dev/token":
        return "Tokens";
      case "/dev/articles":
        return "Users";
      case "/dev/data":
        return "API Logs";
      case "/dev/tools":
        return "Data Tools";
      case "/dev/apidoc":
        return "API Docs";
      case "/dev/forms":
        return "Database Health";
      case "/dev/help":
        return "Help";
      case "/dev/settings":
        return "Settings";
      case "/dev/database":
        return "Database";
      default:
        return t.title;
    }
  }, [pathname, t.title]);

  return (
    <div className={`min-h-screen ${isDark ? "bg-slate-950 text-slate-100" : "bg-slate-100 text-slate-900"}`}>
      <div className="mx-auto min-h-screen px-4 py-6 sm:px-6 lg:px-8">
        <div className="grid min-h-[calc(100vh-48px)] grid-cols-12 gap-6">
          <Sidebar isDark={isDark} toggleTheme={toggleTheme} navItems={navItems} generalItems={generalItems} />
          <main className="col-span-12 lg:col-span-9 flex flex-col gap-6">
            <Header isDark={isDark} title={pageTitle} />
            {React.isValidElement(children) ? React.cloneElement(children as any, { isDark }) : children}
          </main>
        </div>
      </div>
    </div>
  );
}

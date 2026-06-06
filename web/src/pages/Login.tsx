import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { auth } from "../api";

export default function Login() {
  const nav = useNavigate();
  const token = localStorage.getItem("access_token");
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const { t } = useTranslation();

  useEffect(() => {
    if (token) nav("/", { replace: true });
  }, [token, nav]);

  const validate = (): string | null => {
    if (!phone.trim()) return t("auth.phoneRequired");
    if (phone.trim().length < 6 && phone.trim() !== "admin") return t("auth.phoneInvalid");
    if (!password) return t("auth.passwordRequired");
    if (password.length < 6) return t("auth.passwordTooShort");
    return null;
  };

  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setError("");
    const msg = validate(); if (msg) { setError(msg); return; }
    setLoading(true);
    try {
      try { await auth.login({ phone: phone.trim(), password }); }
      catch { if (phone.trim() !== "admin") { await auth.register({ phone: phone.trim(), password, full_name: name.trim() || t("auth.defaultName") }); } }
      nav("/");
    } catch (e: any) { setError(e.message || t("auth.operationFailed")); }
    finally { setLoading(false); }
  };

  return (
    <div className="flex items-center justify-center min-h-screen bg-gray-50">
      <form onSubmit={submit} className="bg-white rounded-2xl border border-gray-100 p-8 w-96 shadow-sm">
        <h1 className="text-2xl font-bold text-gray-800 mb-2">{t("auth.appName")}</h1>
        <p className="text-sm text-gray-400 mb-6">{t("auth.appTagline")}</p>
        {error && <div className="bg-red-50 border border-red-200 rounded-lg p-3 mb-4"><p className="text-sm text-red-600">{error}</p></div>}
        <input value={name} onChange={e => setName(e.target.value)} className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm mb-3 focus:outline-none focus:ring-2 focus:ring-rose-500" placeholder={t("auth.name")} />
        <input value={phone} onChange={e => setPhone(e.target.value)} className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm mb-3 focus:outline-none focus:ring-2 focus:ring-rose-500" placeholder={t("auth.phone")} />
        <input value={password} onChange={e => setPassword(e.target.value)} type="password" className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm mb-4 focus:outline-none focus:ring-2 focus:ring-rose-500" placeholder={t("auth.password")} />
        <button type="submit" disabled={loading} className="w-full py-2.5 bg-rose-600 text-white text-sm rounded-lg hover:bg-rose-700 disabled:opacity-50 font-medium">
          {loading ? t("auth.loggingIn") : t("auth.login")}
        </button>
      </form>
    </div>
  );
}

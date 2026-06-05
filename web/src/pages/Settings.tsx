import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { auth } from "../api";
import ToastContainer, { showToast } from "../components/Toast";

export default function Settings() {
  const { t } = useTranslation();
  const nav = useNavigate();
  const [prefs, setPrefs] = useState({
    priceUpdate: true,
    disputeResult: true,
    newHospital: false,
  });

  const toggle = (k: keyof typeof prefs) => setPrefs({ ...prefs, [k]: !prefs[k] });

  const savePrefs = () => {
    showToast("success", t("settings.prefsSaved"));
  };

  const logout = () => {
    auth.logout();
    nav("/login");
  };

  const notifItems = [
    { key: "priceUpdate" as const, label: t("settings.notifItems.priceUpdate"), desc: t("settings.notifItems.priceUpdateDesc") },
    { key: "disputeResult" as const, label: t("settings.notifItems.disputeResult"), desc: t("settings.notifItems.disputeResultDesc") },
    { key: "newHospital" as const, label: t("settings.notifItems.newHospital"), desc: t("settings.notifItems.newHospitalDesc") },
  ];

  return (
    <div>
      <ToastContainer />
      <h2 className="text-2xl font-bold text-gray-800 mb-6">{t("settings.title")}</h2>

      <div className="bg-white rounded-xl border border-gray-100 p-5 mb-4">
        <h3 className="font-medium text-gray-800 mb-3">{t("settings.notifPrefs")}</h3>
        <div className="space-y-3">
          {notifItems.map((item) => (
            <label key={item.key} className="flex items-center justify-between py-2 cursor-pointer">
              <div>
                <p className="text-sm font-medium text-gray-700">{item.label}</p>
                <p className="text-xs text-gray-500">{item.desc}</p>
              </div>
              <input
                type="checkbox"
                checked={prefs[item.key]}
                onChange={() => toggle(item.key)}
                className="w-4 h-4 rounded border-gray-300 text-orange-600 focus:ring-orange-500"
              />
            </label>
          ))}
        </div>
        <button onClick={savePrefs} className="mt-4 px-4 py-2 bg-orange-600 text-white text-sm rounded-lg hover:bg-orange-700">
          {t("settings.savePrefs")}
        </button>
      </div>

      <div className="bg-white rounded-xl border border-gray-100 p-5 mb-4">
        <h3 className="font-medium text-gray-800 mb-3">{t("settings.about")}</h3>
        <div className="text-sm text-gray-600 space-y-1">
          <p>{t("settings.appName")}</p>
          <p className="text-xs text-gray-500">{t("settings.appDesc")}</p>
        </div>
      </div>

      <button onClick={logout} className="w-full px-4 py-3 bg-white border border-red-200 rounded-xl text-red-600 text-sm hover:bg-red-50">
        {t("settings.logout")}
      </button>
    </div>
  );
}

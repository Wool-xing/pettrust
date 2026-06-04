import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { DashboardSkeleton } from "../components/Skeleton";
import { dashboard, prices } from "../api";
import { useCurrency } from "../hooks/useCurrency";

export default function Dashboard() {
  const { t } = useTranslation();
  const speciesLabel: Record<string, string> = { cat: t("pets.cat"), dog: t("pets.dog") };
  const { format } = useCurrency();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<any[]>([]);
  const [searching, setSearching] = useState(false);

  useEffect(() => {
    dashboard.get().then(setData).finally(() => setLoading(false));
  }, []);

  const search = async () => {
    if (!query.trim()) return;
    setSearching(true);
    try {
      const r = await prices.search({ city: "", procedure: query });
      setResults((r.items || r).slice(0, 8));
    } finally {
      setSearching(false);
    }
  };

  if (loading) return <div className="flex items-center justify-center h-64"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-rose-600" /></div>;

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-2xl font-bold text-gray-800">{t("dashboard.title")}</h2>
        <Link to="/pets" className="px-4 py-2 bg-rose-600 text-white text-sm rounded-lg hover:bg-rose-700">{t("dashboard.addPet")}</Link>
      </div>

      <div className="grid grid-cols-4 gap-3 mb-6">
        {[
          { label: t("dashboard.hospitals"), value: data?.hospital_count || 0, color: "text-blue-600" },
          { label: t("dashboard.priceRecords"), value: data?.price_record_count || 0, color: "text-green-600" },
          { label: t("dashboard.myPets"), value: data?.my_pets?.length || 0, color: "text-amber-600" },
          { label: t("dashboard.disputes"), value: data?.my_disputes?.length || 0, color: "text-purple-600" },
        ].map((s) => (
          <div key={s.label} className="bg-white rounded-xl border border-gray-100 p-4">
            <p className="text-xs text-gray-400">{s.label}</p>
            <p className={`text-2xl font-bold ${s.color}`}>{s.value}</p>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-2 gap-4 mb-6">
        <div className="bg-white rounded-xl border border-gray-100 p-5">
          <h3 className="font-medium text-gray-800 mb-3">{t("dashboard.quickSearch")}</h3>
          <div className="flex gap-2">
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && search()}
              className="flex-1 px-3 py-2 border border-gray-200 rounded-lg text-sm"
              placeholder={t("dashboard.searchPlaceholder")}
            />
            <button onClick={search} className="px-4 py-2 bg-rose-600 text-white text-sm rounded-lg hover:bg-rose-700">
              {t("common.search")}
            </button>
          </div>
          {searching && <p className="text-sm text-gray-400 mt-3">{t("dashboard.searching")}</p>}
          {results.length > 0 && (
            <div className="mt-3 space-y-2">
              {results.map((r: any, i: number) => (
                <div key={i} className="flex justify-between items-center py-2 border-b border-gray-50 last:border-0">
                  <div>
                    <p className="text-sm font-medium text-gray-800">{r.procedure_name}</p>
                    <p className="text-xs text-gray-400">{r.hospital_name || r.source_type}</p>
                  </div>
                  <p className="text-sm font-bold text-rose-600">{format(r.price)}</p>
                </div>
              ))}
            </div>
          )}
          {!searching && results.length === 0 && query && (
            <p className="text-sm text-gray-400 mt-3">{t("dashboard.noResults")}</p>
          )}
        </div>

        <div className="bg-white rounded-xl border border-gray-100 p-5">
          <h3 className="font-medium text-gray-800 mb-3">{t("dashboard.popularProcedures")}</h3>
          {data?.popular_procedures?.length > 0 ? (
            <div className="space-y-2">
              {data.popular_procedures.map((p: any, i: number) => (
                <div key={i} className="flex justify-between items-center py-1.5 border-b border-gray-50 last:border-0">
                  <span className="text-sm text-gray-700">{p.name}</span>
                  <span className="text-xs text-gray-500">{format(p.min_price)} ~ {format(p.max_price)}</span>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-gray-400 py-4 text-center">{t("dashboard.noPriceData")}</p>
          )}
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div className="bg-white rounded-xl border border-gray-100 p-5">
          <div className="flex justify-between items-center mb-3">
            <h3 className="font-medium text-gray-800">{t("dashboard.myPetsTitle")}</h3>
            <Link to="/pets" className="text-xs text-rose-600 hover:text-rose-800">{t("dashboard.manage")} →</Link>
          </div>
          {data?.my_pets?.length > 0 ? (
            data.my_pets.map((p: any) => (
              <div key={p.id} className="py-2 border-b border-gray-50 last:border-0">
                <span className="text-sm font-medium text-gray-700">{p.name}</span>
                <span className="text-xs text-gray-400 ml-2">{t(`dashboard.species.${p.species}`, p.species)} {p.breed}</span>
              </div>
            ))
          ) : (
            <p className="text-sm text-gray-400 py-4 text-center">{t("dashboard.noPets")}</p>
          )}
        </div>

        <div className="bg-white rounded-xl border border-gray-100 p-5">
          <div className="flex justify-between items-center mb-3">
            <h3 className="font-medium text-gray-800">{t("dashboard.quickLinks")}</h3>
          </div>
          <div className="grid grid-cols-2 gap-2">
            <Link to="/hospitals" className="p-3 bg-gray-50 rounded-lg hover:bg-rose-50 text-sm text-gray-700">🏥 {t("nav.hospitals")}</Link>
            <Link to="/disputes" className="p-3 bg-gray-50 rounded-lg hover:bg-rose-50 text-sm text-gray-700">⚖️ {t("nav.disputes")}</Link>
            <Link to="/prices" className="p-3 bg-gray-50 rounded-lg hover:bg-rose-50 text-sm text-gray-700">💰 {t("nav.priceSearch")}</Link>
            <Link to="/pets" className="p-3 bg-gray-50 rounded-lg hover:bg-rose-50 text-sm text-gray-700">🐱 {t("nav.myPets")}</Link>
          </div>
          {data?.my_disputes?.length > 0 && (
            <div className="mt-4 pt-3 border-t border-gray-100">
              <p className="text-xs text-gray-400 mb-2">{t("dashboard.recentDisputes")}</p>
              {data.my_disputes.map((d: any) => (
                <p key={d.id} className="text-xs text-gray-600 truncate">{d.description}</p>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

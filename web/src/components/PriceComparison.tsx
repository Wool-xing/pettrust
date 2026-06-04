import { useState, useEffect } from "react";
import { prices } from "../api";
import { useCurrency } from "../hooks/useCurrency";

interface HospitalInfo {
  hospital_id: string;
  hospital_name: string;
  avg_price: number;
  min_price: number;
  prices: { price: number; source_type: string }[];
}

interface ComparisonData {
  procedure_name: string;
  hospitals: HospitalInfo[];
}

export default function PriceComparison({
  procedure,
  species,
  city,
}: {
  procedure: string;
  species: string;
  city: string;
}) {
  const { format } = useCurrency();
  const [data, setData] = useState<ComparisonData[]>([]);
  const [loading, setLoading] = useState(false);
  const [selectedHospitals, setSelectedHospitals] = useState<Set<string>>(new Set());
  const [hospitalList, setHospitalList] = useState<{ id: string; name: string }[]>([]);

  // Fetch available hospitals
  useEffect(() => {
    if (!procedure || !city) return;
    setLoading(true);
    prices
      .search({ procedure, species, city })
      .then((r: any) => {
        const hospitals = r.items || [];
        // Deduplicate by hospital_id
        const seen = new Set<string>();
        const unique: { id: string; name: string }[] = [];
        hospitals.forEach((h: any) => {
          if (!seen.has(h.hospital_id)) {
            seen.add(h.hospital_id);
            unique.push({ id: h.hospital_id, name: h.hospital_name });
          }
        });
        setHospitalList(unique.sort((a, b) => a.name.localeCompare(b.name, "zh-CN")));
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [procedure, species, city]);

  // Run comparison when selection changes
  useEffect(() => {
    if (selectedHospitals.size < 2 || !procedure || !species) {
      setData([]);
      return;
    }
    setLoading(true);
    prices
      .compare(Array.from(selectedHospitals).join(","), procedure, species)
      .then((r: any) => {
        // Normalize response
        const normalized = Array.isArray(r) ? r : r?.data ?? [];
        // Flatten: the API returns [{ procedure_name, hospitals: [...] }]
        setData(normalized);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [selectedHospitals, procedure, species]);

  const toggleHospital = (id: string) => {
    const next = new Set(selectedHospitals);
    if (next.has(id)) next.delete(id);
    else next.add(id);
    setSelectedHospitals(next);
  };

  // Find global min/max across all compared hospitals for highlighting
  const allPrices = data.flatMap((d) => d.hospitals.flatMap((h) => [h.avg_price]));
  const globalMin = allPrices.length ? Math.min(...allPrices) : 0;

  if (!procedure || !city) return null;

  return (
    <div className="mt-4">
      <h3 className="text-sm font-medium text-gray-700 mb-3">
        🏥 多院比价（选2家以上医院对比）
      </h3>

      {/* Hospital selector chips */}
      <div className="flex flex-wrap gap-2 mb-4">
        {hospitalList.map((h) => (
          <button
            key={h.id}
            onClick={() => toggleHospital(h.id)}
            className={`px-3 py-1.5 rounded-full text-xs transition-colors ${
              selectedHospitals.has(h.id)
                ? "bg-rose-600 text-white"
                : "bg-gray-100 text-gray-600 hover:bg-gray-200"
            }`}
          >
            {h.name}
          </button>
        ))}
      </div>

      {selectedHospitals.size < 2 && (
        <p className="text-xs text-gray-400">选择2家以上医院开始对比</p>
      )}

      {loading && <p className="text-xs text-gray-400">加载中...</p>}

      {/* Comparison table */}
      {data.length > 0 && !loading && (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-200">
                <th className="text-left py-2 px-3 text-gray-500 font-medium">项目</th>
                {data[0].hospitals.map((h) => (
                  <th key={h.hospital_id} className="py-2 px-3 text-center font-medium text-gray-700">
                    {h.hospital_name}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              <tr className="border-b border-gray-100">
                <td className="py-2 px-3 text-gray-500">均价</td>
                {data[0].hospitals.map((h) => (
                  <td
                    key={h.hospital_id}
                    className={`py-2 px-3 text-center font-bold ${
                      h.avg_price === globalMin ? "text-green-600" : "text-gray-700"
                    }`}
                  >
                    {format(h.avg_price)}
                    {h.avg_price === globalMin && (
                      <span className="ml-1 text-xs bg-green-100 text-green-700 px-1 rounded">最低</span>
                    )}
                  </td>
                ))}
              </tr>
              <tr className="border-b border-gray-100">
                <td className="py-2 px-3 text-gray-500">最低价</td>
                {data[0].hospitals.map((h) => (
                  <td key={h.hospital_id} className="py-2 px-3 text-center text-gray-600">
                    {format(h.min_price)}
                  </td>
                ))}
              </tr>
              <tr className="border-b border-gray-100">
                <td className="py-2 px-3 text-gray-500">数据来源</td>
                {data[0].hospitals.map((h) => (
                  <td key={h.hospital_id} className="py-2 px-3 text-center text-xs text-gray-400">
                    {[...new Set(h.prices.map((p) => p.source_type))].join(" · ")}
                  </td>
                ))}
              </tr>
              <tr>
                <td className="py-2 px-3 text-gray-500">价格差异</td>
                {data[0].hospitals.map((h) => {
                  const diff = globalMin > 0 ? ((h.avg_price - globalMin) / globalMin * 100).toFixed(0) : 0;
                  return (
                    <td
                      key={h.hospital_id}
                      className={`py-2 px-3 text-center ${
                        h.avg_price === globalMin ? "text-green-600" : "text-red-500"
                      }`}
                    >
                      {h.avg_price === globalMin ? "—" : `+${diff}%`}
                    </td>
                  );
                })}
              </tr>
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

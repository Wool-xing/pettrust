import { useEffect, useState } from "react"; import { useParams } from "react-router-dom"; import { useTranslation } from "react-i18next"; import { hospitals, prices } from "../api"; import { useCurrency } from "../hooks/useCurrency";

export default function HospitalDetail() {
  const { t } = useTranslation();
  const { format } = useCurrency();
  const { id } = useParams<{ id: string }>(); const [hospital, setHospital] = useState<any>(null); const [priceList, setPriceList] = useState<any[]>([]);
  useEffect(() => { if (id) { hospitals.get(id).then(setHospital); prices.search({ hospital_id: id }).then(setPriceList).catch(() => {}); } }, [id]);
  if (!hospital) return <div className="text-center py-12 text-gray-400">{t("common.loading")}</div>;
  return (<div><h2 className="text-2xl font-bold text-gray-800 mb-2">{hospital.name}</h2><p className="text-sm text-gray-400 mb-6">{hospital.city} {hospital.district} {hospital.address}</p><div className="bg-white rounded-xl border border-gray-100 p-5 mb-6"><div className="grid grid-cols-2 gap-4"><div><p className="text-sm text-gray-400">{t("hospitalDetail.rating")}</p><p className="text-2xl font-bold text-amber-500">{hospital.rating_avg || t("hospitals.noRating")}</p></div><div><p className="text-sm text-gray-400">{t("hospitalDetail.reviewCount")}</p><p className="text-2xl font-bold text-gray-800">{hospital.review_count || 0}</p></div></div></div>{priceList.length > 0 && <div><h3 className="font-medium text-gray-800 mb-3">{t("hospitalDetail.priceRecords")}</h3><div className="space-y-2">{priceList.map((p: any) => (<div key={p.id} className="bg-white rounded-xl border border-gray-100 p-3 flex justify-between"><div><span className="text-sm font-medium text-gray-700">{p.procedure_name}</span><span className="text-xs text-gray-400 ml-2">{p.pet_species}</span></div><span className="text-sm font-bold text-rose-600">{format(p.price)}</span></div>))}</div></div>}</div>);
}

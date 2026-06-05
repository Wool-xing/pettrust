import { useEffect, useState } from "react"; import { useTranslation } from "react-i18next"; import { disputes, hospitals } from "../api"; import { showToast } from "../components/Toast"; import { useCurrency } from "../hooks/useCurrency";

const statusColor: Record<string, string> = { pending: "bg-gray-100 text-gray-600", reviewed: "bg-blue-100 text-blue-700", resolved: "bg-green-100 text-green-700" };

export default function DisputePage() {
  const { t } = useTranslation();
  const { format } = useCurrency();
  const [cases, setCases] = useState<any[]>([]); const [loading, setLoading] = useState(true); const [showForm, setShowForm] = useState(false); const [hospitalList, setHospitalList] = useState<any[]>([]);
  const [form, setForm] = useState({ hospital_id: "", procedure_name: "", charged_amount: "", description: "" }); const [submitting, setSubmitting] = useState(false);
  const statusLabel: Record<string, string> = { pending: t("dispute.statusPending"), reviewed: t("dispute.statusReviewed"), resolved: t("dispute.statusResolved") };
  const load = () => { disputes.list().then(setCases).catch((e) => showToast("error", t("dispute.loadFailed") + ": " + e.message)).finally(() => setLoading(false)); }; useEffect(() => { load(); }, []);
  const openForm = async () => { setShowForm(!showForm); if (!showForm) { try { const r = await hospitals.list({}); setHospitalList(r.items || r); } catch {} } };
  const submit = async () => { if (!form.hospital_id || !form.procedure_name || !form.charged_amount || !form.description) { showToast("error", t("dispute.fillAllFields")); return; } setSubmitting(true); try { await disputes.create({ hospital_id: form.hospital_id, pet_id: undefined, procedure_name: form.procedure_name, charged_amount: Number(form.charged_amount), description: form.description }); showToast("success", t("dispute.submitted")); setForm({ hospital_id: "", procedure_name: "", charged_amount: "", description: "" }); setShowForm(false); load(); } catch (e: any) { showToast("error", t("dispute.submitFailed") + ": " + e.message); } finally { setSubmitting(false); } };
  return (
    <div>
      <h2 className="text-2xl font-bold text-gray-800 mb-6">{t("dispute.title")}</h2>
      <button onClick={openForm} className={"px-4 py-2 rounded-lg text-sm mb-4 " + (showForm ? "bg-gray-200 text-gray-700" : "bg-rose-600 text-white hover:bg-rose-700")}>{showForm ? t("common.cancel") : "+ " + t("dispute.submit")}</button>
      {showForm && (
        <div className="bg-white rounded-xl border border-gray-100 p-4 mb-4 space-y-3">
          <select value={form.hospital_id} onChange={e => setForm({...form, hospital_id: e.target.value})} className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm">
            <option value="">{t("dispute.selectHospital")}</option>{hospitalList.map((h: any) => <option key={h.id} value={h.id}>{h.name}</option>)}
          </select>
          <input value={form.procedure_name} onChange={e => setForm({...form, procedure_name: e.target.value})} className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm" placeholder={t("dispute.procedurePlaceholder")} />
          <input value={form.charged_amount} onChange={e => setForm({...form, charged_amount: e.target.value})} className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm" placeholder={t("dispute.chargedAmount")} type="number" />
          <textarea value={form.description} onChange={e => setForm({...form, description: e.target.value})} className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm min-h-20" placeholder={t("dispute.descriptionPlaceholder")} />
          <button onClick={submit} disabled={submitting} className="px-4 py-2 bg-rose-600 text-white text-sm rounded-lg hover:bg-rose-700 disabled:opacity-50">{submitting ? t("dispute.submitting") : t("dispute.submit")}</button>
        </div>
      )}
      {loading ? (
        <div className="text-center py-8 text-gray-400">{t("common.loading")}</div>
      ) : cases.length > 0 ? (
        <div className="space-y-2">
          {cases.map((c: any) => (
            <div key={c.id} className="bg-white rounded-xl border border-gray-100 p-4">
              <div className="flex justify-between items-start mb-2">
                <span className={"text-xs px-2 py-0.5 rounded-full " + (statusColor[c.status] || "")}>{statusLabel[c.status] || c.status}</span>
                <span className="text-xs text-gray-400">{c.created_at?.slice(0,10)}</span>
              </div>
              <p className="text-sm font-medium text-gray-800">{c.procedure_name} · {format(c.charged_amount)}</p>
              <p className="text-sm text-gray-600 mt-1">{c.description?.slice(0, 120)}{c.description?.length > 120 ? "..." : ""}</p>
              {c.ai_assessment && <div className="bg-blue-50 rounded p-2 text-xs text-blue-700 mt-2">{c.ai_assessment}</div>}
            </div>
          ))}
        </div>
      ) : (
        <div className="text-center py-12 text-gray-400">
          <p className="mb-2">{t("dispute.noRecords")}</p>
          <button onClick={openForm} className="px-4 py-2 bg-rose-600 text-white text-sm rounded-lg hover:bg-rose-700">{t("dispute.submitFirst")}</button>
        </div>
      )}
    </div>
  );
}

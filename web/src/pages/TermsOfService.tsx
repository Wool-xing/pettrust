import { useTranslation } from "react-i18next";
export default function TermsOfService() {
  const { t } = useTranslation();
  return (
    <div className="max-w-2xl mx-auto">
      <h2 className="text-2xl font-bold text-gray-800 mb-2">{t("legal.termsTitle")}</h2>
      <p className="text-sm text-gray-400 mb-6">最后更新日期：2026年6月4日</p>
      <Section title="1. 服务说明"><p className="text-sm text-gray-600">PetTrust 是宠物医疗透明化平台，提供医疗价格搜索、多院比价、争议鉴定、宠物档案和保险对比服务。</p></Section>
      <Section title="2. 用户责任"><ul className="list-disc pl-5 space-y-1 text-sm"><li>保证提供信息真实准确</li><li>对账户活动负责</li><li>不得利用服务从事违法活动</li></ul></Section>
      <Section title="3. 免责声明"><ul className="list-disc pl-5 space-y-1 text-sm"><li>价格信息仅供参考，以医院实际收费为准</li><li>AI鉴定结果仅供参考，不构成法律意见</li><li>紧急情况请直接联系兽医</li></ul></Section>
      <Section title="4. 知识产权"><p className="text-sm text-gray-600">PetTrust 的名称、标识、界面设计、算法和源代码受知识产权法律保护。</p></Section>
      <Section title="5. 适用法律"><p className="text-sm text-gray-600">本条款受中华人民共和国法律管辖。</p></Section>
    </div>
  );
}
function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return <div className="mb-6"><h3 className="text-base font-semibold text-gray-700 mb-2">{title}</h3>{children}</div>;
}

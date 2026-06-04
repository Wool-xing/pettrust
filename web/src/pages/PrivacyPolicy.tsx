import { useTranslation } from "react-i18next";
export default function PrivacyPolicy() {
  const { t } = useTranslation();
  return (
    <div className="max-w-2xl mx-auto">
      <h2 className="text-2xl font-bold text-gray-800 mb-2">{t("legal.privacyTitle")}</h2>
      <p className="text-sm text-gray-400 mb-6">最后更新日期：2026年6月4日</p>
      <Section title="1. 信息收集"><ul className="list-disc pl-5 space-y-1 text-sm"><li>账户信息：手机号码、密码（加密存储）</li><li>宠物信息：品种、年龄、体重、病史</li><li>使用数据：搜索记录、比价记录、争议提交</li><li>设备信息：设备型号、操作系统版本</li></ul></Section>
      <Section title="2. 信息使用"><ul className="list-disc pl-5 space-y-1 text-sm"><li>提供宠物医疗价格搜索和比价服务</li><li>协助提交和处理医疗争议</li><li>管理宠物健康档案</li><li>改进服务质量</li></ul></Section>
      <Section title="3. 数据安全"><ul className="list-disc pl-5 space-y-1 text-sm"><li>数据存储于中国大陆阿里云服务器</li><li>密码 bcrypt 加密存储</li><li>行业标准安全措施</li></ul></Section>
      <Section title="4. 数据共享"><p className="text-sm text-gray-600">不会出售您的个人数据。仅获得明确授权、法律要求或与保密服务提供商共享。</p></Section>
      <Section title="5. 数据删除"><p className="text-sm text-gray-600">可随时删除账户和所有关联数据。</p></Section>
      <Section title="6. 联系我们"><p className="text-sm text-gray-600">邮箱：privacy@pettrust.app</p></Section>
    </div>
  );
}
function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return <div className="mb-6"><h3 className="text-base font-semibold text-gray-700 mb-2">{title}</h3>{children}</div>;
}

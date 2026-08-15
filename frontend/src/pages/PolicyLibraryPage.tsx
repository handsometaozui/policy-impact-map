import { useCallback, useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { api } from "../api/client";
import { PasteModal } from "../components/PasteModal";
import { PolicyList } from "../components/PolicyList";
import type { PolicyItem } from "../types";

const PAGE_SIZE = 10;

const SOURCES = [
  { value: "", label: "全部来源" },
  { value: "gov_cn", label: "国务院" },
  { value: "ndrc", label: "发改委" },
  { value: "mee", label: "生态环境部" },
];

const inputStyle: React.CSSProperties = {
  padding: "7px 10px", fontSize: 13,
  background: "var(--color-surface)", color: "var(--color-text)",
  border: "1px solid var(--color-border)", borderRadius: 6,
};

export function PolicyLibraryPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const routeError = (location.state as { error?: string } | null)?.error;

  const [items, setItems] = useState<PolicyItem[]>([]);
  const [total, setTotal] = useState(0);
  const [q, setQ] = useState("");
  const [source, setSource] = useState("");
  const [domainTag, setDomainTag] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [page, setPage] = useState(1);
  const [tags, setTags] = useState<string[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [pasteOpen, setPasteOpen] = useState(false);
  const [crawlMsg, setCrawlMsg] = useState("");

  const fetchList = useCallback(async () => {
    const data = await api.listPolicies({
      q, source, domain_tag: domainTag,
      date_from: dateFrom, date_to: dateTo,
      page, page_size: PAGE_SIZE,
    });
    setItems(data.items);
    setTotal(data.total);
    // 标签云：从当前结果收集去重的 domain_tag（追加而非覆盖，保证已选中标签不消失）
    setTags((prev) => {
      const merged = new Set(prev);
      data.items.forEach((it) => it.domain_tag && merged.add(it.domain_tag));
      return [...merged];
    });
  }, [q, source, domainTag, dateFrom, dateTo, page]);

  useEffect(() => { fetchList().catch(console.error); }, [fetchList]);

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  const startAnalysis = async (text: string, policyId?: string) => {
    setLoading(true);
    try {
      const { task_id } = await api.startAnalyze(text, policyId);
      navigate(`/analyzing/${task_id}`);
    } catch (e) {
      alert(String(e));
    } finally {
      setLoading(false);
    }
  };

  const handleSelect = (p: PolicyItem) => {
    setActiveId(p.id);
    if (p.status === "analyzed") navigate(`/result/${p.id}`);
    else startAnalysis("", p.id);   // 后端从 DB 取原文
  };

  const handleCrawl = async () => {
    try {
      await api.triggerCrawl();
      setCrawlMsg("已触发后台抓取，约 1 分钟后刷新列表查看");
    } catch (e) {
      setCrawlMsg(`抓取触发失败：${String(e)}`);
    }
  };

  return (
    <div style={{ maxWidth: 900, margin: "0 auto", padding: "36px 24px" }}>
      <div style={{
        display: "flex", justifyContent: "space-between",
        alignItems: "center", marginBottom: 20,
      }}>
        <h1 style={{ margin: 0, fontSize: 22, color: "var(--color-policy)" }}>政策库</h1>
        <div style={{ display: "flex", gap: 8 }}>
          <button onClick={handleCrawl} style={{ ...inputStyle, cursor: "pointer" }}>
            手动抓取
          </button>
          <button
            onClick={() => setPasteOpen(true)}
            style={{
              ...inputStyle, cursor: "pointer",
              background: "var(--color-primary)", border: "none", fontWeight: 500,
            }}
          >
            粘贴文本分析
          </button>
        </div>
      </div>

      {routeError && (
        <div style={{
          marginBottom: 16, padding: "10px 16px",
          background: "rgba(255,120,120,0.1)", border: "1px solid var(--color-bad)",
          borderRadius: 6, fontSize: 13, color: "var(--color-bad)",
        }}>
          {routeError}
        </div>
      )}
      {crawlMsg && (
        <div style={{ marginBottom: 16, fontSize: 12, color: "var(--color-text-muted)" }}>
          {crawlMsg}
        </div>
      )}

      {/* 筛选行 */}
      <div style={{ display: "flex", gap: 8, marginBottom: 12, flexWrap: "wrap" }}>
        <input
          value={q}
          onChange={(e) => { setQ(e.target.value); setPage(1); }}
          placeholder="搜索标题关键词…"
          style={{ ...inputStyle, flex: 1, minWidth: 180 }}
        />
        <select
          value={source}
          onChange={(e) => { setSource(e.target.value); setPage(1); }}
          style={inputStyle}
        >
          {SOURCES.map((s) => (
            <option key={s.value} value={s.value}>{s.label}</option>
          ))}
        </select>
        <input type="date" value={dateFrom}
               onChange={(e) => { setDateFrom(e.target.value); setPage(1); }}
               style={inputStyle} />
        <input type="date" value={dateTo}
               onChange={(e) => { setDateTo(e.target.value); setPage(1); }}
               style={inputStyle} />
      </div>

      {/* domain_tag 标签云 */}
      {tags.length > 0 && (
        <div style={{ display: "flex", gap: 6, marginBottom: 16, flexWrap: "wrap" }}>
          {tags.map((t) => (
            <button
              key={t}
              onClick={() => { setDomainTag(domainTag === t ? "" : t); setPage(1); }}
              style={{
                padding: "3px 10px", borderRadius: 12, fontSize: 11, cursor: "pointer",
                background: domainTag === t ? "var(--color-primary)" : "var(--color-surface)",
                border: "1px solid var(--color-border)",
                color: domainTag === t ? "var(--color-text)" : "var(--color-text-muted)",
              }}
            >
              {t}
            </button>
          ))}
        </div>
      )}

      <PolicyList
        policies={items}
        activeId={activeId}
        loading={loading}
        onSelect={handleSelect}
      />

      {/* 分页 */}
      <div style={{
        display: "flex", justifyContent: "center", alignItems: "center",
        gap: 16, marginTop: 20, fontSize: 12, color: "var(--color-text-muted)",
      }}>
        <button
          disabled={page <= 1}
          onClick={() => setPage(page - 1)}
          style={{ ...inputStyle, cursor: page <= 1 ? "not-allowed" : "pointer" }}
        >
          上一页
        </button>
        <span>{page} / {totalPages}（共 {total} 条）</span>
        <button
          disabled={page >= totalPages}
          onClick={() => setPage(page + 1)}
          style={{ ...inputStyle, cursor: page >= totalPages ? "not-allowed" : "pointer" }}
        >
          下一页
        </button>
      </div>

      <PasteModal
        open={pasteOpen}
        loading={loading}
        onClose={() => setPasteOpen(false)}
        onSubmit={(text) => startAnalysis(text)}
      />
    </div>
  );
}

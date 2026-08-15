import { NavLink } from "react-router-dom";

const NAV = [
  { to: "/policies", label: "政策库" },
  { to: "/history",  label: "分析历史" },
  { to: "/stats",    label: "数据概览" },
];

export function Sidebar() {
  return (
    <nav style={{
      width: 180, flexShrink: 0, padding: "24px 12px",
      background: "var(--color-surface)",
      borderRight: "1px solid var(--color-border)",
      display: "flex", flexDirection: "column", gap: 4,
    }}>
      <div style={{
        fontWeight: 700, fontSize: 15, color: "var(--color-policy)",
        padding: "0 10px", marginBottom: 20,
      }}>
        PolicyGraph
      </div>
      {NAV.map((item) => (
        <NavLink
          key={item.to}
          to={item.to}
          style={({ isActive }) => ({
            display: "block", padding: "9px 10px", borderRadius: 6,
            fontSize: 13, textDecoration: "none",
            color: isActive ? "var(--color-text)" : "var(--color-text-muted)",
            background: isActive ? "var(--color-primary-soft)" : "transparent",
          })}
        >
          {item.label}
        </NavLink>
      ))}
    </nav>
  );
}

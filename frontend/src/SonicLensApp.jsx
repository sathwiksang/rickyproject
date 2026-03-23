import { useState, useEffect, useMemo } from "react";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar,
  LineChart, Line, Legend, PieChart, Pie, Cell, ScatterChart, Scatter,
  AreaChart, Area
} from "recharts";
import { Search, Music, BarChart3, Users, Disc3, GitCompare, TrendingUp, ChevronRight, Play, Zap, Volume2, Sun, Thermometer, Activity, Upload, Plus, Filter, RefreshCw, CheckCircle, XCircle, UserCheck } from "lucide-react";

const API_BASE = "http://localhost:5000/api/v1";

/* ═══════════════════════════════════════════════════════════════════
   DESIGN SYSTEM — Warm Ivory + Deep Charcoal + Amber Accent
   ═══════════════════════════════════════════════════════════════════ */
const PALETTE = {
  bg: "#FAF8F5",
  surface: "#FFFFFF",
  surfaceAlt: "#F5F1EC",
  border: "#E8E2DA",
  borderLight: "#F0EBE4",
  text: "#2C2418",
  textSecondary: "#7A7062",
  textMuted: "#A49B8E",
  accent: "#C87A2A",
  accentLight: "#F5E6D0",
  accentDark: "#9E5D18",
  chart1: "#C87A2A",
  chart2: "#3B7A9E",
  chart3: "#7A9E3B",
  chart4: "#9E3B7A",
  chart5: "#3B9E7A",
  chart6: "#9E7A3B",
  danger: "#C84040",
  success: "#3B8A5A",
};

const CHART_COLORS = [PALETTE.chart1, PALETTE.chart2, PALETTE.chart3, PALETTE.chart4, PALETTE.chart5, PALETTE.chart6];

const KEY_NAMES = ["C","C#","D","D#","E","F","F#","G","G#","A","A#","B"];

/* ═══════════════════════════════════════════════════════════════════
   API HELPERS
   ═══════════════════════════════════════════════════════════════════ */
function useApi(url) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!url) return;
    setLoading(true);
    setError(null);
    fetch(url)
      .then(r => r.json())
      .then(json => { setData(json); setLoading(false); })
      .catch(e => { setError(e.message); setLoading(false); });
  }, [url]);

  return { data, loading, error };
}

const formatDuration = (s) => {
  if (!s) return "--:--";
  return `${Math.floor(s/60)}:${String(Math.floor(s%60)).padStart(2,'0')}`;
};

/* ═══════════════════════════════════════════════════════════════════
   SHARED UI COMPONENTS
   ═══════════════════════════════════════════════════════════════════ */
const StatCard = ({ icon: Icon, label, value, sub, color }) => (
  <div style={{
    background: PALETTE.surface,
    border: `1px solid ${PALETTE.border}`,
    borderRadius: 14,
    padding: "22px 24px",
    display: "flex",
    alignItems: "center",
    gap: 18,
    transition: "box-shadow 0.25s ease, transform 0.2s ease",
    cursor: "default",
  }}
  onMouseEnter={e => { e.currentTarget.style.boxShadow = "0 8px 32px rgba(44,36,24,0.08)"; e.currentTarget.style.transform = "translateY(-2px)"; }}
  onMouseLeave={e => { e.currentTarget.style.boxShadow = "none"; e.currentTarget.style.transform = "translateY(0)"; }}
  >
    <div style={{
      width: 48, height: 48, borderRadius: 12,
      background: color || PALETTE.accentLight,
      display: "flex", alignItems: "center", justifyContent: "center",
      flexShrink: 0,
    }}>
      <Icon size={22} color={PALETTE.accent} strokeWidth={1.8} />
    </div>
    <div>
      <div style={{ fontSize: 13, color: PALETTE.textMuted, letterSpacing: "0.04em", textTransform: "uppercase", fontFamily: "'DM Sans', sans-serif" }}>{label}</div>
      <div style={{ fontSize: 28, fontWeight: 700, color: PALETTE.text, fontFamily: "'Instrument Serif', Georgia, serif", lineHeight: 1.2, marginTop: 2 }}>{value}</div>
      {sub && <div style={{ fontSize: 12, color: PALETTE.textSecondary, marginTop: 2 }}>{sub}</div>}
    </div>
  </div>
);

const SectionHeader = ({ title, subtitle, action }) => (
  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", marginBottom: 20 }}>
    <div>
      <h2 style={{ fontSize: 22, fontWeight: 700, color: PALETTE.text, fontFamily: "'Instrument Serif', Georgia, serif", margin: 0, lineHeight: 1.2 }}>{title}</h2>
      {subtitle && <p style={{ fontSize: 13, color: PALETTE.textSecondary, margin: "4px 0 0", fontFamily: "'DM Sans', sans-serif" }}>{subtitle}</p>}
    </div>
    {action}
  </div>
);

const ChartCard = ({ children, style = {} }) => (
  <div style={{
    background: PALETTE.surface,
    border: `1px solid ${PALETTE.border}`,
    borderRadius: 14,
    padding: 24,
    ...style,
  }}>
    {children}
  </div>
);

const Badge = ({ children, color = PALETTE.accent }) => (
  <span style={{
    display: "inline-block",
    fontSize: 11,
    fontWeight: 600,
    color: color,
    background: `${color}14`,
    border: `1px solid ${color}28`,
    borderRadius: 6,
    padding: "3px 10px",
    fontFamily: "'DM Sans', sans-serif",
    letterSpacing: "0.02em",
  }}>{children}</span>
);

const NavItem = ({ icon: Icon, label, active, onClick }) => (
  <button onClick={onClick} style={{
    display: "flex", alignItems: "center", gap: 12, width: "100%",
    padding: "11px 16px", border: "none", borderRadius: 10, cursor: "pointer",
    background: active ? PALETTE.accentLight : "transparent",
    color: active ? PALETTE.accentDark : PALETTE.textSecondary,
    fontWeight: active ? 600 : 500,
    fontSize: 14, fontFamily: "'DM Sans', sans-serif",
    transition: "all 0.2s ease",
    textAlign: "left",
  }}
  onMouseEnter={e => { if (!active) e.currentTarget.style.background = PALETTE.surfaceAlt; }}
  onMouseLeave={e => { if (!active) e.currentTarget.style.background = "transparent"; }}
  >
    <Icon size={18} strokeWidth={active ? 2 : 1.6} />
    <span>{label}</span>
  </button>
);

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null;
  return (
    <div style={{
      background: PALETTE.surface, border: `1px solid ${PALETTE.border}`,
      borderRadius: 10, padding: "12px 16px",
      boxShadow: "0 8px 24px rgba(44,36,24,0.12)",
      fontFamily: "'DM Sans', sans-serif", fontSize: 13,
    }}>
      <div style={{ fontWeight: 600, color: PALETTE.text, marginBottom: 6 }}>{label}</div>
      {payload.map((p, i) => (
        <div key={i} style={{ display: "flex", alignItems: "center", gap: 8, marginTop: 4 }}>
          <div style={{ width: 8, height: 8, borderRadius: "50%", background: p.color || PALETTE.accent }} />
          <span style={{ color: PALETTE.textSecondary }}>{p.name}:</span>
          <span style={{ fontWeight: 600, color: PALETTE.text }}>{typeof p.value === "number" ? p.value.toFixed(2) : p.value}</span>
        </div>
      ))}
    </div>
  );
};

const LoadingSpinner = () => (
  <div style={{ display: "flex", alignItems: "center", justifyContent: "center", padding: 48, color: PALETTE.textMuted, fontFamily: "'DM Sans', sans-serif", gap: 12 }}>
    <div style={{
      width: 24, height: 24, border: `3px solid ${PALETTE.border}`,
      borderTop: `3px solid ${PALETTE.accent}`, borderRadius: "50%",
      animation: "spin 0.8s linear infinite",
    }} />
    Loading from API...
    <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
  </div>
);

const ErrorMsg = ({ msg }) => (
  <div style={{ padding: 24, color: PALETTE.danger, fontFamily: "'DM Sans', sans-serif", background: `${PALETTE.danger}10`, borderRadius: 10, border: `1px solid ${PALETTE.danger}30` }}>
    Error: {msg} — Is the Flask backend running on port 5000?
  </div>
);

/* ═══════════════════════════════════════════════════════════════════
   PAGE: Dashboard Overview
   ═══════════════════════════════════════════════════════════════════ */
const DashboardPage = () => {
  const { data: overviewData, loading: ovLoading, error: ovError } = useApi(`${API_BASE}/dashboard/overview`);
  const { data: distData, loading: distLoading, error: distError } = useApi(`${API_BASE}/dashboard/distributions`);
  const { data: genreData, loading: genreLoading } = useApi(`${API_BASE}/genres`);
  const { data: tracksData, loading: tracksLoading } = useApi(`${API_BASE}/tracks?per_page=100&include_features=true`);

  const overview = overviewData?.data;
  const dist = distData?.data;
  const genres = genreData?.data || [];
  const tracks = tracksData?.data || [];

  // Build genre pie from genres API
  const genrePie = useMemo(() =>
    genres.slice(0, 8).map(g => ({ name: g.name, value: g.track_count })),
    [genres]
  );

  // Energy vs Brightness scatter from tracks with features
  const energyVsBrightness = useMemo(() =>
    tracks
      .filter(t => t.features)
      .map(t => ({
        name: t.title,
        energy: t.features.energy,
        brightness: t.features.brightness,
        artist: t.artist_name,
      })),
    [tracks]
  );

  // Tempo distribution from distributions API
  const tempoBuckets = useMemo(() => {
    if (!dist?.tempo) return [];
    return dist.tempo.map(b => ({ range: b.bucket, count: b.count }));
  }, [dist]);

  // Key distribution
  const keyDist = useMemo(() => {
    if (!dist?.key) return [];
    return dist.key;
  }, [dist]);

  if (ovLoading || distLoading) return <LoadingSpinner />;
  if (ovError) return <ErrorMsg msg={ovError} />;

  return (
    <div>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 16, marginBottom: 32 }}>
        <StatCard icon={Music} label="Total Tracks" value={overview?.total_tracks ?? "--"} sub={`${overview?.analyzed_tracks ?? 0} analyzed`} />
        <StatCard icon={Users} label="Artists" value={overview?.total_artists ?? "--"} sub={`${overview?.total_genres ?? 0} genres`} />
        <StatCard icon={Zap} label="Avg Tempo" value={overview?.avg_tempo ? `${overview.avg_tempo}` : "--"} sub="BPM across collection" />
        <StatCard icon={Volume2} label="Avg Loudness" value={overview?.avg_loudness ? `${overview.avg_loudness}` : "--"} sub="dB (RMS mean)" />
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20, marginBottom: 28 }}>
        <ChartCard>
          <SectionHeader title="Tempo Distribution" subtitle="Tracks grouped by BPM range" />
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={tempoBuckets}>
              <CartesianGrid strokeDasharray="3 3" stroke={PALETTE.borderLight} />
              <XAxis dataKey="range" tick={{ fontSize: 11, fill: PALETTE.textMuted }} />
              <YAxis tick={{ fontSize: 11, fill: PALETTE.textMuted }} allowDecimals={false} />
              <Tooltip content={<CustomTooltip />} />
              <Bar dataKey="count" fill={PALETTE.chart1} radius={[6,6,0,0]} name="Tracks" />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard>
          <SectionHeader title="Key Distribution" subtitle="Musical key frequency across all tracks" />
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={keyDist}>
              <CartesianGrid strokeDasharray="3 3" stroke={PALETTE.borderLight} />
              <XAxis dataKey="key" tick={{ fontSize: 11, fill: PALETTE.textMuted }} />
              <YAxis tick={{ fontSize: 11, fill: PALETTE.textMuted }} allowDecimals={false} />
              <Tooltip content={<CustomTooltip />} />
              <Bar dataKey="count" fill={PALETTE.chart2} radius={[6,6,0,0]} name="Tracks" />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "2fr 1fr", gap: 20 }}>
        <ChartCard>
          <SectionHeader title="Energy vs. Brightness" subtitle="Scatter analysis of timbral characteristics" />
          {tracksLoading ? <LoadingSpinner /> : (
            <ResponsiveContainer width="100%" height={300}>
              <ScatterChart margin={{ top: 10, right: 20, bottom: 10, left: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke={PALETTE.borderLight} />
                <XAxis type="number" dataKey="energy" name="Energy" tick={{ fontSize: 11, fill: PALETTE.textMuted }} label={{ value: "Energy", position: "bottom", offset: -2, fontSize: 12, fill: PALETTE.textSecondary }} />
                <YAxis type="number" dataKey="brightness" name="Brightness" tick={{ fontSize: 11, fill: PALETTE.textMuted }} label={{ value: "Brightness", angle: -90, position: "insideLeft", fontSize: 12, fill: PALETTE.textSecondary }} />
                <Tooltip content={({ active, payload }) => {
                  if (!active || !payload?.length) return null;
                  const d = payload[0].payload;
                  return (
                    <div style={{ background: PALETTE.surface, border: `1px solid ${PALETTE.border}`, borderRadius: 10, padding: "12px 16px", boxShadow: "0 8px 24px rgba(44,36,24,0.12)", fontFamily: "'DM Sans', sans-serif", fontSize: 13 }}>
                      <div style={{ fontWeight: 600, color: PALETTE.text }}>{d.name}</div>
                      <div style={{ color: PALETTE.textSecondary, fontSize: 12 }}>{d.artist}</div>
                      <div style={{ marginTop: 6, color: PALETTE.textSecondary }}>Energy: <strong style={{ color: PALETTE.text }}>{(d.energy || 0).toFixed(4)}</strong></div>
                      <div style={{ color: PALETTE.textSecondary }}>Brightness: <strong style={{ color: PALETTE.text }}>{(d.brightness || 0).toFixed(4)}</strong></div>
                    </div>
                  );
                }} />
                <Scatter data={energyVsBrightness} fill={PALETTE.chart4} fillOpacity={0.7} r={6} />
              </ScatterChart>
            </ResponsiveContainer>
          )}
        </ChartCard>

        <ChartCard>
          <SectionHeader title="Genre Breakdown" subtitle="Track count by genre" />
          {genreLoading ? <LoadingSpinner /> : (
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie data={genrePie} cx="50%" cy="50%" innerRadius={55} outerRadius={100} paddingAngle={3} dataKey="value" stroke="none">
                  {genrePie.map((_, i) => <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />)}
                </Pie>
                <Tooltip content={<CustomTooltip />} />
                <Legend iconType="circle" iconSize={8} wrapperStyle={{ fontSize: 12, fontFamily: "'DM Sans', sans-serif" }} />
              </PieChart>
            </ResponsiveContainer>
          )}
        </ChartCard>
      </div>
    </div>
  );
};

/* ═══════════════════════════════════════════════════════════════════
   PAGE: Track Library
   ═══════════════════════════════════════════════════════════════════ */
const TracksPage = ({ onSelectTrack, onAddTrack }) => {
  const [search, setSearch] = useState("");
  const [genreFilter, setGenreFilter] = useState("All");
  const [keyFilter, setKeyFilter] = useState("Any");
  const [modeFilter, setModeFilter] = useState("Any");
  const [analyzedOnly, setAnalyzedOnly] = useState(false);
  const [tempoMin, setTempoMin] = useState("");
  const [tempoMax, setTempoMax] = useState("");
  const [showFilters, setShowFilters] = useState(false);
  const [sortBy, setSortBy] = useState("title");

  const { data, loading, error } = useApi(`${API_BASE}/tracks?per_page=100&include_features=true`);
  const tracks = data?.data || [];

  const allGenres = useMemo(() =>
    ["All", ...new Set(tracks.flatMap(t => t.genres || []))].sort(),
    [tracks]
  );

  const filtered = useMemo(() => {
    let list = [...tracks];
    if (search) list = list.filter(t =>
      t.title.toLowerCase().includes(search.toLowerCase()) ||
      (t.artist_name || "").toLowerCase().includes(search.toLowerCase())
    );
    if (genreFilter !== "All") list = list.filter(t => (t.genres || []).includes(genreFilter));
    if (analyzedOnly) list = list.filter(t => t.is_analyzed);
    if (keyFilter !== "Any") list = list.filter(t => {
      const k = t.features?.key;
      return k !== undefined && k !== null && KEY_NAMES[k] === keyFilter;
    });
    if (modeFilter !== "Any") list = list.filter(t => {
      const m = t.features?.mode;
      return m !== undefined && ((modeFilter === "Major" && m === 1) || (modeFilter === "Minor" && m === 0));
    });
    if (tempoMin !== "") list = list.filter(t => (t.features?.tempo || 0) >= Number(tempoMin));
    if (tempoMax !== "") list = list.filter(t => (t.features?.tempo || 0) <= Number(tempoMax));
    list.sort((a, b) => {
      if (sortBy === "title") return a.title.localeCompare(b.title);
      if (sortBy === "tempo") return (b.features?.tempo || 0) - (a.features?.tempo || 0);
      if (sortBy === "loudness") return (b.features?.loudness_mean || 0) - (a.features?.loudness_mean || 0);
      if (sortBy === "energy") return (b.features?.energy || 0) - (a.features?.energy || 0);
      return 0;
    });
    return list;
  }, [tracks, search, genreFilter, analyzedOnly, keyFilter, modeFilter, tempoMin, tempoMax, sortBy]);

  const activeFilterCount = [
    genreFilter !== "All", keyFilter !== "Any", modeFilter !== "Any",
    analyzedOnly, tempoMin !== "", tempoMax !== "",
  ].filter(Boolean).length;

  if (loading) return <LoadingSpinner />;
  if (error) return <ErrorMsg msg={error} />;

  const inputStyle = {
    padding: "10px 14px", border: `1px solid ${PALETTE.border}`, borderRadius: 10,
    fontSize: 14, fontFamily: "'DM Sans', sans-serif", background: PALETTE.surface,
    color: PALETTE.text, outline: "none",
  };

  return (
    <div>
      <div style={{ display: "flex", gap: 12, marginBottom: showFilters ? 12 : 24 }}>
        <div style={{ flex: 1, position: "relative" }}>
          <Search size={16} color={PALETTE.textMuted} style={{ position: "absolute", left: 14, top: 13 }} />
          <input
            value={search} onChange={e => setSearch(e.target.value)}
            placeholder="Search tracks or artists..."
            style={{
              width: "100%", padding: "10px 14px 10px 40px",
              border: `1px solid ${PALETTE.border}`, borderRadius: 10,
              fontSize: 14, fontFamily: "'DM Sans', sans-serif",
              background: PALETTE.surface, color: PALETTE.text,
              outline: "none", boxSizing: "border-box",
            }}
          />
        </div>
        <select value={genreFilter} onChange={e => setGenreFilter(e.target.value)} style={{ ...inputStyle, cursor: "pointer", minWidth: 130 }}>
          {allGenres.map(g => <option key={g} value={g}>{g}</option>)}
        </select>
        <select value={sortBy} onChange={e => setSortBy(e.target.value)} style={{ ...inputStyle, cursor: "pointer", minWidth: 130 }}>
          <option value="title">Sort: Title</option>
          <option value="tempo">Sort: Tempo ↓</option>
          <option value="loudness">Sort: Loudness ↓</option>
          <option value="energy">Sort: Energy ↓</option>
        </select>
        <button onClick={() => setShowFilters(v => !v)} style={{
          display: "flex", alignItems: "center", gap: 8, padding: "10px 16px",
          border: `1px solid ${showFilters || activeFilterCount > 0 ? PALETTE.accent : PALETTE.border}`,
          borderRadius: 10, background: showFilters ? PALETTE.accentLight : PALETTE.surface,
          color: showFilters ? PALETTE.accentDark : PALETTE.textSecondary,
          fontSize: 14, fontFamily: "'DM Sans', sans-serif", cursor: "pointer", fontWeight: 500,
        }}>
          <Filter size={15} />
          Filters {activeFilterCount > 0 && <span style={{ background: PALETTE.accent, color: "#fff", borderRadius: 10, fontSize: 11, padding: "1px 7px", fontWeight: 700 }}>{activeFilterCount}</span>}
        </button>
        <button onClick={onAddTrack} style={{
          display: "flex", alignItems: "center", gap: 8, padding: "10px 16px",
          border: `1px solid ${PALETTE.accent}`, borderRadius: 10,
          background: PALETTE.accent, color: "#fff",
          fontSize: 14, fontFamily: "'DM Sans', sans-serif", cursor: "pointer", fontWeight: 600,
        }}>
          <Plus size={15} /> Import from iTunes
        </button>
      </div>

      {showFilters && (
        <div style={{ display: "flex", gap: 12, marginBottom: 20, padding: "16px 18px", background: PALETTE.surfaceAlt, borderRadius: 12, border: `1px solid ${PALETTE.border}`, flexWrap: "wrap", alignItems: "center" }}>
          <div style={{ fontSize: 12, fontWeight: 700, color: PALETTE.textMuted, textTransform: "uppercase", letterSpacing: "0.06em", marginRight: 4 }}>Advanced Filters</div>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <span style={{ fontSize: 13, color: PALETTE.textSecondary, fontFamily: "'DM Sans', sans-serif" }}>Tempo:</span>
            <input type="number" placeholder="Min BPM" value={tempoMin} onChange={e => setTempoMin(e.target.value)}
              style={{ ...inputStyle, padding: "7px 10px", width: 90, fontSize: 13 }} />
            <span style={{ color: PALETTE.textMuted }}>–</span>
            <input type="number" placeholder="Max BPM" value={tempoMax} onChange={e => setTempoMax(e.target.value)}
              style={{ ...inputStyle, padding: "7px 10px", width: 90, fontSize: 13 }} />
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <span style={{ fontSize: 13, color: PALETTE.textSecondary, fontFamily: "'DM Sans', sans-serif" }}>Key:</span>
            <select value={keyFilter} onChange={e => setKeyFilter(e.target.value)} style={{ ...inputStyle, padding: "7px 10px", fontSize: 13, cursor: "pointer" }}>
              <option value="Any">Any Key</option>
              {KEY_NAMES.map(k => <option key={k} value={k}>{k}</option>)}
            </select>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <span style={{ fontSize: 13, color: PALETTE.textSecondary, fontFamily: "'DM Sans', sans-serif" }}>Mode:</span>
            <select value={modeFilter} onChange={e => setModeFilter(e.target.value)} style={{ ...inputStyle, padding: "7px 10px", fontSize: 13, cursor: "pointer" }}>
              <option value="Any">Any</option>
              <option value="Major">Major</option>
              <option value="Minor">Minor</option>
            </select>
          </div>
          <label style={{ display: "flex", alignItems: "center", gap: 8, cursor: "pointer", fontSize: 13, color: PALETTE.textSecondary, fontFamily: "'DM Sans', sans-serif" }}>
            <input type="checkbox" checked={analyzedOnly} onChange={e => setAnalyzedOnly(e.target.checked)} style={{ accentColor: PALETTE.accent, width: 16, height: 16 }} />
            Analyzed only
          </label>
          <button onClick={() => { setKeyFilter("Any"); setModeFilter("Any"); setTempoMin(""); setTempoMax(""); setAnalyzedOnly(false); setGenreFilter("All"); }}
            style={{ marginLeft: "auto", fontSize: 12, color: PALETTE.danger, background: "none", border: "none", cursor: "pointer", fontFamily: "'DM Sans', sans-serif", fontWeight: 600 }}>
            Clear all
          </button>
        </div>
      )}
      <div style={{ fontSize: 13, color: PALETTE.textMuted, fontFamily: "'DM Sans', sans-serif", marginBottom: 12 }}>
        Showing {filtered.length} of {tracks.length} tracks
      </div>

      <div style={{ background: PALETTE.surface, border: `1px solid ${PALETTE.border}`, borderRadius: 14, overflow: "hidden" }}>
        <table style={{ width: "100%", borderCollapse: "collapse", fontFamily: "'DM Sans', sans-serif" }}>
          <thead>
            <tr style={{ borderBottom: `2px solid ${PALETTE.border}` }}>
              {["Track","Artist","Album","Duration","Tempo","Key","Loudness","Energy"].map(h => (
                <th key={h} style={{ padding: "14px 16px", textAlign: "left", fontSize: 11, fontWeight: 700, color: PALETTE.textMuted, textTransform: "uppercase", letterSpacing: "0.06em" }}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {filtered.map(t => {
              const f = t.features || {};
              const keyStr = f.key !== undefined && f.key !== null
                ? `${KEY_NAMES[f.key]} ${f.mode ? "maj" : "min"}`
                : "--";
              return (
                <tr key={t.id}
                  onClick={() => onSelectTrack(t)}
                  style={{ borderBottom: `1px solid ${PALETTE.borderLight}`, cursor: "pointer", transition: "background 0.15s ease" }}
                  onMouseEnter={e => e.currentTarget.style.background = PALETTE.surfaceAlt}
                  onMouseLeave={e => e.currentTarget.style.background = "transparent"}
                >
                  <td style={{ padding: "14px 16px" }}>
                    <div style={{ fontWeight: 600, color: PALETTE.text, fontSize: 14 }}>{t.title}</div>
                    <div style={{ display: "flex", gap: 4, marginTop: 4 }}>{(t.genres || []).slice(0,2).map(g => <Badge key={g}>{g}</Badge>)}</div>
                  </td>
                  <td style={{ padding: "14px 16px", color: PALETTE.textSecondary, fontSize: 13 }}>{t.artist_name}</td>
                  <td style={{ padding: "14px 16px", color: PALETTE.textSecondary, fontSize: 13 }}>{t.album_title || "--"}</td>
                  <td style={{ padding: "14px 16px", color: PALETTE.textSecondary, fontSize: 13, fontVariantNumeric: "tabular-nums" }}>{formatDuration(t.duration_seconds)}</td>
                  <td style={{ padding: "14px 16px", fontWeight: 600, color: PALETTE.text, fontSize: 13, fontVariantNumeric: "tabular-nums" }}>{f.tempo ? f.tempo.toFixed(1) : "--"}</td>
                  <td style={{ padding: "14px 16px", fontSize: 13, color: PALETTE.text }}>{keyStr}</td>
                  <td style={{ padding: "14px 16px", fontSize: 13, fontVariantNumeric: "tabular-nums", color: PALETTE.text }}>{f.loudness_mean ? `${f.loudness_mean.toFixed(1)} dB` : "--"}</td>
                  <td style={{ padding: "14px 16px" }}>
                    {f.energy !== undefined ? (
                      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                        <div style={{ flex: 1, height: 6, background: PALETTE.surfaceAlt, borderRadius: 3, overflow: "hidden" }}>
                          <div style={{ height: "100%", width: `${Math.min((f.energy || 0) * 1000, 100)}%`, background: `linear-gradient(90deg, ${PALETTE.chart5}, ${PALETTE.chart1})`, borderRadius: 3 }} />
                        </div>
                        <span style={{ fontSize: 12, color: PALETTE.textMuted, fontVariantNumeric: "tabular-nums", minWidth: 42 }}>{(f.energy || 0).toFixed(3)}</span>
                      </div>
                    ) : "--"}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
        {filtered.length === 0 && (
          <div style={{ padding: 48, textAlign: "center", color: PALETTE.textMuted, fontFamily: "'DM Sans', sans-serif" }}>No tracks match your filters.</div>
        )}
      </div>
    </div>
  );
};

/* ═══════════════════════════════════════════════════════════════════
   PAGE: Track Detail
   ═══════════════════════════════════════════════════════════════════ */
const TrackDetailPage = ({ track, onBack }) => {
  const [analyzeStatus, setAnalyzeStatus] = useState(null); // null | "loading" | "done" | "error"
  const [analyzeMsg, setAnalyzeMsg] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);

  const { data, loading } = useApi(track ? `${API_BASE}/tracks/${track.id}?_r=${refreshKey}` : null);
  const { data: allTracksData } = useApi(`${API_BASE}/dashboard/overview`);

  const t = data?.data || track;
  const f = t?.features || {};
  const overview = allTracksData?.data;

  const handleAnalyze = async () => {
    setAnalyzeStatus("loading");
    setAnalyzeMsg("");
    try {
      const res = await fetch(`${API_BASE}/tracks/${track.id}/analyze`, { method: "POST" });
      const json = await res.json();
      if (!res.ok) throw new Error(json.error || "Analysis failed");
      setAnalyzeStatus("done");
      setAnalyzeMsg("Analysis complete — features updated!");
      setRefreshKey(k => k + 1);
    } catch (e) {
      setAnalyzeStatus("error");
      setAnalyzeMsg(e.message);
    }
  };

  if (loading) return <LoadingSpinner />;
  if (!t) return null;

  const radarData = [
    { feature: "Tempo", value: Math.min((f.tempo || 0) / 200, 1), fullMark: 1 },
    { feature: "Energy", value: Math.min((f.energy || 0) / 0.1, 1), fullMark: 1 },
    { feature: "Brightness", value: Math.min((f.brightness || 0) / 0.4, 1), fullMark: 1 },
    { feature: "Warmth", value: Math.min((f.warmth || 0) / 0.6, 1), fullMark: 1 },
    { feature: "Dynamics", value: Math.min((f.dynamic_range || 0) / 50, 1), fullMark: 1 },
    { feature: "Beat Str.", value: Math.min((f.beat_strength || 0) / 3, 1), fullMark: 1 },
  ];

  const keyStr = f.key !== undefined && f.key !== null
    ? `${KEY_NAMES[f.key]} ${f.mode ? "major" : "minor"}`
    : f.key_name || "--";

  const featureCards = [
    { icon: Activity, label: "Tempo", value: f.tempo ? `${f.tempo.toFixed(1)} BPM` : "--", color: PALETTE.chart1 },
    { icon: Music, label: "Key", value: keyStr, color: PALETTE.chart2 },
    { icon: Volume2, label: "Loudness", value: f.loudness_mean ? `${f.loudness_mean.toFixed(1)} dB` : "--", color: PALETTE.chart3 },
    { icon: Zap, label: "Energy", value: f.energy !== undefined ? f.energy.toFixed(4) : "--", color: PALETTE.chart4 },
    { icon: Sun, label: "Brightness", value: f.brightness !== undefined ? f.brightness.toFixed(4) : "--", color: PALETTE.chart5 },
    { icon: Thermometer, label: "Warmth", value: f.warmth !== undefined ? f.warmth.toFixed(4) : "--", color: PALETTE.chart6 },
  ];

  const compData = overview ? [
    { feature: "Tempo", track: f.tempo || 0, average: overview.avg_tempo || 0 },
    { feature: "Loudness", track: Math.abs(f.loudness_mean || 0), average: Math.abs(overview.avg_loudness || 0) },
    { feature: "Energy", track: (f.energy || 0) * 1000, average: (overview.avg_energy || 0) * 1000 },
    { feature: "Brightness", track: (f.brightness || 0) * 100, average: 0 },
  ] : [];

  return (
    <div>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 20 }}>
        <button onClick={onBack} style={{
          background: "none", border: "none", color: PALETTE.accent, fontSize: 14,
          fontFamily: "'DM Sans', sans-serif", cursor: "pointer", padding: 0,
          display: "flex", alignItems: "center", gap: 6, fontWeight: 600,
        }}>
          <ChevronRight size={16} style={{ transform: "rotate(180deg)" }} /> Back to Library
        </button>
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          {analyzeMsg && (
            <span style={{ fontSize: 13, color: analyzeStatus === "done" ? PALETTE.success : PALETTE.danger, fontFamily: "'DM Sans', sans-serif", display: "flex", alignItems: "center", gap: 6 }}>
              {analyzeStatus === "done" ? <CheckCircle size={15} /> : <XCircle size={15} />} {analyzeMsg}
            </span>
          )}
          <button onClick={handleAnalyze} disabled={analyzeStatus === "loading"} style={{
            display: "flex", alignItems: "center", gap: 8,
            padding: "9px 18px", borderRadius: 10,
            border: `1px solid ${t?.is_analyzed ? PALETTE.border : PALETTE.accent}`,
            background: t?.is_analyzed ? PALETTE.surface : PALETTE.accent,
            color: t?.is_analyzed ? PALETTE.textSecondary : "#fff",
            fontSize: 13, fontFamily: "'DM Sans', sans-serif", cursor: "pointer", fontWeight: 600,
            opacity: analyzeStatus === "loading" ? 0.7 : 1,
          }}>
            <RefreshCw size={14} style={{ animation: analyzeStatus === "loading" ? "spin 0.8s linear infinite" : "none" }} />
            {analyzeStatus === "loading" ? "Analyzing..." : t?.is_analyzed ? "Re-analyze" : "Analyze Track"}
          </button>
        </div>
      </div>

      <div style={{ display: "flex", gap: 24, marginBottom: 28 }}>
        <div style={{
          width: 140, height: 140, borderRadius: 16,
          background: `linear-gradient(135deg, ${PALETTE.chart1}22, ${PALETTE.chart2}22, ${PALETTE.chart4}22)`,
          display: "flex", alignItems: "center", justifyContent: "center",
          border: `1px solid ${PALETTE.border}`, flexShrink: 0,
        }}>
          <Disc3 size={52} color={PALETTE.accent} strokeWidth={1.2} />
        </div>
        <div style={{ flex: 1 }}>
          <h1 style={{ fontSize: 32, fontWeight: 700, color: PALETTE.text, fontFamily: "'Instrument Serif', Georgia, serif", margin: 0 }}>{t.title}</h1>
          <p style={{ fontSize: 16, color: PALETTE.textSecondary, margin: "6px 0 12px", fontFamily: "'DM Sans', sans-serif" }}>
            {t.artist_name} — {t.album_title || "Unknown Album"} ({t.release_year || "?"})
          </p>
          <div style={{ display: "flex", gap: 8 }}>
            {(t.genres || []).map(g => <Badge key={g}>{g}</Badge>)}
            <Badge color={PALETTE.success}>{formatDuration(t.duration_seconds)}</Badge>
          </div>
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(6, 1fr)", gap: 12, marginBottom: 28 }}>
        {featureCards.map(fc => (
          <div key={fc.label} style={{
            background: PALETTE.surface, border: `1px solid ${PALETTE.border}`,
            borderRadius: 12, padding: "16px 14px", textAlign: "center",
          }}>
            <fc.icon size={20} color={fc.color} strokeWidth={1.6} />
            <div style={{ fontSize: 11, color: PALETTE.textMuted, marginTop: 8, fontFamily: "'DM Sans', sans-serif", textTransform: "uppercase", letterSpacing: "0.04em" }}>{fc.label}</div>
            <div style={{ fontSize: 18, fontWeight: 700, color: PALETTE.text, fontFamily: "'Instrument Serif', Georgia, serif", marginTop: 4 }}>{fc.value}</div>
          </div>
        ))}
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20 }}>
        <ChartCard>
          <SectionHeader title="Feature Radar" subtitle="Normalized feature profile" />
          <ResponsiveContainer width="100%" height={320}>
            <RadarChart data={radarData}>
              <PolarGrid stroke={PALETTE.borderLight} />
              <PolarAngleAxis dataKey="feature" tick={{ fontSize: 12, fill: PALETTE.textSecondary, fontFamily: "'DM Sans', sans-serif" }} />
              <PolarRadiusAxis angle={30} domain={[0, 1]} tick={false} axisLine={false} />
              <Radar name="Features" dataKey="value" stroke={PALETTE.accent} fill={PALETTE.accent} fillOpacity={0.2} strokeWidth={2} dot={{ r: 4, fill: PALETTE.accent }} />
            </RadarChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard>
          <SectionHeader title="Feature vs. Collection Average" subtitle="Compared to all analyzed tracks" />
          <ResponsiveContainer width="100%" height={320}>
            <BarChart data={compData} layout="vertical" margin={{ left: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke={PALETTE.borderLight} />
              <XAxis type="number" tick={{ fontSize: 11, fill: PALETTE.textMuted }} />
              <YAxis type="category" dataKey="feature" tick={{ fontSize: 12, fill: PALETTE.textSecondary }} width={80} />
              <Tooltip content={<CustomTooltip />} />
              <Legend iconType="circle" iconSize={8} wrapperStyle={{ fontSize: 12 }} />
              <Bar dataKey="track" fill={PALETTE.chart1} name="This Track" radius={[0,6,6,0]} barSize={14} />
              <Bar dataKey="average" fill={PALETTE.chart2} name="Collection Avg" radius={[0,6,6,0]} barSize={14} />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>
    </div>
  );
};

/* ═══════════════════════════════════════════════════════════════════
   PAGE: Artist Profiles
   ═══════════════════════════════════════════════════════════════════ */
const ArtistsPage = () => {
  const [selected, setSelected] = useState(null);
  const { data, loading, error } = useApi(`${API_BASE}/artists`);
  const artists = data?.data || [];

  const [profileData, setProfileData] = useState(null);
  const [profileLoading, setProfileLoading] = useState(false);
  const [artistTracks, setArtistTracks] = useState([]);

  useEffect(() => {
    if (!selected) { setProfileData(null); setArtistTracks([]); return; }
    setProfileLoading(true);
    Promise.all([
      fetch(`${API_BASE}/artists/${selected}/profile`).then(r => r.json()),
      fetch(`${API_BASE}/tracks?artist_id=${selected}&per_page=50&include_features=true`).then(r => r.json()),
    ]).then(([profile, tracks]) => {
      setProfileData(profile.data || null);
      setArtistTracks(tracks.data || []);
      setProfileLoading(false);
    }).catch(() => setProfileLoading(false));
  }, [selected]);

  if (loading) return <LoadingSpinner />;
  if (error) return <ErrorMsg msg={error} />;

  const detail = selected ? artists.find(a => a.id === selected) : null;

  if (detail && profileData) {
    const radarData = [
      { feature: "Tempo", value: Math.min((profileData.avg_tempo || 0) / 200, 1) },
      { feature: "Energy", value: Math.min((profileData.avg_energy || 0) / 0.1, 1) },
      { feature: "Brightness", value: Math.min((profileData.avg_brightness || 0) / 0.4, 1) },
      { feature: "Warmth", value: Math.min((profileData.avg_warmth || 0) / 0.6, 1) },
      { feature: "Loudness", value: Math.min(Math.abs(profileData.avg_loudness || 0) / 25, 1) },
    ];

    const trackChartData = artistTracks
      .filter(t => t.features)
      .map(t => ({
        name: t.title.length > 15 ? t.title.slice(0,15)+'…' : t.title,
        tempo: t.features.tempo || 0,
        energy: (t.features.energy || 0) * 1000,
      }));

    return (
      <div>
        <button onClick={() => setSelected(null)} style={{
          background: "none", border: "none", color: PALETTE.accent, fontSize: 14,
          fontFamily: "'DM Sans', sans-serif", cursor: "pointer", padding: 0, marginBottom: 20,
          display: "flex", alignItems: "center", gap: 6, fontWeight: 600,
        }}>
          <ChevronRight size={16} style={{ transform: "rotate(180deg)" }} /> All Artists
        </button>
        {profileLoading ? <LoadingSpinner /> : (
          <>
            <div style={{ display: "flex", gap: 20, marginBottom: 28 }}>
              <div style={{
                width: 100, height: 100, borderRadius: 50,
                background: `linear-gradient(135deg, ${PALETTE.chart1}, ${PALETTE.chart2})`,
                display: "flex", alignItems: "center", justifyContent: "center",
                color: "#fff", fontSize: 32, fontWeight: 700, fontFamily: "'Instrument Serif', Georgia, serif",
              }}>
                {detail.name.charAt(0)}
              </div>
              <div>
                <h1 style={{ fontSize: 28, fontFamily: "'Instrument Serif', Georgia, serif", color: PALETTE.text, margin: 0 }}>{detail.name}</h1>
                <p style={{ color: PALETTE.textSecondary, fontFamily: "'DM Sans', sans-serif", margin: "4px 0 10px" }}>
                  {detail.country} — {detail.track_count} tracks analyzed
                </p>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(4,auto)", gap: 16, marginTop: 8 }}>
                  {[
                    { l: "Avg Tempo", v: profileData.avg_tempo ? `${profileData.avg_tempo.toFixed(1)} BPM` : "--" },
                    { l: "Avg Energy", v: profileData.avg_energy ? profileData.avg_energy.toFixed(4) : "--" },
                    { l: "Avg Loudness", v: profileData.avg_loudness ? `${profileData.avg_loudness.toFixed(1)} dB` : "--" },
                    { l: "Avg Warmth", v: profileData.avg_warmth ? profileData.avg_warmth.toFixed(3) : "--" },
                  ].map(item => (
                    <div key={item.l} style={{ fontSize: 12, fontFamily: "'DM Sans', sans-serif" }}>
                      <span style={{ color: PALETTE.textMuted }}>{item.l}</span>
                      <div style={{ fontWeight: 600, color: PALETTE.text, marginTop: 2 }}>{item.v}</div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20 }}>
              <ChartCard>
                <SectionHeader title="Style Profile" subtitle="Normalized average features" />
                <ResponsiveContainer width="100%" height={300}>
                  <RadarChart data={radarData}>
                    <PolarGrid stroke={PALETTE.borderLight} />
                    <PolarAngleAxis dataKey="feature" tick={{ fontSize: 12, fill: PALETTE.textSecondary }} />
                    <PolarRadiusAxis domain={[0, 1]} tick={false} axisLine={false} />
                    <Radar dataKey="value" stroke={PALETTE.accent} fill={PALETTE.accent} fillOpacity={0.2} strokeWidth={2} dot={{ r: 4, fill: PALETTE.accent }} />
                  </RadarChart>
                </ResponsiveContainer>
              </ChartCard>
              <ChartCard>
                <SectionHeader title="Track Features" subtitle="Per-track tempo and energy" />
                <ResponsiveContainer width="100%" height={300}>
                  <BarChart data={trackChartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke={PALETTE.borderLight} />
                    <XAxis dataKey="name" tick={{ fontSize: 10, fill: PALETTE.textMuted }} angle={-20} textAnchor="end" height={60} />
                    <YAxis yAxisId="left" tick={{ fontSize: 11, fill: PALETTE.textMuted }} />
                    <YAxis yAxisId="right" orientation="right" tick={{ fontSize: 11, fill: PALETTE.textMuted }} />
                    <Tooltip content={<CustomTooltip />} />
                    <Legend iconType="circle" iconSize={8} wrapperStyle={{ fontSize: 12 }} />
                    <Bar yAxisId="left" dataKey="tempo" fill={PALETTE.chart1} name="Tempo (BPM)" radius={[4,4,0,0]} />
                    <Bar yAxisId="right" dataKey="energy" fill={PALETTE.chart3} name="Energy (×1000)" radius={[4,4,0,0]} />
                  </BarChart>
                </ResponsiveContainer>
              </ChartCard>
            </div>
          </>
        )}
      </div>
    );
  }

  return (
    <div>
      <SectionHeader title="Artist Profiles" subtitle="Style profiles computed from analyzed tracks" />
      <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 16 }}>
        {artists.map((a, idx) => (
          <div key={a.id} onClick={() => setSelected(a.id)} style={{
            background: PALETTE.surface, border: `1px solid ${PALETTE.border}`, borderRadius: 14,
            padding: 22, cursor: "pointer", transition: "all 0.2s ease",
          }}
          onMouseEnter={e => { e.currentTarget.style.boxShadow = "0 8px 32px rgba(44,36,24,0.08)"; e.currentTarget.style.transform = "translateY(-2px)"; }}
          onMouseLeave={e => { e.currentTarget.style.boxShadow = "none"; e.currentTarget.style.transform = "translateY(0)"; }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: 14, marginBottom: 16 }}>
              <div style={{
                width: 48, height: 48, borderRadius: 24,
                background: `linear-gradient(135deg, ${CHART_COLORS[idx % CHART_COLORS.length]}, ${CHART_COLORS[(idx+2) % CHART_COLORS.length]})`,
                display: "flex", alignItems: "center", justifyContent: "center",
                color: "#fff", fontSize: 18, fontWeight: 700, fontFamily: "'Instrument Serif', Georgia, serif",
              }}>{a.name.charAt(0)}</div>
              <div>
                <div style={{ fontWeight: 700, fontSize: 16, color: PALETTE.text, fontFamily: "'Instrument Serif', Georgia, serif" }}>{a.name}</div>
                <div style={{ fontSize: 12, color: PALETTE.textMuted }}>{a.country} — {a.track_count} tracks</div>
              </div>
            </div>
            <div style={{ fontSize: 12, color: PALETTE.textSecondary, fontFamily: "'DM Sans', sans-serif" }}>
              {a.analyzed_count} analyzed — click to view profile
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

/* ═══════════════════════════════════════════════════════════════════
   PAGE: Comparison
   ═══════════════════════════════════════════════════════════════════ */
const ComparisonPage = () => {
  const { data, loading, error } = useApi(`${API_BASE}/tracks?per_page=100&include_features=true`);
  const allTracks = data?.data || [];

  const [selectedIds, setSelectedIds] = useState([]);

  // Default to first 4 tracks once loaded
  useEffect(() => {
    if (allTracks.length > 0 && selectedIds.length === 0) {
      setSelectedIds(allTracks.slice(0, 4).map(t => t.id));
    }
  }, [allTracks]);

  const toggle = (id) => {
    setSelectedIds(prev => prev.includes(id) ? prev.filter(x => x !== id) : prev.length < 6 ? [...prev, id] : prev);
  };

  const selectedTracks = useMemo(() => allTracks.filter(t => selectedIds.includes(t.id)), [allTracks, selectedIds]);

  const radarData = useMemo(() => {
    const features = ["Tempo", "Energy", "Brightness", "Warmth", "Beat Str.", "Dynamics"];
    return features.map(feat => {
      const point = { feature: feat };
      selectedTracks.forEach(t => {
        const f = t.features || {};
        const vals = {
          "Tempo": Math.min((f.tempo || 0) / 200, 1),
          "Energy": Math.min((f.energy || 0) / 0.1, 1),
          "Brightness": Math.min((f.brightness || 0) / 0.4, 1),
          "Warmth": Math.min((f.warmth || 0) / 0.6, 1),
          "Beat Str.": Math.min((f.beat_strength || 0) / 3, 1),
          "Dynamics": Math.min((f.dynamic_range || 0) / 50, 1),
        };
        point[t.title] = vals[feat] || 0;
      });
      return point;
    });
  }, [selectedTracks]);

  if (loading) return <LoadingSpinner />;
  if (error) return <ErrorMsg msg={error} />;

  return (
    <div>
      <SectionHeader title="Track Comparison" subtitle="Select up to 6 tracks for side-by-side analysis" />

      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 20 }}>
        {allTracks.map(t => (
          <button key={t.id} onClick={() => toggle(t.id)} style={{
            padding: "6px 14px", borderRadius: 8, border: `1px solid ${selectedIds.includes(t.id) ? PALETTE.accent : PALETTE.border}`,
            background: selectedIds.includes(t.id) ? PALETTE.accentLight : PALETTE.surface,
            color: selectedIds.includes(t.id) ? PALETTE.accentDark : PALETTE.textSecondary,
            fontSize: 12, fontFamily: "'DM Sans', sans-serif", cursor: "pointer",
            fontWeight: selectedIds.includes(t.id) ? 600 : 400, transition: "all 0.15s ease",
          }}>{t.title}</button>
        ))}
      </div>

      {selectedTracks.length >= 2 && (
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20, marginBottom: 20 }}>
          <ChartCard>
            <SectionHeader title="Feature Radar Overlay" subtitle="Normalized feature comparison" />
            <ResponsiveContainer width="100%" height={350}>
              <RadarChart data={radarData}>
                <PolarGrid stroke={PALETTE.borderLight} />
                <PolarAngleAxis dataKey="feature" tick={{ fontSize: 12, fill: PALETTE.textSecondary }} />
                <PolarRadiusAxis domain={[0, 1]} tick={false} axisLine={false} />
                {selectedTracks.map((t, i) => (
                  <Radar key={t.id} name={t.title} dataKey={t.title} stroke={CHART_COLORS[i % CHART_COLORS.length]} fill={CHART_COLORS[i % CHART_COLORS.length]} fillOpacity={0.08} strokeWidth={2} dot={{ r: 3 }} />
                ))}
                <Legend iconType="circle" iconSize={8} wrapperStyle={{ fontSize: 11 }} />
              </RadarChart>
            </ResponsiveContainer>
          </ChartCard>

          <ChartCard>
            <SectionHeader title="Tempo & Energy Bars" subtitle="Direct value comparison" />
            <ResponsiveContainer width="100%" height={350}>
              <BarChart data={selectedTracks.map(t => ({
                name: t.title.length > 12 ? t.title.slice(0,12)+'…' : t.title,
                tempo: t.features?.tempo || 0,
                energy: (t.features?.energy || 0) * 1000,
                loudness: Math.abs(t.features?.loudness_mean || 0),
              }))}>
                <CartesianGrid strokeDasharray="3 3" stroke={PALETTE.borderLight} />
                <XAxis dataKey="name" tick={{ fontSize: 10, fill: PALETTE.textMuted }} angle={-15} textAnchor="end" height={60} />
                <YAxis tick={{ fontSize: 11, fill: PALETTE.textMuted }} />
                <Tooltip content={<CustomTooltip />} />
                <Legend iconType="circle" iconSize={8} wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="tempo" fill={PALETTE.chart1} name="Tempo (BPM)" radius={[4,4,0,0]} />
                <Bar dataKey="energy" fill={PALETTE.chart3} name="Energy (×1000)" radius={[4,4,0,0]} />
                <Bar dataKey="loudness" fill={PALETTE.chart2} name="|Loudness| (dB)" radius={[4,4,0,0]} />
              </BarChart>
            </ResponsiveContainer>
          </ChartCard>
        </div>
      )}

      {selectedTracks.length >= 2 && (
        <ChartCard>
          <SectionHeader title="Feature Table" subtitle="Raw values for selected tracks" />
          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse", fontFamily: "'DM Sans', sans-serif", fontSize: 13 }}>
              <thead>
                <tr style={{ borderBottom: `2px solid ${PALETTE.border}` }}>
                  <th style={{ padding: "12px 14px", textAlign: "left", fontSize: 11, fontWeight: 700, color: PALETTE.textMuted, textTransform: "uppercase" }}>Feature</th>
                  {selectedTracks.map((t, i) => (
                    <th key={t.id} style={{ padding: "12px 14px", textAlign: "right", fontSize: 11, fontWeight: 700, color: CHART_COLORS[i % CHART_COLORS.length], textTransform: "uppercase" }}>{t.title.slice(0, 18)}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {[
                  { label: "Tempo (BPM)", fn: f => f.tempo ? f.tempo.toFixed(1) : "--" },
                  { label: "Key", fn: f => f.key !== undefined && f.key !== null ? `${KEY_NAMES[f.key]} ${f.mode ? "maj" : "min"}` : (f.key_name || "--") },
                  { label: "Loudness (dB)", fn: f => f.loudness_mean ? f.loudness_mean.toFixed(1) : "--" },
                  { label: "Energy", fn: f => f.energy !== undefined ? f.energy.toFixed(4) : "--" },
                  { label: "Brightness", fn: f => f.brightness !== undefined ? f.brightness.toFixed(4) : "--" },
                  { label: "Warmth", fn: f => f.warmth !== undefined ? f.warmth.toFixed(4) : "--" },
                  { label: "Beat Strength", fn: f => f.beat_strength !== undefined ? f.beat_strength.toFixed(2) : "--" },
                  { label: "Dynamic Range", fn: f => f.dynamic_range !== undefined ? f.dynamic_range.toFixed(1) : "--" },
                  { label: "Zero Cross Rate", fn: f => f.zero_crossing_rate !== undefined ? f.zero_crossing_rate.toFixed(4) : "--" },
                ].map(row => (
                  <tr key={row.label} style={{ borderBottom: `1px solid ${PALETTE.borderLight}` }}>
                    <td style={{ padding: "10px 14px", fontWeight: 600, color: PALETTE.text }}>{row.label}</td>
                    {selectedTracks.map(t => (
                      <td key={t.id} style={{ padding: "10px 14px", textAlign: "right", color: PALETTE.textSecondary, fontVariantNumeric: "tabular-nums" }}>
                        {row.fn(t.features || {})}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </ChartCard>
      )}
    </div>
  );
};

/* ═══════════════════════════════════════════════════════════════════
   PAGE: Trends
   ═══════════════════════════════════════════════════════════════════ */
const TrendsPage = () => {
  const { data, loading, error } = useApi(`${API_BASE}/dashboard/trends`);
  const rawTrends = data?.data || [];

  const trendData = useMemo(() =>
    rawTrends.map(r => ({
      year: r.year,
      avgTempo: r.avg_tempo,
      avgLoudness: r.avg_loudness,
      avgEnergy: r.avg_energy !== null ? r.avg_energy * 1000 : null,
      avgBrightness: r.avg_brightness !== null ? r.avg_brightness * 100 : null,
      trackCount: r.track_count,
    })),
    [rawTrends]
  );

  if (loading) return <LoadingSpinner />;
  if (error) return <ErrorMsg msg={error} />;

  return (
    <div>
      <SectionHeader title="Temporal Trends" subtitle="How musical features evolve across release years" />
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20, marginBottom: 20 }}>
        <ChartCard>
          <h3 style={{ fontSize: 15, fontWeight: 600, color: PALETTE.text, margin: "0 0 16px", fontFamily: "'DM Sans', sans-serif" }}>Average Tempo Over Time</h3>
          <ResponsiveContainer width="100%" height={260}>
            <AreaChart data={trendData}>
              <CartesianGrid strokeDasharray="3 3" stroke={PALETTE.borderLight} />
              <XAxis dataKey="year" tick={{ fontSize: 11, fill: PALETTE.textMuted }} />
              <YAxis tick={{ fontSize: 11, fill: PALETTE.textMuted }} domain={['dataMin - 10', 'dataMax + 10']} />
              <Tooltip content={<CustomTooltip />} />
              <Area type="monotone" dataKey="avgTempo" stroke={PALETTE.chart1} fill={PALETTE.chart1} fillOpacity={0.15} strokeWidth={2.5} name="Avg Tempo (BPM)" dot={{ r: 5, fill: PALETTE.chart1 }} />
            </AreaChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard>
          <h3 style={{ fontSize: 15, fontWeight: 600, color: PALETTE.text, margin: "0 0 16px", fontFamily: "'DM Sans', sans-serif" }}>Average Loudness Over Time</h3>
          <ResponsiveContainer width="100%" height={260}>
            <AreaChart data={trendData}>
              <CartesianGrid strokeDasharray="3 3" stroke={PALETTE.borderLight} />
              <XAxis dataKey="year" tick={{ fontSize: 11, fill: PALETTE.textMuted }} />
              <YAxis tick={{ fontSize: 11, fill: PALETTE.textMuted }} />
              <Tooltip content={<CustomTooltip />} />
              <Area type="monotone" dataKey="avgLoudness" stroke={PALETTE.chart2} fill={PALETTE.chart2} fillOpacity={0.15} strokeWidth={2.5} name="Avg Loudness (dB)" dot={{ r: 5, fill: PALETTE.chart2 }} />
            </AreaChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard>
          <h3 style={{ fontSize: 15, fontWeight: 600, color: PALETTE.text, margin: "0 0 16px", fontFamily: "'DM Sans', sans-serif" }}>Energy Trend</h3>
          <ResponsiveContainer width="100%" height={260}>
            <LineChart data={trendData}>
              <CartesianGrid strokeDasharray="3 3" stroke={PALETTE.borderLight} />
              <XAxis dataKey="year" tick={{ fontSize: 11, fill: PALETTE.textMuted }} />
              <YAxis tick={{ fontSize: 11, fill: PALETTE.textMuted }} />
              <Tooltip content={<CustomTooltip />} />
              <Line type="monotone" dataKey="avgEnergy" stroke={PALETTE.chart4} strokeWidth={2.5} name="Avg Energy (×1000)" dot={{ r: 5, fill: PALETTE.chart4 }} />
            </LineChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard>
          <h3 style={{ fontSize: 15, fontWeight: 600, color: PALETTE.text, margin: "0 0 16px", fontFamily: "'DM Sans', sans-serif" }}>Brightness Trend</h3>
          <ResponsiveContainer width="100%" height={260}>
            <LineChart data={trendData}>
              <CartesianGrid strokeDasharray="3 3" stroke={PALETTE.borderLight} />
              <XAxis dataKey="year" tick={{ fontSize: 11, fill: PALETTE.textMuted }} />
              <YAxis tick={{ fontSize: 11, fill: PALETTE.textMuted }} />
              <Tooltip content={<CustomTooltip />} />
              <Line type="monotone" dataKey="avgBrightness" stroke={PALETTE.chart5} strokeWidth={2.5} name="Avg Brightness (×100)" dot={{ r: 5, fill: PALETTE.chart5 }} />
            </LineChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>
    </div>
  );
};

/* ═══════════════════════════════════════════════════════════════════
   PAGE: Add Track — iTunes Search & Import
   ═══════════════════════════════════════════════════════════════════ */
/* ── Inline 30s preview player ── */
const PreviewPlayer = ({ url }) => {
  const [playing, setPlaying] = useState(false);
  const [progress, setProgress] = useState(0);
  const ref = { audio: null };  // will be set by callback ref

  // Use a module-level map to track active audio elements by url
  if (!PreviewPlayer._audios) PreviewPlayer._audios = {};

  const getAudio = () => {
    if (!PreviewPlayer._audios[url]) {
      const a = document.createElement("audio");
      a.preload = "none";
      a.src = url;
      PreviewPlayer._audios[url] = a;
    }
    return PreviewPlayer._audios[url];
  };

  useEffect(() => {
    const audio = getAudio();
    const onTimeUpdate = () => setProgress(audio.duration ? audio.currentTime / audio.duration : 0);
    const onEnded = () => { setPlaying(false); setProgress(0); };
    const onPause = () => setPlaying(false);
    audio.addEventListener("timeupdate", onTimeUpdate);
    audio.addEventListener("ended", onEnded);
    audio.addEventListener("pause", onPause);
    return () => {
      audio.removeEventListener("timeupdate", onTimeUpdate);
      audio.removeEventListener("ended", onEnded);
      audio.removeEventListener("pause", onPause);
    };
  }, [url]);

  const toggle = (e) => {
    e.preventDefault();
    e.stopPropagation();
    const audio = getAudio();
    // Pause any other playing audio
    Object.values(PreviewPlayer._audios).forEach(a => { if (a !== audio && !a.paused) a.pause(); });
    if (!audio.paused) {
      audio.pause();
      setPlaying(false);
    } else {
      audio.play().then(() => setPlaying(true)).catch(() => setPlaying(false));
    }
  };

  return (
    <div style={{ display: "flex", alignItems: "center", gap: 8, flexShrink: 0 }}>
      <button onClick={toggle} title={playing ? "Pause preview" : "Play 30s preview"}
        style={{
          width: 32, height: 32, borderRadius: "50%", border: "none",
          background: playing ? PALETTE.accent : PALETTE.surfaceAlt,
          color: playing ? "#fff" : PALETTE.textSecondary,
          cursor: "pointer", display: "flex", alignItems: "center", justifyContent: "center",
          flexShrink: 0, transition: "all 0.15s ease",
        }}>
        {playing
          ? <svg width="12" height="12" viewBox="0 0 12 12" fill="currentColor"><rect x="1" y="1" width="4" height="10"/><rect x="7" y="1" width="4" height="10"/></svg>
          : <svg width="12" height="12" viewBox="0 0 12 12" fill="currentColor"><polygon points="2,1 11,6 2,11"/></svg>
        }
      </button>
      <div style={{ width: 60, height: 3, background: PALETTE.border, borderRadius: 2, overflow: "hidden", flexShrink: 0 }}>
        <div style={{ width: `${progress * 100}%`, height: "100%", background: PALETTE.accent, transition: "width 0.2s linear", borderRadius: 2 }} />
      </div>
    </div>
  );
};

const UploadPage = ({ onSuccess }) => {
  const [query, setQuery] = useState("");
  const [searching, setSearching] = useState(false);
  const [results, setResults] = useState(null);
  const [searchError, setSearchError] = useState(null);
  const [importing, setImporting] = useState(null); // itunes_id being imported
  const [imported, setImported] = useState({});     // { itunes_id: track }
  const [importError, setImportError] = useState(null);

  const { data: statusData } = useApi(`${API_BASE}/itunes/status`);
  const itunesReady = statusData?.configured ?? true;

  const handleSearch = async (e) => {
    e?.preventDefault();
    if (!query.trim()) return;
    setSearching(true); setSearchError(null); setResults(null);
    try {
      const res = await fetch(`${API_BASE}/itunes/search?q=${encodeURIComponent(query)}&limit=20`);
      const json = await res.json();
      if (!res.ok) throw new Error(json.error || "Search failed");
      setResults(json.data || []);
    } catch (e) { setSearchError(e.message); }
    finally { setSearching(false); }
  };

  const handleImport = async (itunesId) => {
    setImporting(itunesId); setImportError(null);
    try {
      const res = await fetch(`${API_BASE}/itunes/import`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ itunes_id: itunesId }),
      });
      const json = await res.json();
      if (!res.ok) throw new Error(json.error || "Import failed");
      setImported(prev => ({ ...prev, [itunesId]: json.data }));
    } catch (e) { setImportError(e.message); }
    finally { setImporting(null); }
  };

  const inputStyle = {
    padding: "12px 16px", border: `1px solid ${PALETTE.border}`, borderRadius: 10,
    fontSize: 14, fontFamily: "'DM Sans', sans-serif", background: PALETTE.surface,
    color: PALETTE.text, outline: "none",
  };

  return (
    <div>
      <SectionHeader
        title="Import from iTunes"
        subtitle="Search any track — import metadata from iTunes Music Store"
        action={
          <div style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 12, fontFamily: "'DM Sans', sans-serif" }}>
            <div style={{ width: 8, height: 8, borderRadius: 4, background: PALETTE.success }} />
            <span style={{ color: PALETTE.success, fontWeight: 600 }}>
              iTunes ready
            </span>
          </div>
        }
      />

      {/* Search bar */}
      <form onSubmit={handleSearch} style={{ display: "flex", gap: 12, marginBottom: 24 }}>
        <div style={{ flex: 1, position: "relative" }}>
          <Search size={17} color={PALETTE.textMuted} style={{ position: "absolute", left: 14, top: 14 }} />
          <input
            value={query} onChange={e => setQuery(e.target.value)}
            placeholder='Search iTunes — e.g. "Bohemian Rhapsody" or "Taylor Swift Folklore"'
            style={{ ...inputStyle, width: "100%", boxSizing: "border-box", paddingLeft: 44 }}
          />
        </div>
        <button type="submit" disabled={!itunesReady || !query.trim() || searching}
          style={{
            padding: "12px 28px", borderRadius: 10, border: "none",
            background: itunesReady && query.trim() ? PALETTE.accent : PALETTE.border,
            color: itunesReady && query.trim() ? "#fff" : PALETTE.textMuted,
            fontSize: 14, fontFamily: "'DM Sans', sans-serif", fontWeight: 700, cursor: "pointer",
            display: "flex", alignItems: "center", gap: 8,
          }}>
          {searching ? <RefreshCw size={15} style={{ animation: "spin 0.8s linear infinite" }} /> : <Search size={15} />}
          {searching ? "Searching..." : "Search"}
        </button>
      </form>

      {searchError && <ErrorMsg msg={searchError} />}
      {importError && (
        <div style={{ padding: "10px 16px", background: `${PALETTE.danger}10`, border: `1px solid ${PALETTE.danger}30`, borderRadius: 10, marginBottom: 16, color: PALETTE.danger, fontSize: 13, fontFamily: "'DM Sans', sans-serif" }}>
          Import error: {importError}
        </div>
      )}

      {results !== null && results.length === 0 && (
        <div style={{ padding: 32, textAlign: "center", color: PALETTE.textMuted, fontFamily: "'DM Sans', sans-serif" }}>
          No tracks found for "{query}". Try a different search.
        </div>
      )}

      {results && results.length > 0 && (
        <div>
          <div style={{ fontSize: 13, color: PALETTE.textMuted, marginBottom: 14, fontFamily: "'DM Sans', sans-serif" }}>
            {results.length} results — click <strong style={{ color: PALETTE.accent }}>Import</strong> to add to SonicLens library
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            {results.map(track => {
              const done = imported[track.itunes_id];
              const isImporting = importing === track.itunes_id;
              return (
                <div key={track.itunes_id} style={{
                  display: "flex", alignItems: "center", gap: 16,
                  background: PALETTE.surface, border: `1px solid ${done ? PALETTE.success + "40" : PALETTE.border}`,
                  borderRadius: 12, padding: "14px 18px",
                  transition: "all 0.2s ease",
                }}>
                  {/* Album art */}
                  <div style={{
                    width: 54, height: 54, borderRadius: 8, flexShrink: 0,
                    background: `linear-gradient(135deg, ${PALETTE.chart1}22, ${PALETTE.chart2}22)`,
                    overflow: "hidden", border: `1px solid ${PALETTE.border}`,
                  }}>
                    {track.album_art
                      ? <img src={track.album_art} alt="" style={{ width: "100%", height: "100%", objectFit: "cover" }} />
                      : <div style={{ width: "100%", height: "100%", display: "flex", alignItems: "center", justifyContent: "center" }}><Disc3 size={24} color={PALETTE.textMuted} strokeWidth={1.2} /></div>
                    }
                  </div>

                  {/* Info */}
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ fontWeight: 700, fontSize: 14, color: PALETTE.text, fontFamily: "'DM Sans', sans-serif", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{track.title}</div>
                    <div style={{ fontSize: 12, color: PALETTE.textSecondary, marginTop: 2 }}>
                      {track.artist_name}
                      {track.album_title && <span style={{ color: PALETTE.textMuted }}> — {track.album_title}</span>}
                      {track.release_year && <span style={{ color: PALETTE.textMuted }}> ({track.release_year})</span>}
                    </div>
                  </div>

                  {/* Duration */}
                  <div style={{ fontSize: 12, color: PALETTE.textMuted, fontVariantNumeric: "tabular-nums", flexShrink: 0 }}>{formatDuration(track.duration_seconds)}</div>

                  {/* Inline 30s preview player */}
                  {track.preview_url && <PreviewPlayer url={track.preview_url} />}

                  {/* Import button */}
                  {done ? (
                    <div style={{ display: "flex", alignItems: "center", gap: 6, color: PALETTE.success, fontSize: 13, fontFamily: "'DM Sans', sans-serif", fontWeight: 600, flexShrink: 0 }}>
                      <CheckCircle size={16} /> Added
                    </div>
                  ) : (
                    <button onClick={() => handleImport(track.itunes_id)} disabled={isImporting}
                      style={{
                        padding: "8px 18px", borderRadius: 8,
                        border: `1px solid ${PALETTE.accent}`,
                        background: PALETTE.accent, color: "#fff",
                        fontSize: 13, fontFamily: "'DM Sans', sans-serif", fontWeight: 600, cursor: "pointer",
                        display: "flex", alignItems: "center", gap: 6, flexShrink: 0,
                        opacity: isImporting ? 0.7 : 1,
                      }}>
                      {isImporting
                        ? <><RefreshCw size={13} style={{ animation: "spin 0.8s linear infinite" }} /> Importing...</>
                        : <><Plus size={13} /> Import</>
                      }
                    </button>
                  )}
                </div>
              );
            })}
          </div>

          {Object.keys(imported).length > 0 && (
            <div style={{ marginTop: 20, padding: "14px 18px", background: `${PALETTE.success}10`, border: `1px solid ${PALETTE.success}30`, borderRadius: 12, display: "flex", alignItems: "center", justifyContent: "space-between" }}>
              <span style={{ color: PALETTE.success, fontFamily: "'DM Sans', sans-serif", fontSize: 13, fontWeight: 600 }}>
                <CheckCircle size={15} style={{ marginRight: 8, verticalAlign: "middle" }} />
                {Object.keys(imported).length} track{Object.keys(imported).length > 1 ? "s" : ""} imported to your SonicLens library
              </span>
              <button onClick={onSuccess} style={{ background: PALETTE.success, color: "#fff", border: "none", borderRadius: 8, padding: "8px 18px", fontSize: 13, fontFamily: "'DM Sans', sans-serif", fontWeight: 600, cursor: "pointer" }}>
                View in Library →
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
};


/* ═══════════════════════════════════════════════════════════════════
   PAGE: Artist Comparison
   ═══════════════════════════════════════════════════════════════════ */
const ArtistComparePage = () => {
  const { data: artistsData, loading: artistsLoading } = useApi(`${API_BASE}/artists`);
  const artists = artistsData?.data || [];

  const [artistA, setArtistA] = useState("");
  const [artistB, setArtistB] = useState("");
  const [results, setResults] = useState(null);
  const [comparing, setComparing] = useState(false);
  const [error, setError] = useState(null);

  const handleCompare = async () => {
    if (!artistA || !artistB || artistA === artistB) return;
    setComparing(true); setError(null); setResults(null);
    try {
      const res = await fetch(`${API_BASE}/compare/artists`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ artist_ids: [Number(artistA), Number(artistB)] }),
      });
      const json = await res.json();
      if (!res.ok) throw new Error(json.error || "Comparison failed");
      setResults(json.data);
    } catch (e) { setError(e.message); }
    finally { setComparing(false); }
  };

  const selectStyle = {
    flex: 1, padding: "12px 16px", border: `1px solid ${PALETTE.border}`, borderRadius: 10,
    fontSize: 14, fontFamily: "'DM Sans', sans-serif", background: PALETTE.surface,
    color: PALETTE.text, cursor: "pointer", outline: "none",
  };

  const artistAData = results?.find(r => r.id === Number(artistA));
  const artistBData = results?.find(r => r.id === Number(artistB));

  const featureKeys = [
    { key: "avg_tempo", label: "Avg Tempo (BPM)", scale: 1, unit: " BPM" },
    { key: "avg_loudness", label: "Avg Loudness (dB)", scale: 1, unit: " dB", abs: true },
    { key: "avg_energy", label: "Avg Energy", scale: 1000, unit: " (×1000)" },
    { key: "avg_brightness", label: "Avg Brightness", scale: 1000, unit: " (×1000)" },
    { key: "avg_warmth", label: "Avg Warmth", scale: 1000, unit: " (×1000)" },
  ];

  const radarData = results && artistAData && artistBData ? [
    { feature: "Tempo", [artistAData.name]: Math.min((artistAData.avg_tempo || 0) / 200, 1), [artistBData.name]: Math.min((artistBData.avg_tempo || 0) / 200, 1) },
    { feature: "Energy", [artistAData.name]: Math.min((artistAData.avg_energy || 0) / 0.1, 1), [artistBData.name]: Math.min((artistBData.avg_energy || 0) / 0.1, 1) },
    { feature: "Loudness", [artistAData.name]: Math.min(Math.abs(artistAData.avg_loudness || 0) / 25, 1), [artistBData.name]: Math.min(Math.abs(artistBData.avg_loudness || 0) / 25, 1) },
    { feature: "Brightness", [artistAData.name]: Math.min((artistAData.avg_brightness || 0) / 0.4, 1), [artistBData.name]: Math.min((artistBData.avg_brightness || 0) / 0.4, 1) },
    { feature: "Warmth", [artistAData.name]: Math.min((artistAData.avg_warmth || 0) / 0.6, 1), [artistBData.name]: Math.min((artistBData.avg_warmth || 0) / 0.6, 1) },
    { feature: "Beat Str.", [artistAData.name]: Math.min((artistAData.avg_beat_strength || 0) / 3, 1), [artistBData.name]: Math.min((artistBData.avg_beat_strength || 0) / 3, 1) },
  ] : [];

  if (artistsLoading) return <LoadingSpinner />;

  return (
    <div>
      <SectionHeader title="Artist Comparison" subtitle="Compare style profiles of two artists side-by-side" />

      <div style={{ display: "flex", gap: 12, alignItems: "center", marginBottom: 28 }}>
        <select value={artistA} onChange={e => setArtistA(e.target.value)} style={selectStyle}>
          <option value="">— Select Artist A —</option>
          {artists.map(a => <option key={a.id} value={a.id}>{a.name}</option>)}
        </select>
        <span style={{ color: PALETTE.textMuted, fontFamily: "'DM Sans', sans-serif", fontWeight: 700, fontSize: 18 }}>vs</span>
        <select value={artistB} onChange={e => setArtistB(e.target.value)} style={selectStyle}>
          <option value="">— Select Artist B —</option>
          {artists.map(a => <option key={a.id} value={a.id}>{a.name}</option>)}
        </select>
        <button onClick={handleCompare} disabled={!artistA || !artistB || artistA === artistB || comparing}
          style={{
            padding: "12px 24px", borderRadius: 10, border: "none",
            background: artistA && artistB && artistA !== artistB ? PALETTE.accent : PALETTE.border,
            color: artistA && artistB && artistA !== artistB ? "#fff" : PALETTE.textMuted,
            fontSize: 14, fontFamily: "'DM Sans', sans-serif", cursor: "pointer", fontWeight: 700,
            display: "flex", alignItems: "center", gap: 8,
          }}>
          <UserCheck size={16} /> {comparing ? "Comparing..." : "Compare"}
        </button>
      </div>

      {error && <ErrorMsg msg={error} />}

      {results && artistAData && artistBData && (
        <>
          {/* Profile cards */}
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20, marginBottom: 24 }}>
            {[artistAData, artistBData].map((a, idx) => (
              <div key={a.id} style={{ background: PALETTE.surface, border: `2px solid ${CHART_COLORS[idx]}40`, borderRadius: 16, padding: 22 }}>
                <div style={{ display: "flex", alignItems: "center", gap: 14, marginBottom: 16 }}>
                  <div style={{ width: 52, height: 52, borderRadius: 26, background: `linear-gradient(135deg, ${CHART_COLORS[idx]}, ${CHART_COLORS[(idx+2)%6]})`, display: "flex", alignItems: "center", justifyContent: "center", color: "#fff", fontSize: 20, fontWeight: 700, fontFamily: "'Instrument Serif', Georgia, serif" }}>{a.name?.charAt(0)}</div>
                  <div>
                    <div style={{ fontSize: 18, fontWeight: 700, color: PALETTE.text, fontFamily: "'Instrument Serif', Georgia, serif" }}>{a.name}</div>
                    <div style={{ fontSize: 12, color: PALETTE.textMuted }}>{a.country} — {a.track_count} tracks</div>
                  </div>
                </div>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10 }}>
                  {[
                    { l: "Avg Tempo", v: a.avg_tempo ? `${a.avg_tempo.toFixed(1)} BPM` : "--" },
                    { l: "Avg Energy", v: a.avg_energy ? a.avg_energy.toFixed(4) : "--" },
                    { l: "Avg Loudness", v: a.avg_loudness ? `${a.avg_loudness.toFixed(1)} dB` : "--" },
                    { l: "Avg Warmth", v: a.avg_warmth ? a.avg_warmth.toFixed(3) : "--" },
                  ].map(item => (
                    <div key={item.l} style={{ background: PALETTE.surfaceAlt, borderRadius: 8, padding: "10px 12px" }}>
                      <div style={{ fontSize: 11, color: PALETTE.textMuted, fontFamily: "'DM Sans', sans-serif", textTransform: "uppercase", letterSpacing: "0.04em" }}>{item.l}</div>
                      <div style={{ fontSize: 16, fontWeight: 700, color: PALETTE.text, fontFamily: "'Instrument Serif', Georgia, serif", marginTop: 2 }}>{item.v}</div>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>

          {/* Radar overlay */}
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20, marginBottom: 24 }}>
            <ChartCard>
              <SectionHeader title="Style Profile Overlay" subtitle="Normalized feature radar comparison" />
              <ResponsiveContainer width="100%" height={340}>
                <RadarChart data={radarData}>
                  <PolarGrid stroke={PALETTE.borderLight} />
                  <PolarAngleAxis dataKey="feature" tick={{ fontSize: 12, fill: PALETTE.textSecondary }} />
                  <PolarRadiusAxis domain={[0, 1]} tick={false} axisLine={false} />
                  <Radar name={artistAData.name} dataKey={artistAData.name} stroke={CHART_COLORS[0]} fill={CHART_COLORS[0]} fillOpacity={0.12} strokeWidth={2.5} dot={{ r: 4 }} />
                  <Radar name={artistBData.name} dataKey={artistBData.name} stroke={CHART_COLORS[1]} fill={CHART_COLORS[1]} fillOpacity={0.12} strokeWidth={2.5} dot={{ r: 4 }} />
                  <Legend iconType="circle" iconSize={8} wrapperStyle={{ fontSize: 12, fontFamily: "'DM Sans', sans-serif" }} />
                </RadarChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard>
              <SectionHeader title="Feature Comparison" subtitle="Side-by-side bar chart" />
              <ResponsiveContainer width="100%" height={340}>
                <BarChart data={featureKeys.map(fk => ({
                  name: fk.label.replace(" (×1000)", "").replace(" (BPM)", "").replace(" (dB)", ""),
                  [artistAData.name]: fk.abs ? Math.abs((artistAData[fk.key] || 0) * fk.scale) : (artistAData[fk.key] || 0) * fk.scale,
                  [artistBData.name]: fk.abs ? Math.abs((artistBData[fk.key] || 0) * fk.scale) : (artistBData[fk.key] || 0) * fk.scale,
                }))} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" stroke={PALETTE.borderLight} />
                  <XAxis type="number" tick={{ fontSize: 11, fill: PALETTE.textMuted }} />
                  <YAxis type="category" dataKey="name" width={90} tick={{ fontSize: 11, fill: PALETTE.textSecondary }} />
                  <Tooltip content={<CustomTooltip />} />
                  <Legend iconType="circle" iconSize={8} wrapperStyle={{ fontSize: 12 }} />
                  <Bar dataKey={artistAData.name} fill={CHART_COLORS[0]} radius={[0,6,6,0]} barSize={14} />
                  <Bar dataKey={artistBData.name} fill={CHART_COLORS[1]} radius={[0,6,6,0]} barSize={14} />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>
          </div>

          {/* Feature table */}
          <ChartCard>
            <SectionHeader title="Detailed Feature Table" subtitle="All metrics side by side" />
            <table style={{ width: "100%", borderCollapse: "collapse", fontFamily: "'DM Sans', sans-serif", fontSize: 14 }}>
              <thead>
                <tr style={{ borderBottom: `2px solid ${PALETTE.border}` }}>
                  <th style={{ padding: "12px 16px", textAlign: "left", fontSize: 11, fontWeight: 700, color: PALETTE.textMuted, textTransform: "uppercase" }}>Feature</th>
                  <th style={{ padding: "12px 16px", textAlign: "right", fontSize: 11, fontWeight: 700, color: CHART_COLORS[0], textTransform: "uppercase" }}>{artistAData.name}</th>
                  <th style={{ padding: "12px 16px", textAlign: "right", fontSize: 11, fontWeight: 700, color: CHART_COLORS[1], textTransform: "uppercase" }}>{artistBData.name}</th>
                  <th style={{ padding: "12px 16px", textAlign: "right", fontSize: 11, fontWeight: 700, color: PALETTE.textMuted, textTransform: "uppercase" }}>Diff</th>
                </tr>
              </thead>
              <tbody>
                {[
                  { l: "Avg Tempo (BPM)", fA: artistAData.avg_tempo, fB: artistBData.avg_tempo, fmt: v => v?.toFixed(1) ?? "--" },
                  { l: "Avg Energy", fA: artistAData.avg_energy, fB: artistBData.avg_energy, fmt: v => v?.toFixed(4) ?? "--" },
                  { l: "Avg Loudness (dB)", fA: artistAData.avg_loudness, fB: artistBData.avg_loudness, fmt: v => v?.toFixed(1) ?? "--" },
                  { l: "Avg Brightness", fA: artistAData.avg_brightness, fB: artistBData.avg_brightness, fmt: v => v?.toFixed(4) ?? "--" },
                  { l: "Avg Warmth", fA: artistAData.avg_warmth, fB: artistBData.avg_warmth, fmt: v => v?.toFixed(4) ?? "--" },
                  { l: "Track Count", fA: artistAData.track_count, fB: artistBData.track_count, fmt: v => v ?? "--" },
                ].map(row => {
                  const diff = row.fA != null && row.fB != null ? (row.fA - row.fB) : null;
                  return (
                    <tr key={row.l} style={{ borderBottom: `1px solid ${PALETTE.borderLight}` }}>
                      <td style={{ padding: "11px 16px", fontWeight: 600, color: PALETTE.text }}>{row.l}</td>
                      <td style={{ padding: "11px 16px", textAlign: "right", color: CHART_COLORS[0], fontWeight: 600 }}>{row.fmt(row.fA)}</td>
                      <td style={{ padding: "11px 16px", textAlign: "right", color: CHART_COLORS[1], fontWeight: 600 }}>{row.fmt(row.fB)}</td>
                      <td style={{ padding: "11px 16px", textAlign: "right", color: diff == null ? PALETTE.textMuted : diff > 0 ? PALETTE.success : diff < 0 ? PALETTE.danger : PALETTE.textMuted, fontSize: 12 }}>
                        {diff != null ? `${diff > 0 ? "+" : ""}${typeof diff === "number" && !Number.isInteger(diff) ? diff.toFixed(3) : diff}` : "--"}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </ChartCard>
        </>
      )}
    </div>
  );
};


/* ═══════════════════════════════════════════════════════════════════
   MAIN APPLICATION SHELL
   ═══════════════════════════════════════════════════════════════════ */
export default function SonicLensApp() {
  const [page, setPage] = useState("dashboard");
  const [selectedTrack, setSelectedTrack] = useState(null);

  const handleSelectTrack = (track) => {
    setSelectedTrack(track);
    setPage("trackDetail");
  };

  const navItems = [
    { id: "dashboard", icon: BarChart3, label: "Dashboard" },
    { id: "tracks", icon: Music, label: "Track Library" },
    { id: "upload", icon: Upload, label: "Import from iTunes" },
    { id: "artists", icon: Users, label: "Artist Profiles" },
    { id: "artistCompare", icon: UserCheck, label: "Artist Compare" },
    { id: "comparison", icon: GitCompare, label: "Track Compare" },
    { id: "trends", icon: TrendingUp, label: "Trends" },
  ];

  return (
    <div style={{
      display: "flex",
      height: "100vh",
      background: PALETTE.bg,
      fontFamily: "'DM Sans', system-ui, sans-serif",
      overflow: "hidden",
    }}>
      <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Instrument+Serif&display=swap" rel="stylesheet" />

      {/* Sidebar */}
      <aside style={{
        width: 240,
        background: PALETTE.surface,
        borderRight: `1px solid ${PALETTE.border}`,
        display: "flex",
        flexDirection: "column",
        padding: "24px 16px",
        flexShrink: 0,
      }}>
        <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 36, paddingLeft: 8 }}>
          <div style={{
            width: 36, height: 36, borderRadius: 10,
            background: `linear-gradient(135deg, ${PALETTE.accent}, ${PALETTE.accentDark})`,
            display: "flex", alignItems: "center", justifyContent: "center",
          }}>
            <Disc3 size={20} color="#fff" strokeWidth={2} />
          </div>
          <div>
            <div style={{ fontSize: 18, fontWeight: 700, color: PALETTE.text, fontFamily: "'Instrument Serif', Georgia, serif", lineHeight: 1.1 }}>SonicLens</div>
            <div style={{ fontSize: 10, color: PALETTE.textMuted, letterSpacing: "0.08em", textTransform: "uppercase" }}>Audio Analytics</div>
          </div>
        </div>

        <nav style={{ display: "flex", flexDirection: "column", gap: 4 }}>
          {navItems.map(item => (
            <NavItem
              key={item.id}
              icon={item.icon}
              label={item.label}
              active={page === item.id || (page === "trackDetail" && item.id === "tracks") || (page === "upload" && item.id === "upload")}
              onClick={() => { setPage(item.id); setSelectedTrack(null); }}
            />
          ))}
        </nav>

        <div style={{ flex: 1 }} />

        <div style={{
          padding: "16px 12px",
          background: PALETTE.surfaceAlt,
          borderRadius: 12,
          fontSize: 12,
          color: PALETTE.textMuted,
          lineHeight: 1.5,
        }}>
          <div style={{ fontWeight: 600, color: PALETTE.text, marginBottom: 4 }}>BCIS 6395 Project</div>
          Musical Feature Analysis & Style Profiling — Powered by Librosa, Flask, and React.
          <div style={{ marginTop: 8, color: PALETTE.success }}>
            Live API: localhost:5000
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main style={{
        flex: 1,
        overflow: "auto",
        padding: "32px 36px",
      }}>
        <div style={{ maxWidth: 1200, margin: "0 auto" }}>
          {page === "dashboard" && <DashboardPage />}
          {page === "tracks" && <TracksPage onSelectTrack={handleSelectTrack} onAddTrack={() => setPage("upload")} />}
          {page === "trackDetail" && <TrackDetailPage track={selectedTrack} onBack={() => setPage("tracks")} />}
          {page === "upload" && <UploadPage onSuccess={() => setPage("tracks")} />}
          {page === "artists" && <ArtistsPage />}
          {page === "artistCompare" && <ArtistComparePage />}
          {page === "comparison" && <ComparisonPage />}
          {page === "trends" && <TrendsPage />}
        </div>
      </main>
    </div>
  );
}

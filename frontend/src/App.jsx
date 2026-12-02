import { useEffect, useState } from "react";
import { Navigate, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import {
  Activity,
  ArrowUpRight,
  BarChart3,
  BrainCircuit,
  ChevronDown,
  CircleHelp,
  Clock3,
  FileUp,
  LayoutDashboard,
  LogOut,
  Menu,
  Search,
  ShieldCheck,
  Sparkles,
  Users,
  X,
} from "lucide-react";
import { apiRequest, login } from "./api";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const navigation = [
  { label: "Overview", path: "/", icon: LayoutDashboard },
  { label: "Predict customer", path: "/predict", icon: Sparkles },
  { label: "Batch predictions", path: "/batch", icon: FileUp },
  { label: "Prediction history", path: "/history", icon: Clock3 },
  { label: "Model performance", path: "/models", icon: BrainCircuit },
];

function App() {
  const [token, setToken] = useState(localStorage.getItem("finguard-token"));
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();

  function signOut() {
    localStorage.removeItem("finguard-token");
    setToken(null);
    navigate("/login");
  }

  if (!token && location.pathname !== "/login") return <Navigate to="/login" replace />;
  if (token && location.pathname === "/login") return <Navigate to="/" replace />;

  return (
    <Routes>
      <Route
        path="/login"
        element={
          <LoginPage
            onLogin={(nextToken) => {
              localStorage.setItem("finguard-token", nextToken);
              setToken(nextToken);
              navigate("/");
            }}
          />
        }
      />
      <Route
        path="/*"
        element={
          <Shell
            activePath={location.pathname}
            sidebarOpen={sidebarOpen}
            setSidebarOpen={setSidebarOpen}
            onSignOut={signOut}
          />
        }
      />
    </Routes>
  );
}

function Shell({ activePath, sidebarOpen, setSidebarOpen, onSignOut }) {
  const current = navigation.find((item) => item.path === activePath) || navigation[0];
  const [serviceHealth, setServiceHealth] = useState(null);
  useEffect(() => {
    apiRequest("/api/health").then(setServiceHealth).catch(() => setServiceHealth({ status: "unavailable", model_ready: false }));
  }, []);
  return (
    <div className="app-shell">
      {sidebarOpen && <button className="sidebar-backdrop" onClick={() => setSidebarOpen(false)} aria-label="Close navigation" />}
      <aside className={`sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-mark"><ShieldCheck size={21} /></div>
          <div><strong>finguard<span>ai</span></strong><small>CHURN INTELLIGENCE</small></div>
          <button className="icon-button mobile-close" onClick={() => setSidebarOpen(false)} aria-label="Close menu"><X size={19} /></button>
        </div>
        <div className="workspace-label">WORKSPACE</div>
        <nav className="side-nav">
          {navigation.map(({ label, path, icon: Icon }) => (
            <a key={path} href={path} className={`nav-link ${current.path === path ? "nav-active" : ""}`} onClick={() => setSidebarOpen(false)}>
              <Icon size={18} strokeWidth={1.8} /><span>{label}</span>
              {current.path === path && <span className="active-dot" />}
            </a>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="sidebar-note"><div className="note-icon"><Activity size={17} /></div><strong>{serviceHealth?.model_ready ? "Model is ready" : serviceHealth ? "Model needs training" : "Checking model..."}</strong><span>{serviceHealth?.model_ready ? "Predictions are available." : serviceHealth ? "Run the training script to enable predictions." : "Checking API and model availability."}</span><a href="/models">View model health <ArrowUpRight size={13} /></a></div>
          <button className="profile-button" onClick={onSignOut}><div className="avatar">FG</div><div className="profile-copy"><strong>FinGuard Admin</strong><span>Administrator</span></div><LogOut size={17} /></button>
        </div>
      </aside>
      <main className="main-area">
        <header className="topbar">
          <button className="icon-button mobile-menu" onClick={() => setSidebarOpen(true)} aria-label="Open menu"><Menu size={21} /></button>
          <div className="breadcrumb"><span>Workspace</span><span className="crumb-slash">/</span><strong>{current.label}</strong></div>
          <div className="topbar-right"><span className={`live-status ${serviceHealth?.status !== "ok" ? "status-offline" : ""}`}><i /> {serviceHealth?.status === "ok" ? serviceHealth.model_ready ? "Model online" : "Model unavailable" : serviceHealth ? "API offline" : "Connecting..."}</span><div className="top-avatar">FG</div><ChevronDown size={15} className="muted" /></div>
        </header>
        <div className="page-content">
          <Routes>
            <Route path="/" element={<DashboardPage />} />
            <Route path="/predict" element={<PredictionPage />} />
            <Route path="/batch" element={<BatchPage />} />
            <Route path="/history" element={<HistoryPage />} />
            <Route path="/models" element={<ModelsPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
          <footer className="page-footer"><span>FinGuard AI <b>·</b> Customer intelligence</span><span>Built for better customer relationships</span></footer>
        </div>
      </main>
    </div>
  );
}

function PageHeading({ eyebrow, title, description, action }) {
  return <div className="page-heading"><div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{description}</p></div>{action}</div>;
}

function Loading({ label = "Loading your data..." }) {
  return <div className="loading-state"><div className="spinner" />{label}</div>;
}

function ErrorMessage({ children }) {
  return children ? <div className="alert error-alert" role="alert">{children}</div> : null;
}

function DashboardPage() {
  const [stats, setStats] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => {
    apiRequest("/api/dashboard/stats").then(setStats).catch((issue) => setError(issue.message));
  }, []);
  if (error) return <><PageHeading eyebrow="CUSTOMER OVERVIEW" title="Good morning" description="Your customer portfolio at a glance." /><ErrorMessage>{error}</ErrorMessage></>;
  if (!stats) return <Loading />;
  const cards = [
    { label: "Total customers", value: stats.total_customers.toLocaleString(), detail: "In the Telco customer dataset", icon: Users, tone: "blue" },
    { label: "Customers churned", value: stats.churned_customers.toLocaleString(), detail: "Customers who have left", icon: Activity, tone: "rose" },
    { label: "Overall churn rate", value: `${(stats.churn_rate * 100).toFixed(1)}%`, detail: "Historical customer churn", icon: BarChart3, tone: "amber" },
    { label: "Retained customers", value: stats.retained_customers.toLocaleString(), detail: "Customers still with you", icon: ShieldCheck, tone: "green" },
  ];
  return (
    <>
      <PageHeading eyebrow="CUSTOMER OVERVIEW" title="Customer intelligence" description="A clear view of churn patterns across your customer base." action={<a className="button button-primary" href="/predict"><Sparkles size={16} /> New prediction</a>} />
      <div className="stat-grid">{cards.map(({ label, value, detail, icon: Icon, tone }) => <div className="stat-card" key={label}><div className={`stat-icon ${tone}`}><Icon size={19} /></div><span className="stat-label">{label}</span><strong className="stat-value">{value}</strong><span className="stat-detail">{detail}</span></div>)}</div>
      <div className="insight-strip"><div className="insight-icon"><Sparkles size={17} /></div><p><strong>Portfolio insight</strong><span>{stats.insights.highest_churn_contract.name} contracts show the highest churn rate ({(stats.insights.highest_churn_contract.rate * 100).toFixed(1)}%); the {stats.insights.highest_churn_tenure.name} tenure group has the highest rate ({(stats.insights.highest_churn_tenure.rate * 100).toFixed(1)}%).</span></p><span className="insight-tag">FROM DATA</span></div>
      <div className="dashboard-grid">
        <section className="panel chart-panel"><div className="panel-heading"><div><h2>Customer retention</h2><p>Churn distribution across all customers</p></div><span className="panel-menu">●●●</span></div><div className="donut-wrap"><ResponsiveContainer width="100%" height={238}><PieChart><Pie data={stats.charts.churn_distribution} dataKey="value" nameKey="name" innerRadius={67} outerRadius={92} paddingAngle={4} stroke="none">{stats.charts.churn_distribution.map((entry, index) => <Cell key={entry.name} fill={index === 0 ? "#4268e8" : "#f28a71"} />)}</Pie><Tooltip formatter={(value) => [Number(value).toLocaleString(), "Customers"]} /></PieChart></ResponsiveContainer><div className="donut-center"><strong>{(stats.churn_rate * 100).toFixed(1)}%</strong><span>churn rate</span></div></div><div className="legend-row"><span><i className="legend-blue" />Retained <strong>{stats.retained_customers.toLocaleString()}</strong></span><span><i className="legend-coral" />Churned <strong>{stats.churned_customers.toLocaleString()}</strong></span></div></section>
        <section className="panel chart-panel"><div className="panel-heading"><div><h2>Churn by contract</h2><p>Compare the customer count and churn segments</p></div><span className="chart-caption">CUSTOMERS</span></div><ResponsiveContainer width="100%" height={285}><BarChart data={stats.charts.contracts} margin={{ top: 16, right: 6, left: -18, bottom: 4 }}><CartesianGrid stroke="#edf0f5" vertical={false} /><XAxis dataKey="name" tickLine={false} axisLine={false} tick={{ fill: "#8290a5", fontSize: 11 }} /><YAxis tickLine={false} axisLine={false} tick={{ fill: "#8290a5", fontSize: 11 }} /><Tooltip /><Legend iconType="circle" wrapperStyle={{ fontSize: 12, paddingTop: 8 }} /><Bar dataKey="customers" name="Customers" fill="#4268e8" radius={[5, 5, 0, 0]} barSize={30} /><Bar dataKey="churned" name="Churned" fill="#f28a71" radius={[5, 5, 0, 0]} barSize={30} /></BarChart></ResponsiveContainer></section>
        <section className="panel chart-panel wide-panel"><div className="panel-heading"><div><h2>Tenure and churn</h2><p>How churn changes with customer tenure</p></div><span className="chart-caption">CUSTOMERS</span></div><ResponsiveContainer width="100%" height={245}><AreaChart data={stats.charts.tenure} margin={{ top: 12, right: 14, left: -18, bottom: 4 }}><defs><linearGradient id="customerFill" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#4268e8" stopOpacity={0.17} /><stop offset="95%" stopColor="#4268e8" stopOpacity={0} /></linearGradient></defs><CartesianGrid stroke="#edf0f5" vertical={false} /><XAxis dataKey="name" tickLine={false} axisLine={false} tick={{ fill: "#8290a5", fontSize: 11 }} /><YAxis tickLine={false} axisLine={false} tick={{ fill: "#8290a5", fontSize: 11 }} /><Tooltip /><Area type="monotone" dataKey="customers" name="Customers" stroke="#4268e8" strokeWidth={2.5} fill="url(#customerFill)" /><Area type="monotone" dataKey="churned" name="Churned" stroke="#f28a71" strokeWidth={2} fill="transparent" /></AreaChart></ResponsiveContainer></section>
        <section className="panel revenue-panel"><div className="panel-heading"><div><h2>Retained revenue</h2><p>Monthly charges from retained customers</p></div><div className="revenue-icon"><Activity size={18} /></div></div><strong className="revenue-value">${stats.monthly_recurring_revenue.toLocaleString(undefined, { minimumFractionDigits: 0, maximumFractionDigits: 0 })}</strong><span className="revenue-caption">per month in dataset</span><div className="revenue-foot"><span>Based on retained customers</span><ShieldCheck size={15} /></div></section>
      </div>
    </>
  );
}

const initialCustomer = {
  customerID: "", gender: "Female", SeniorCitizen: "0", Partner: "Yes", Dependents: "No",
  tenure: "12", PhoneService: "Yes", MultipleLines: "No", InternetService: "Fiber optic",
  OnlineSecurity: "No", OnlineBackup: "No", DeviceProtection: "No", TechSupport: "No",
  StreamingTV: "No", StreamingMovies: "No", Contract: "Month-to-month",
  PaperlessBilling: "Yes", PaymentMethod: "Electronic check", MonthlyCharges: "70",
  TotalCharges: "840",
};
const fieldOptions = {
  gender: ["Female", "Male"], SeniorCitizen: ["0", "1"], Partner: ["Yes", "No"], Dependents: ["Yes", "No"],
  PhoneService: ["Yes", "No"], MultipleLines: ["No", "Yes", "No phone service"],
  InternetService: ["DSL", "Fiber optic", "No"],
  OnlineSecurity: ["No", "Yes", "No internet service"], OnlineBackup: ["No", "Yes", "No internet service"],
  DeviceProtection: ["No", "Yes", "No internet service"], TechSupport: ["No", "Yes", "No internet service"],
  StreamingTV: ["No", "Yes", "No internet service"], StreamingMovies: ["No", "Yes", "No internet service"],
  Contract: ["Month-to-month", "One year", "Two year"], PaperlessBilling: ["Yes", "No"],
  PaymentMethod: ["Electronic check", "Mailed check", "Bank transfer (automatic)", "Credit card (automatic)"],
};
const fieldLabels = {
  customerID: "Customer ID (optional)", gender: "Gender", SeniorCitizen: "Senior citizen",
  Partner: "Has a partner", Dependents: "Has dependents", tenure: "Tenure (months)",
  PhoneService: "Phone service", MultipleLines: "Multiple lines", InternetService: "Internet service",
  OnlineSecurity: "Online security", OnlineBackup: "Online backup", DeviceProtection: "Device protection",
  TechSupport: "Tech support", StreamingTV: "Streaming TV", StreamingMovies: "Streaming movies",
  Contract: "Contract type", PaperlessBilling: "Paperless billing", PaymentMethod: "Payment method",
  MonthlyCharges: "Monthly charges ($)", TotalCharges: "Total charges ($)",
};

function CustomerForm({ onSubmit, busy }) {
  const [values, setValues] = useState(initialCustomer);
  const sections = [
    ["Customer details", ["customerID", "gender", "SeniorCitizen", "Partner", "Dependents", "tenure"]],
    ["Services", ["PhoneService", "MultipleLines", "InternetService", "OnlineSecurity", "OnlineBackup", "DeviceProtection", "TechSupport", "StreamingTV", "StreamingMovies"]],
    ["Billing", ["Contract", "PaperlessBilling", "PaymentMethod", "MonthlyCharges", "TotalCharges"]],
  ];
  function submit(event) {
    event.preventDefault();
    const payload = Object.fromEntries(Object.entries(values).filter(([, value]) => value !== ""));
    ["tenure", "SeniorCitizen"].forEach((key) => { payload[key] = Number(payload[key]); });
    ["MonthlyCharges", "TotalCharges"].forEach((key) => { payload[key] = Number(payload[key]); });
    onSubmit(payload);
  }
  return <form onSubmit={submit} className="customer-form">{sections.map(([title, fields]) => <section className="form-section" key={title}><div className="form-section-title">{title}</div><div className="form-grid">{fields.map((field) => <label className="field" key={field}><span>{fieldLabels[field]}</span>{fieldOptions[field] ? <select required={field !== "customerID"} value={values[field]} onChange={(event) => setValues({ ...values, [field]: event.target.value })}>{field === "customerID" && <option value="">Not provided</option>}{fieldOptions[field].map((option) => <option key={option} value={option}>{option}</option>)}</select> : <input required={field !== "customerID"} type={["tenure", "MonthlyCharges", "TotalCharges"].includes(field) ? "number" : "text"} min={field === "tenure" ? 0 : field === "SeniorCitizen" ? 0 : undefined} step={["MonthlyCharges", "TotalCharges"].includes(field) ? "0.01" : "1"} placeholder={field === "customerID" ? "e.g. 7590-VHVEG" : "Enter value"} value={values[field]} onChange={(event) => setValues({ ...values, [field]: event.target.value })} />}</label>)}</div></section>)}<button className="button button-primary" disabled={busy}>{busy ? <><span className="button-spinner" /> Analyzing customer...</> : <><Sparkles size={16} /> Predict churn risk</>}</button></form>;
}

function ResultCard({ result }) {
  const percent = Math.round(result.probability * 100);
  return <div className={`result-card risk-${result.risk.toLowerCase()}`}><div className="result-top"><div><span className="result-kicker">PREDICTION COMPLETE</span><h2>{result.risk} churn risk</h2><p>{result.predicted_churn ? "This customer is predicted to churn." : "This customer is predicted to stay."}</p></div><div className="result-score"><strong>{percent}%</strong><span>churn probability</span></div></div><div className="probability-track"><span style={{ width: `${percent}%` }} /></div><div className="result-meta"><span>Model: <strong>{result.model.replace("_", " ")}</strong></span><span>Risk band: <strong>{result.risk}</strong></span></div></div>;
}

function PredictionPage() {
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function submit(customer) {
    setBusy(true); setError(""); setResult(null);
    try { setResult(await apiRequest("/api/predictions/single", { method: "POST", body: JSON.stringify(customer) })); }
    catch (issue) { setError(issue.message); }
    finally { setBusy(false); }
  }
  return <><PageHeading eyebrow="PREDICTIVE ANALYTICS" title="Predict customer churn" description="Enter a customer's details to estimate their likelihood of leaving." /><div className="prediction-layout"><div className="panel form-panel"><div className="panel-heading"><div><h2>Customer profile</h2><p>Complete the customer and service details below.</p></div><span className="required-note">* Required fields</span></div><ErrorMessage>{error}</ErrorMessage><CustomerForm onSubmit={submit} busy={busy} /></div><aside className="prediction-aside">{result ? <ResultCard result={result} /> : <div className="empty-result"><div className="empty-graphic"><BrainCircuit size={25} /></div><h3>Your result will appear here</h3><p>Fill in the customer profile and run a prediction to see the churn probability and risk band.</p><div className="risk-guide"><span><i className="risk-dot low-dot" />Low <small>&lt; 35%</small></span><span><i className="risk-dot medium-dot" />Medium <small>35–64%</small></span><span><i className="risk-dot high-dot" />High <small>≥ 65%</small></span></div></div>}  <div className="privacy-card"><ShieldCheck size={17} /><p><strong>Local prediction history</strong><span>Prediction inputs are saved to the configured database for review.</span></p></div></aside></div></>;
}

function BatchPage() {
  const [file, setFile] = useState(null);
  const [response, setResponse] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function upload(event) {
    event.preventDefault();
    if (!file) { setError("Choose a CSV file first."); return; }
    setBusy(true); setError(""); setResponse(null);
    const body = new FormData(); body.append("file", file);
    try { setResponse(await apiRequest("/api/predictions/batch", { method: "POST", body })); }
    catch (issue) { setError(issue.message); }
    finally { setBusy(false); }
  }
  function chooseFile(nextFile) {
    setFile(nextFile);
    setError("");
    setResponse(null);
  }
  const sampleHeaders = Object.keys(initialCustomer).filter((field) => field !== "customerID").join(",");
  return <><PageHeading eyebrow="BULK ANALYSIS" title="Batch predictions" description="Run churn predictions for up to 1,000 customers in one CSV upload." /><div className="batch-layout"><div className="panel batch-panel"><div className="panel-heading"><div><h2>Upload customer data</h2><p>CSV format · Maximum 5 MB · Up to 1,000 rows</p></div><FileUp size={20} className="panel-heading-icon" /></div><form onSubmit={upload}><label className="upload-zone" onDragOver={(event) => event.preventDefault()} onDrop={(event) => { event.preventDefault(); chooseFile(event.dataTransfer.files?.[0] || null); }}><input type="file" accept=".csv,text/csv" onChange={(event) => chooseFile(event.target.files?.[0] || null)} /><div className="upload-icon"><FileUp size={23} /></div><strong>{file ? file.name : "Drop your CSV file here"}</strong><span>{file ? `${(file.size / 1024).toFixed(1)} KB · Ready to upload` : "or click to browse from your computer"}</span><em>CSV only · 5 MB maximum</em></label><ErrorMessage>{error}</ErrorMessage><button className="button button-primary" disabled={busy || !file}>{busy ? <><span className="button-spinner" /> Processing rows...</> : <><Sparkles size={16} /> Run batch prediction</>}</button></form><div className="csv-guide"><strong>Required columns</strong><p>Headers must match the customer profile fields. <code>customerID</code> is optional; <code>Churn</code> and other extra columns are ignored.</p><details><summary>Show expected fields</summary><code className="code-block">{sampleHeaders}</code></details></div>{response && <div className="batch-summary"><ShieldCheck size={19} /><div><strong>{response.count} predictions complete</strong><span>Results saved in prediction history.</span></div><a href="/history" className="text-link">View history <ArrowUpRight size={14} /></a></div>}</div><div className="batch-info"><div className="info-icon"><CircleHelp size={20} /></div><h3>Getting a reliable result</h3><p>Make sure columns use the same labels as the training dataset, such as “Month-to-month” for contracts and “Fiber optic” for internet service.</p><div className="info-divider" /><div className="info-check"><ShieldCheck size={15} /><span>Rows are validated before predictions run</span></div><div className="info-check"><ShieldCheck size={15} /><span>Invalid uploads return row-level errors</span></div><div className="info-check"><ShieldCheck size={15} /><span>Every prediction is available in history</span></div></div></div></>;
}

function HistoryPage() {
  const [search, setSearch] = useState("");
  const [risk, setRisk] = useState("");
  const [history, setHistory] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => { apiRequest("/api/predictions/history").then(setHistory).catch((issue) => setError(issue.message)); }, []);
  async function filter(event) {
    event.preventDefault(); setError("");
    const params = new URLSearchParams();
    if (search) params.set("search", search);
    if (risk) params.set("risk", risk);
    try { setHistory(await apiRequest(`/api/predictions/history?${params}`)); }
    catch (issue) { setError(issue.message); }
  }
  return <><PageHeading eyebrow="YOUR ACTIVITY" title="Prediction history" description="Review and filter customer churn predictions made in this workspace." /><section className="panel history-panel"><form className="table-toolbar" onSubmit={filter}><div className="search-field"><Search size={16} /><input placeholder="Search customer ID..." value={search} onChange={(event) => setSearch(event.target.value)} /></div><select value={risk} onChange={(event) => setRisk(event.target.value)} aria-label="Filter by risk"><option value="">All risk levels</option><option>Low</option><option>Medium</option><option>High</option></select><button className="button button-secondary">Apply filters</button><span className="record-count">{history ? `${history.total} record${history.total === 1 ? "" : "s"}` : ""}</span></form><ErrorMessage>{error}</ErrorMessage>{!history ? <Loading /> : history.items.length === 0 ? <div className="empty-table"><Clock3 size={24} /><strong>No predictions found</strong><span>Run a customer prediction or adjust your filters.</span></div> : <div className="table-scroll"><table><thead><tr><th>Customer</th><th>Prediction</th><th>Probability</th><th>Risk</th><th>Type</th><th>Date and time</th></tr></thead><tbody>{history.items.map((row) => <tr key={row.id}><td><strong className="customer-id">{row.customer_id}</strong><small>Prediction #{row.id}</small></td><td><span className={`outcome ${row.predicted_churn ? "outcome-churn" : "outcome-stay"}`}><i />{row.predicted_churn ? "Likely to churn" : "Likely to stay"}</span></td><td>{(row.probability * 100).toFixed(1)}%</td><td><span className={`risk-pill risk-pill-${row.risk.toLowerCase()}`}>{row.risk}</span></td><td><span className="source-label">{row.source}</span></td><td>{new Date(row.created_at).toLocaleString()}</td></tr>)}</tbody></table></div>}</section></>;
}

function ModelsPage() {
  const [metrics, setMetrics] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => { apiRequest("/api/models/metrics").then(setMetrics).catch((issue) => setError(issue.message)); }, []);
  if (error) return <><PageHeading eyebrow="MODEL EVALUATION" title="Model performance" description="Compare model iterations on the same stratified test split." /><ErrorMessage>{error}</ErrorMessage></>;
  if (!metrics) return <Loading label="Loading model evaluation..." />;
  const names = { iteration_1: "Baseline logistic regression", iteration_2: "Improved logistic regression", iteration_3: "Tuned random forest" };
  const rows = Object.entries(metrics.models).map(([key, result]) => ({ key, name: names[key], ...result }));
  const chartData = rows.map((row) => ({ name: row.name.replace(" regression", "").replace(" logistic", " LR"), Accuracy: row.accuracy, Precision: row.precision, Recall: row.recall, "F1 score": row.f1_score, "ROC-AUC": row.roc_auc }));
  const selected = rows.find((row) => row.key === metrics.selected_model);
  return <><PageHeading eyebrow="MODEL EVALUATION" title="Model performance" description="Compare model iterations measured on the same held-out customer sample." action={<span className="dataset-badge"><span /> REAL DATASET · {metrics.dataset_rows.toLocaleString()} ROWS</span>} /><div className="model-summary"><div className="model-summary-icon"><BrainCircuit size={20} /></div><div><span>Production model selected by held-out ROC-AUC</span><strong>{selected?.name}</strong></div><span className="selected-badge"><ShieldCheck size={14} /> Active model</span></div><div className="dashboard-grid model-grid"><section className="panel chart-panel wide-panel"><div className="panel-heading"><div><h2>Metric comparison</h2><p>Higher is better · scores range from 0 to 1</p></div></div><ResponsiveContainer width="100%" height={310}><BarChart data={chartData} margin={{ top: 14, right: 8, left: -18, bottom: 5 }}><CartesianGrid stroke="#edf0f5" vertical={false} /><XAxis dataKey="name" tickLine={false} axisLine={false} tick={{ fill: "#8290a5", fontSize: 10 }} /><YAxis domain={[0, 1]} tickLine={false} axisLine={false} tick={{ fill: "#8290a5", fontSize: 11 }} /><Tooltip formatter={(value) => Number(value).toFixed(3)} /><Legend iconType="circle" wrapperStyle={{ fontSize: 11 }} /><Bar dataKey="Accuracy" fill="#4268e8" radius={[4, 4, 0, 0]} /><Bar dataKey="Precision" fill="#34a98b" radius={[4, 4, 0, 0]} /><Bar dataKey="Recall" fill="#f4b24f" radius={[4, 4, 0, 0]} /><Bar dataKey="F1 score" fill="#a186e9" radius={[4, 4, 0, 0]} /><Bar dataKey="ROC-AUC" fill="#f28a71" radius={[4, 4, 0, 0]} /></BarChart></ResponsiveContainer></section><section className="panel chart-panel"><div className="panel-heading"><div><h2>Evaluation setup</h2><p>Held-out test methodology</p></div></div><div className="method-list"><div><span>Dataset</span><strong>{metrics.dataset}</strong></div><div><span>Training rows</span><strong>{metrics.train_rows.toLocaleString()}</strong></div><div><span>Test rows</span><strong>{metrics.test_rows.toLocaleString()}</strong></div><div><span>Split strategy</span><strong>80 / 20 · stratified</strong></div><div><span>Random seed</span><strong>{metrics.random_state}</strong></div><div><span>Selected model</span><strong>{metrics.selected_model.replace("_", " ")}</strong></div></div><div className="threshold-note"><strong>Risk category thresholds</strong><span>Low: &lt; 35% · Medium: 35–64% · High: ≥ 65%</span></div></section></div><section className="panel model-table-panel"><div className="panel-heading"><div><h2>Detailed evaluation</h2><p>Precision, recall, and F1 use churn as the positive class.</p></div></div><div className="table-scroll"><table><thead><tr><th>Model iteration</th><th>Accuracy</th><th>Precision</th><th>Recall</th><th>F1 score</th><th>ROC-AUC</th><th>Confusion matrix</th></tr></thead><tbody>{rows.map((row) => <tr key={row.key}><td><strong>{row.name}</strong>{row.key === metrics.selected_model && <span className="inline-selected">ACTIVE</span>}</td><td>{row.accuracy.toFixed(3)}</td><td>{row.precision.toFixed(3)}</td><td>{row.recall.toFixed(3)}</td><td>{row.f1_score.toFixed(3)}</td><td><strong>{row.roc_auc.toFixed(3)}</strong></td><td><span className="matrix-value">TN {row.confusion_matrix[0][0]} · FP {row.confusion_matrix[0][1]}<br />FN {row.confusion_matrix[1][0]} · TP {row.confusion_matrix[1][1]}</span></td></tr>)}</tbody></table></div></section><p className="method-footnote">All preprocessing is fitted within each training fold only. Iteration 3 parameters: {JSON.stringify(metrics.tuned_random_forest_parameters)}.</p></>;
}

function LoginPage({ onLogin }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function submit(event) {
    event.preventDefault(); setError(""); setBusy(true);
    try { const result = await login(email, password); onLogin(result.access_token); }
    catch (issue) { setError(issue.message); }
    finally { setBusy(false); }
  }
  return <main className="login-page"><div className="login-decoration decoration-one" /><div className="login-decoration decoration-two" /><section className="login-card"><div className="login-brand"><div className="brand-mark"><ShieldCheck size={22} /></div><div><strong>finguard<span>ai</span></strong><small>CHURN INTELLIGENCE</small></div></div><div className="login-heading"><span className="eyebrow">WELCOME BACK</span><h1>Sign in to your workspace</h1><p>Your customer intelligence, in one place.</p></div><form onSubmit={submit} className="login-form"><label className="field"><span>Email address</span><input type="email" required value={email} onChange={(event) => setEmail(event.target.value)} autoComplete="username" /></label><label className="field"><span>Password</span><input type="password" required value={password} onChange={(event) => setPassword(event.target.value)} autoComplete="current-password" /></label><ErrorMessage>{error}</ErrorMessage><button className="button button-primary login-submit" disabled={busy}>{busy ? <><span className="button-spinner" /> Signing in...</> : "Sign in to FinGuard"}</button></form><div className="demo-hint"><ShieldCheck size={15} /><span>Set your demo credentials in <code>backend/.env</code> before signing in.</span></div></section><span className="login-footer">FinGuard AI · Customer churn prediction platform</span></main>;
}

export default App;

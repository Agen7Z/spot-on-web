import { useMutation, useQuery } from "@tanstack/react-query";
import { CalendarDays, ChartNoAxesCombined, CircleHelp, ClipboardPlus, Heart, House, LogOut, Settings } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, NavLink, Navigate, Outlet, Route, Routes, useLocation } from "react-router-dom";
import { api, loadSession, saveSession } from "./api";
import { checkReadiness } from "./health";
import { AuthPage, Landing, Onboarding, Unsubscribe } from "./pages/auth";
import { CalendarPage } from "./pages/calendar";
import { CarePage, DashboardPage, InsightsPage } from "./pages/dashboard";
import { ForecastPreviewPage } from "./pages/forecast-preview";
import { LogPage } from "./pages/log";
import { PreviewPeriodLog } from "./pages/preview-period-log";
import { PrivacyPage, PrivacyPolicy, SettingsPage } from "./pages/settings";
import { PreviewJournalProvider } from "./preview-journal";
import type { Session } from "./types";
import { Brand, ErrorNotice, Pending } from "./ui";

const tabs = [
  { to: "/home", label: "Home", icon: House },
  { to: "/calendar", label: "Calendar", icon: CalendarDays },
  { to: "/log", label: "Log", icon: ClipboardPlus },
  { to: "/care", label: "Care", icon: Heart },
  { to: "/insights", label: "Insights", icon: ChartNoAxesCombined },
];

function AppLayout({ session }: { session: Session }) {
  const readOnly = session.user.public_demo;
  const logout = useMutation({
    mutationFn: () => api("/auth/logout", { method: "POST" }),
    onSuccess: () => saveSession(null),
  });
  return <div className="app-shell">
    <a className="skip-link" href="#page-main">Skip to content</a>
    <aside className="sidebar">
      <Brand />
      <nav aria-label="Main navigation" className="navigation">
        {tabs.map(({ to, label, icon: Icon }) =>
          <NavLink key={to} to={to}><Icon size={19} />{readOnly && to === "/home" ? "Forecast" : label}</NavLink>)}
      </nav>
      <div className="sidebar-bottom">
        <NavLink className="settings-link" to={readOnly ? "/privacy" : "/settings"}><Settings size={18} /> {readOnly ? "Privacy" : "Settings"}</NavLink>
        <button className="text-button signout" type="button" onClick={() => logout.mutate()}><LogOut size={17} /> Sign out</button>
      </div>
    </aside>
    <div className="workspace">
      <header className="topbar"><div className="mobile-brand"><Brand /></div>
        <span className="workspace-label">{readOnly ? "Cycle journal" : session.user.demo ? "Synthetic demo" : "Academic prototype"}</span>
        <div className="top-actions">
          <Link aria-label="Privacy policy" to="/privacy-policy"><CircleHelp size={20} /></Link>
          <Link aria-label={readOnly ? "Privacy" : "Settings"} className="avatar" to={readOnly ? "/privacy" : "/settings"}>
            {session.user.demo && !readOnly ? "D" : session.user.email[0].toUpperCase()}
          </Link>
        </div>
      </header>
      <main id="page-main" className="page-content">
        <ErrorNotice error={logout.error} retry={() => logout.mutate()} />
        <Outlet />
      </main>
    </div>
  </div>;
}

function Guard({ session, tracking = true }: { session: Session | null; tracking?: boolean }) {
  if (!session) return <Navigate to="/login" replace />;
  if (tracking && !session.onboarded) return <Navigate to="/onboarding" replace />;
  return <Outlet />;
}

function Setup() {
  const [attempt, setAttempt] = useState(0);
  const query = useQuery({
    queryKey: ["setup", attempt], queryFn: ({ signal }) => checkReadiness(signal).then(() => true),
    retry: false,
  });
  return <main className="public-shell"><Brand /><section className="panel auth-panel">
    <h1>Spot-On</h1><h2>Local setup</h2>
    <p role="status">{query.isPending ? "Checking the local service…" : query.isSuccess ?
      "API and database connected." : "The local service is unavailable."}</p>
    <button className="button primary" disabled={query.isPending} onClick={() => setAttempt(attempt + 1)}>Check again</button>
  </section></main>;
}

function Journal() {
  const request = useQuery({ queryKey: ["session"], queryFn: ({ signal }) => loadSession(signal) });
  const { pathname } = useLocation();
  useEffect(() => { window.scrollTo(0, 0); }, [pathname]);

  if (request.isPending) return <main className="public-shell"><Brand /><Pending label="Opening Spot-On…" /></main>;
  if (request.error) return <main className="public-shell"><Brand /><ErrorNotice error={request.error} retry={() => void request.refetch()} /></main>;
  const session = request.data ?? null;
  const readOnly = session?.user.public_demo ?? false;
  return <PreviewJournalProvider key={session?.user.id ?? "signed-out"}><Routes>
    <Route path="/" element={<Landing session={session} />} />
    <Route path="/login" element={<AuthPage mode="login" />} />
    <Route path="/register" element={<AuthPage mode="register" />} />
    <Route path="/verify" element={<AuthPage mode="verify" />} />
    <Route path="/forgot" element={<AuthPage mode="forgot" />} />
    <Route path="/reset" element={<AuthPage mode="reset" />} />
    <Route path="/unsubscribe" element={<Unsubscribe />} />
    <Route path="/privacy-policy" element={<PrivacyPolicy />} />
    <Route element={<Guard session={session} tracking={false} />}>
      <Route path="/onboarding" element={readOnly ? <Navigate to="/home" replace /> : <Onboarding session={session!} />} />
      <Route element={session && <AppLayout session={session} />}>
        <Route path="/settings" element={readOnly ? <Navigate to="/privacy" replace /> : <SettingsPage session={session!} />} />
        <Route path="/privacy" element={<PrivacyPage session={session!} />} />
        <Route element={<Guard session={session} />}>
          <Route path="/home" element={readOnly ? <ForecastPreviewPage /> : <DashboardPage />} />
          <Route path="/calendar" element={<CalendarPage readOnly={readOnly} />} />
          <Route path="/log" element={readOnly ? <PreviewPeriodLog /> : <LogPage />} />
          <Route path="/care" element={<CarePage readOnly={readOnly} />} />
          <Route path="/insights" element={<InsightsPage preview={readOnly} />} />
        </Route>
      </Route>
    </Route>
    <Route path="*" element={<Navigate to="/" replace />} />
  </Routes></PreviewJournalProvider>;
}

export function App() {
  const { pathname } = useLocation();
  return pathname === "/setup" ? <Setup /> : <Journal />;
}

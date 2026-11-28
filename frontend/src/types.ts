export type Session = {
  user: { id: string; email: string; demo: boolean; login_method: "google" | "password"; public_demo: boolean };
  csrf_token: string;
  onboarded: boolean;
};
export type Page<T> = { items: T[]; next_offset: number | null };
export type Prediction = {
  predicted_start: string | null; window_start: string | null; window_end: string | null;
  method: string | null; history_count: number; uncertainty: string; overdue: boolean;
  algorithm_version: string; explanation: string;
};
export type Phase = {
  phase: string; basis: "recorded" | "estimated" | "unknown"; explanation: string;
};
export type Period = {
  id: string; start_date: string; end_date: string | null; revision: number;
  history_gap: boolean; end_unknown: boolean; duration: number | null;
};
export type Symptom = { slug: string; name: string };
export type SymptomEntry = {
  slug: string; severity: number; duration_hours: number | null; qualifiers: string[];
};
export type Safety = { level: string; title: string; message: string; source_url: string | null };
export type DailyLog = {
  local_date: string; revision: number; flow: string | null; mood: string | null;
  sleep_hours: number | null; notes: string | null; no_symptoms: boolean;
  symptoms: SymptomEntry[]; safety_flags: string[]; safety: Safety | null;
};
export type CareItem = {
  id: string; category: string; title: string; body: string; precaution: string | null;
  reason: string; source_url: string; review_status: string; evidence_label: string;
};
export type Care = { items: CareItem[]; safety: Safety | null; phase: string; guide?: string };
export type Dashboard = {
  local_date: string; prediction: Prediction; phase: Phase; care: Care; checkin: DailyLog | null;
};
export type Profile = {
  timezone: string; display_name: string | null; adult_confirmed: boolean;
  tracking_only: boolean; cycle_context: string | null;
};
export type Preferences = {
  usual_cycle_days: number | null; dietary: string[]; exclusions: string[];
  reminders_enabled: boolean; reminder_offsets: number[]; local_send_time: string;
  email_detail_opt_in: boolean;
};
export type Summary = {
  count: number; mean: number | null; median: number | null; shortest: number | null;
  longest: number | null; range: number | null; sd: number | null;
};
export type Insights = {
  lengths: Summary; durations: Summary; observations: { code: string; message: string }[];
  missing_history_count: number; symptoms: { name: string; count: number }[];
  accuracy: { count: number; mae: number; window_coverage: number; mean_width: number } | null;
};
export type History = { start_date: string; duration: number | null; length: number | null; history_gap: boolean; end_unknown: boolean };
export type Consent = { purpose: string; policy_version: string; granted: boolean; created_at: string };

import { createContext, useContext, useState } from "react";
import type { ReactNode } from "react";
import { isRecordedDay } from "./forecast-preview";

export type PreviewPeriod = {
  id: string;
  start: string;
  end: string;
  ongoing: boolean;
};

type PreviewJournal = {
  periods: PreviewPeriod[];
  savePeriods: (periods: PreviewPeriod[]) => void;
};

const PreviewJournalContext = createContext<PreviewJournal | null>(null);

export function PreviewJournalProvider({ children }: { children: ReactNode }) {
  const [periods, savePeriods] = useState<PreviewPeriod[]>([]);
  return <PreviewJournalContext.Provider value={{ periods, savePeriods }}>
    {children}
  </PreviewJournalContext.Provider>;
}

export function usePreviewJournal(): PreviewJournal {
  const journal = useContext(PreviewJournalContext);
  if (!journal) throw new Error("The preview journal requires its provider.");
  return journal;
}

export function validatePreviewPeriod(period: PreviewPeriod, others: PreviewPeriod[], today: string): string | null {
  if (!isRecordedDay(period.start, today) || (period.end && !isRecordedDay(period.end, today))) {
    return "Enter valid period dates up to today.";
  }
  if (period.end && period.end < period.start) return "The end date must be on or after the start date.";

  const lastDay = (entry: PreviewPeriod) => entry.end || (entry.ongoing ? today : entry.start);
  if (others.some((entry) => entry.id !== period.id &&
    entry.start <= lastDay(period) && period.start <= lastDay(entry))) {
    return "These dates overlap another period. Check the log and finish any ongoing period first.";
  }
  return null;
}

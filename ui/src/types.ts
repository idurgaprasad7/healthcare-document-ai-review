export type Field = { value: string; evidence: string };
export type Result = {
  file: string;
  label: string;
  predicted: string;
  confidence: number;
  evidence: string[];
  fields: Record<string, Field>;
  ocr_conf: number;
  needs_review: boolean;
  issues: string[];
};
export type Decision = {
  file: string;
  reviewer: string;
  action: "accept" | "override";
  ai_label: string;
  new_label?: string;
  field_changes?: Record<string, string>;
  comment?: string;
};
export const LABELS = ["claim", "prior_auth", "lab_report", "referral", "discharge_summary"] as const;

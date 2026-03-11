export type RiskBand = "high" | "medium" | "low";

export type Donor = {
  id: number;
  full_name: string;
  email: string;
};

export type RiskScore = {
  donor: Donor;
  churn_risk: number;
  risk_band: RiskBand;
  top_signals: string[];
};

export type DonorDetail = {
  donor: Donor;
  churn_risk: number;
  risk_band: RiskBand;
  top_signals: string[];
  last_donation_on: string | null;
  lifetime_total_usd: number;
  email_open_rate_8w: number | null;
  events_last_6m: number;
};

export type MessageResponse = {
  donor_id: number;
  subject: string;
  body: string;
  used_llm: boolean;
};

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

async function http<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "content-type": "application/json",
      ...(init?.headers ?? {})
    }
  });
  if (!res.ok) throw new Error(`${res.status} ${await res.text()}`);
  return (await res.json()) as T;
}

export function listDonors(): Promise<RiskScore[]> {
  return http<RiskScore[]>("/donors");
}

export function getDonor(id: number): Promise<DonorDetail> {
  return http<DonorDetail>(`/donors/${id}`);
}

export function generateMessage(donorId: number): Promise<MessageResponse> {
  return http<MessageResponse>("/messages", {
    method: "POST",
    body: JSON.stringify({ donor_id: donorId, tone: "warm", channel: "email" })
  });
}


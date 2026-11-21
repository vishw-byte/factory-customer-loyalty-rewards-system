export interface HealthResponse {
  status: string;
  environment: string;
  version: string;
  timestamp: string;
}

export interface MetricCardProps {
  title: string;
  value: string | number;
  change?: string;
  icon?: string;
}

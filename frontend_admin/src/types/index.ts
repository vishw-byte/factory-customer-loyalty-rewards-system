// TypeScript interfaces matching backend models and schemas

export interface HealthResponse {
  status: string;
  environment: string;
  version: string;
  timestamp: string;
}

export type UserRole = 'CUSTOMER' | 'ADMIN';
export type UserStatus = 'ACTIVE' | 'SUSPENDED' | 'LOCKED';

export interface User {
  id: string;
  email: string;
  full_name: string;
  phone?: string | null;
  role: UserRole;
  status: UserStatus;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

// ---------------------------------------------------------------------------
// Product Types
// ---------------------------------------------------------------------------

export interface Product {
  id: string;
  name: string;
  sku: string;
  description?: string | null;
  category: string;
  default_points: number;
  packaging_type: string;
  image_url?: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface ProductCreate {
  name: string;
  sku: string;
  description?: string | null;
  category?: string;
  default_points: number;
  packaging_type?: string;
  image_url?: string | null;
  is_active?: boolean;
}

export interface ProductUpdate {
  name?: string;
  sku?: string;
  description?: string | null;
  category?: string;
  default_points?: number;
  packaging_type?: string;
  image_url?: string | null;
  is_active?: boolean;
}

// ---------------------------------------------------------------------------
// Batch Types
// ---------------------------------------------------------------------------

export type BatchStatus = 'DRAFT' | 'PENDING_GENERATION' | 'ACTIVE' | 'EXPIRED' | 'VOID';

export interface Batch {
  id: string;
  product_id: string;
  batch_number: string;
  quantity: number;
  manufacturing_date: string;
  expiry_date?: string | null;
  points_override?: number | null;
  status: BatchStatus;
  generated_count: number;
  claimed_count: number;
  product?: Product;
  created_at: string;
  updated_at: string;
}

export interface BatchCreate {
  product_id: string;
  batch_number: string;
  quantity: number;
  manufacturing_date: string;
  expiry_date?: string | null;
  points_override?: number | null;
  status?: BatchStatus;
}

export interface BatchUpdate {
  batch_number?: string;
  manufacturing_date?: string;
  expiry_date?: string | null;
  quantity?: number;
  points_override?: number | null;
}

// ---------------------------------------------------------------------------
// Code Types
// ---------------------------------------------------------------------------

export type CodeStatus = 'ACTIVE' | 'REDEEMED' | 'REVOKED' | 'VOID' | 'EXPIRED';

export interface CodeResponse {
  id: string;
  batch_id: string;
  serial_number: string;
  status: CodeStatus;
  created_at: string;
  redeemed_at?: string | null;
  revoked_at?: string | null;
}

export interface CodeGenerateRequest {
  quantity: number;
  reference?: string;
}

export interface CodeGenerateResponse {
  batch_id: string;
  batch_number: string;
  codes_generated: number;
  total_batch_generated: number;
  remaining_batch_capacity: number;
  message: string;
}

export interface CodeRevokeResponse {
  id: string;
  serial_number: string;
  status: CodeStatus;
  revoked_at: string;
  message: string;
}

export interface ExportStatusResponse {
  batch_id: string;
  is_available: boolean;
  download_count: number;
  max_downloads: number;
  expires_at?: string | null;
  is_finalized: boolean;
  message: string;
}

export interface ExportFinalizeResponse {
  batch_id: string;
  is_finalized: boolean;
  message: string;
}

// ---------------------------------------------------------------------------
// Reward Types
// ---------------------------------------------------------------------------

export type RewardStatus = 'ACTIVE' | 'INACTIVE';
export type RewardType = 'PHYSICAL_GOOD' | 'DIGITAL_VOUCHER';

export interface Reward {
  id: string;
  name: string;
  description?: string | null;
  image_url?: string | null;
  points_required: number;
  stock_quantity: number;
  redeemed_count: number;
  status: RewardStatus;
  created_at: string;
  updated_at: string;
}

export interface RewardCreate {
  name: string;
  description?: string | null;
  image_url?: string | null;
  points_required: number;
  stock_quantity: number;
  status?: RewardStatus;
}

export interface RewardUpdate {
  name?: string;
  description?: string | null;
  image_url?: string | null;
  points_required?: number;
  stock_quantity?: number;
}

// ---------------------------------------------------------------------------
// Redemption & Fulfillment Types
// ---------------------------------------------------------------------------

export type RedemptionStatus = 'PENDING' | 'SHIPPED' | 'DELIVERED' | 'CANCELLED' | 'REJECTED';

export interface AdminRedemptionResponse {
  id: string;
  customer_id: string;
  customer_email?: string | null;
  reward_id: string;
  reward_name: string;
  reward_type: string;
  points_spent: number;
  status: RedemptionStatus;
  created_at: string;
  updated_at: string;
  shipped_at?: string | null;
  delivered_at?: string | null;
  cancelled_at?: string | null;
}

export interface AdminRedemptionDetailResponse extends AdminRedemptionResponse {
  shipping_address?: string | null;
  tracking_number?: string | null;
  rejection_reason?: string | null;
  customer_name?: string | null;
  idempotency_key?: string | null;
}

export interface RedemptionStatusUpdate {
  status: RedemptionStatus;
  tracking_number?: string | null;
  rejection_reason?: string | null;
  notes?: string | null;
}

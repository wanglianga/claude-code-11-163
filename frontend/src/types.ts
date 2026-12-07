// 与后端 schemas 对应的类型定义

export type Role = 'pm' | 'translator' | 'reviewer'
export type TranslationStatus = 'empty' | 'draft' | 'submitted' | 'approved'

export interface LoginUser {
  username: string
  display_name: string
  role: string
  roles: Role[]
}

export interface MessageKeyDto {
  id: number
  key: string
  page_code: string
  page_name: string
  context_tag: string
  description: string
  sample_data: Record<string, unknown>
  source_template: unknown
  current_revision: number
  is_deleted: boolean
}

export interface TranslationDto {
  id: number
  key_id: number
  key: string
  page_code: string
  context_tag: string
  language: string
  target_template: unknown | null
  status: TranslationStatus
  source_revision: number
  current_revision: number
  stale: boolean
  suggested: boolean
  last_translator: string | null
  last_reviewer: string | null
  source_template: unknown
  sample_data: Record<string, unknown>
}

export interface PrefillResult {
  strategy: 'cross_context' | 'context_bound'
  suggested: number
  skipped_already_filled: number
  suggestions: Array<{
    target_key: string
    donor_key: string
    context_tag: string
    target_template: unknown
  }>
}

export interface ReleaseItem {
  key: string
  page_code: string
  context_tag: string
  source_revision: number
  source_template: unknown
  target_template: unknown
  is_fallback: boolean
  reviewer: string | null
}

export interface ReleaseBatch {
  id: number
  batch_no: string
  language: string
  total_keys: number
  translated_count: number
  fallback_count: number
  created_by: string
  created_at: string
  items: ReleaseItem[]
  missing_keys?: Array<{ key: string; reason: string }>
}

export interface SamplePageItem {
  key: string
  context_tag: string
  is_fallback: boolean
  source_revision: number
  raw_template: unknown
  text: string | null
  error?: string
}

export interface SamplePage {
  page_code: string
  batch_no: string
  language: string
  variables: Record<string, unknown>
  items: SamplePageItem[]
  errors: Array<{ key: string; error: string }>
}

export interface EventRow {
  id: number
  actor: string
  action: string
  target: string
  detail: string
  created_at: string
}

export interface Stats {
  language: string
  total: number
  by_status: Record<TranslationStatus, number>
  stale_count: number
  open_suggestions: number
}

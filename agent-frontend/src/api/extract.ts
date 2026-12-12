import { request } from './http'
import type { ResumeInfo, ResumeRequest } from '@/types/extract'

export function extractResume(payload: ResumeRequest): Promise<ResumeInfo> {
  return request<ResumeInfo>('/extract/resume', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}
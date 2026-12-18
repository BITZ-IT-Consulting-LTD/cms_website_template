import { titleCase } from './filters'

export const REPORT_CATEGORIES = {
  CHILD_PROTECTION: 'Child Protection',
  GBV: 'Gender-Based Violence',
  MIGRANT: 'Migrant Worker',
  PSEA: 'PSEA'
}

export const REPORT_STATUSES = {
  PENDING: 'Pending Review',
  IN_PROGRESS: 'In Progress',
  ESCALATED: 'Escalated',
  FORWARDED: 'Forwarded to OpenCHS',
  RESOLVED: 'Resolved',
  CLOSED: 'Closed'
}

export const REPORTING_FOR = {
  SELF: 'Self',
  ADULT_OTHER: 'Adult (Other)',
  CHILD: 'Child',
  MULTIPLE: 'Multiple People',
  UNSPECIFIED: 'Unspecified'
}

export const isFinished = (report) => report.status === 'RESOLVED' || report.status === 'CLOSED'

// Intake stores incident types as codes ("SEXUAL_VIOLENCE") or as typed text;
// only codes are reformatted.
export const incidentTypeLabel = (value) =>
  !value ? '' : /^[A-Z_]+$|^[a-z]+(_[a-z]+)+$/.test(value) ? titleCase(value) : value

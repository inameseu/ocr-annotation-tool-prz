export const MIN_ZOOM = 0.1;
export const MAX_ZOOM = 20;
export const CLOSE_THRESHOLD = 10;

export const SHAPE_COLORS = {
  accepted: { stroke: '#16a34a', fill: 'rgba(22, 163, 74, 0.12)' },
  pending: { stroke: '#eab308', fill: 'rgba(234, 179, 8, 0.12)' },
  selected: { stroke: '#3b82f6', fill: 'rgba(59, 130, 246, 0.2)' },
  draft: { stroke: '#3b82f6', fill: 'rgba(59, 130, 246, 0.15)' },
} as const;

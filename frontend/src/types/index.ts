export type {
  AnnotationOut,
  AnnotationCreate,
  AnnotationUpdate,
  AnnotationStatus,
  AnnotationType,
  AnnotationSource,
  ImageOut,
  ImageStatus,
  ImageListOut,
  PointSchema,
  UserOut,
  UserListOut,
  UserUpdate,
  OcrJobOut,
} from '../api/generated/types.gen';

export interface Point {
  x: number;
  y: number;
}

export interface BBox {
  x: number;
  y: number;
  w: number;
  h: number;
}

export type Mode = 'select' | 'rect' | 'polygon' | 'pan';

export interface DraftRect {
  type: 'rect';
  start: Point;
  end: Point;
}

export interface DraftPolygon {
  type: 'polygon';
  points: Point[];
}

export type Draft = DraftRect | DraftPolygon;

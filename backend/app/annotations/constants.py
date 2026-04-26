from enum import StrEnum


class AnnotationType(StrEnum):
    RECT = "rect"
    POLYGON = "polygon"


class AnnotationSource(StrEnum):
    MANUAL = "manual"
    OCR = "ocr"


class AnnotationStatus(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"

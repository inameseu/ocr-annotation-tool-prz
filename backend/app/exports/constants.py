from enum import StrEnum


class ExportFormat(StrEnum):
    COCO = "coco"
    PADDLE_REC = "paddle_rec"
    YOLO = "yolo"

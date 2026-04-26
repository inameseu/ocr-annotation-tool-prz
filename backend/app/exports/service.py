import asyncio
import json
import zipfile
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from uuid import UUID

from PIL import Image as PILImage
from PIL import ImageDraw
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.annotations.constants import AnnotationType
from app.annotations.models import Annotation
from app.exceptions import BadRequest
from app.exports.constants import ExportFormat
from app.exports.schemas import ExportRequest
from app.images import storage
from app.images.models import Image


def _safe_name(image: Image) -> str:
    suffix = Path(image.original_name).suffix.lower() or ".jpg"
    return f"{image.uuid.hex}{suffix}"


def _points(ann: Annotation) -> list[tuple[float, float]]:
    return [(float(p["x"]), float(p["y"])) for p in ann.points]


def _bbox(pts: list[tuple[float, float]]) -> tuple[float, float, float, float]:
    xs = [x for x, _ in pts]
    ys = [y for _, y in pts]
    x0, y0 = min(xs), min(ys)
    return x0, y0, max(xs) - x0, max(ys) - y0


def _polygon_area(pts: list[tuple[float, float]]) -> float:
    n = len(pts)
    s = 0.0
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        s += x0 * y1 - x1 * y0
    return abs(s) / 2.0


async def _gather(
    session: AsyncSession, request: ExportRequest
) -> tuple[list[Image], list[Annotation]]:
    img_q = select(Image)
    if request.image_ids:
        img_q = img_q.where(Image.uuid.in_(request.image_ids))
    img_q = img_q.order_by(Image.created_at.asc())
    images = list((await session.execute(img_q)).scalars().all())
    if not images:
        raise BadRequest(detail="No images match the export request")

    uuids = [img.uuid for img in images]
    ann_q = select(Annotation).where(Annotation.image_uuid.in_(uuids))
    if request.status_filter:
        ann_q = ann_q.where(Annotation.status.in_(request.status_filter))
    if request.source_filter:
        ann_q = ann_q.where(Annotation.source.in_(request.source_filter))
    ann_q = ann_q.order_by(Annotation.id.asc())
    annotations = list((await session.execute(ann_q)).scalars().all())
    return images, annotations


def _readme(request: ExportRequest, n_images: int, n_anns: int) -> str:
    status_filter = (
        ", ".join(s.value for s in request.status_filter)
        if request.status_filter
        else "all"
    )
    source_filter = (
        ", ".join(s.value for s in request.source_filter)
        if request.source_filter
        else "all"
    )
    lines = [
        "Paddle Annotation Tool — export",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        f"Formats: {', '.join(f.value for f in request.formats)}",
        f"Status filter: {status_filter}",
        f"Source filter: {source_filter}",
        f"Images: {n_images}",
        f"Annotations: {n_anns}",
        "",
        "Notes:",
        "- COCO: transcription/confidence/source live under `attributes` per Label Studio convention.",
        "- YOLO: polygons reduced to axis-aligned bbox; class ids map to labels in labels/classes.txt.",
        "- PaddleOCR rec: only annotations with non-empty ocr_text are emitted; outside-polygon pixels masked white.",
    ]
    return "\n".join(lines) + "\n"


def _write_coco(
    zf: zipfile.ZipFile, images: list[Image], annotations: list[Annotation]
) -> None:
    img_id_by_uuid: dict[UUID, int] = {}
    coco_images = []
    for i, img in enumerate(images, start=1):
        img_id_by_uuid[img.uuid] = i
        coco_images.append(
            {
                "id": i,
                "file_name": f"images/{_safe_name(img)}",
                "width": img.width or 0,
                "height": img.height or 0,
            }
        )

    label_to_cat: dict[str, int] = {}
    coco_categories: list[dict] = []

    def cat_id(label: str | None) -> int:
        key = label or "text"
        if key not in label_to_cat:
            cid = len(label_to_cat) + 1
            label_to_cat[key] = cid
            coco_categories.append({"id": cid, "name": key, "supercategory": "text"})
        return label_to_cat[key]

    coco_anns = []
    for idx, ann in enumerate(annotations, start=1):
        if ann.image_uuid not in img_id_by_uuid:
            continue
        pts = _points(ann)
        x, y, w, h = _bbox(pts)
        seg = [c for xy in pts for c in xy]
        area = _polygon_area(pts) if ann.type == AnnotationType.POLYGON else w * h
        coco_anns.append(
            {
                "id": idx,
                "image_id": img_id_by_uuid[ann.image_uuid],
                "category_id": cat_id(ann.label),
                "bbox": [x, y, w, h],
                "segmentation": [seg],
                "area": area,
                "iscrowd": 0,
                "attributes": {
                    "transcription": ann.ocr_text,
                    "confidence": ann.confidence,
                    "source": ann.source,
                    "status": ann.status,
                },
            }
        )

    payload = {
        "info": {
            "description": "Paddle Annotation Tool export",
            "date_created": datetime.now(timezone.utc).isoformat(),
            "version": "1.0",
        },
        "licenses": [],
        "images": coco_images,
        "categories": coco_categories,
        "annotations": coco_anns,
    }
    zf.writestr("annotations.json", json.dumps(payload, indent=2))


def _write_yolo(
    zf: zipfile.ZipFile, images: list[Image], annotations: list[Annotation]
) -> None:
    img_by_uuid = {img.uuid: img for img in images}
    label_to_cls: dict[str, int] = {}

    def class_id(label: str | None) -> int:
        key = label or "text"
        if key not in label_to_cls:
            label_to_cls[key] = len(label_to_cls)
        return label_to_cls[key]

    lines_by_image: dict[UUID, list[str]] = {img.uuid: [] for img in images}
    for ann in annotations:
        img = img_by_uuid.get(ann.image_uuid)
        if not img or not img.width or not img.height:
            continue
        pts = _points(ann)
        x, y, w, h = _bbox(pts)
        cx = (x + w / 2) / img.width
        cy = (y + h / 2) / img.height
        nw = w / img.width
        nh = h / img.height
        lines_by_image[img.uuid].append(
            f"{class_id(ann.label)} {cx:.6f} {cy:.6f} {nw:.6f} {nh:.6f}"
        )

    for img in images:
        stem = Path(_safe_name(img)).stem
        body = "\n".join(lines_by_image[img.uuid])
        zf.writestr(f"labels/{stem}.txt", body + ("\n" if body else ""))

    if not label_to_cls:
        label_to_cls["text"] = 0
    sorted_classes = sorted(label_to_cls.items(), key=lambda kv: kv[1])
    zf.writestr(
        "labels/classes.txt",
        "\n".join(name for name, _ in sorted_classes) + "\n",
    )


def _write_paddle_rec(
    zf: zipfile.ZipFile, images: list[Image], annotations: list[Annotation]
) -> None:
    img_by_uuid = {img.uuid: img for img in images}
    cache: dict[UUID, PILImage.Image] = {}
    lines: list[str] = []
    try:
        for ann in annotations:
            text = (ann.ocr_text or "").strip()
            if not text:
                continue
            img = img_by_uuid.get(ann.image_uuid)
            if not img:
                continue
            if img.uuid not in cache:
                path = storage.get_file_path(img.image_dir, img.original_name)
                if not path.exists():
                    continue
                cache[img.uuid] = PILImage.open(path).convert("RGB")
            source = cache[img.uuid]
            pts = _points(ann)
            x, y, w, h = _bbox(pts)
            left = max(0, int(x))
            top = max(0, int(y))
            right = min(source.width, int(x + w))
            bottom = min(source.height, int(y + h))
            if right <= left or bottom <= top:
                continue
            crop = source.crop((left, top, right, bottom))
            if ann.type == AnnotationType.POLYGON:
                mask = PILImage.new("L", crop.size, 0)
                shifted = [(px - left, py - top) for px, py in pts]
                ImageDraw.Draw(mask).polygon(shifted, fill=255)
                white = PILImage.new("RGB", crop.size, (255, 255, 255))
                crop = PILImage.composite(crop, white, mask)
            buf = BytesIO()
            crop.save(buf, format="JPEG", quality=92)
            arcname = f"crop_img/{ann.uuid.hex}.jpg"
            zf.writestr(arcname, buf.getvalue())
            lines.append(f"{arcname}\t{text}")
    finally:
        for opened in cache.values():
            opened.close()
    zf.writestr("rec_gt.txt", "\n".join(lines) + ("\n" if lines else ""))


def _write_images(zf: zipfile.ZipFile, images: list[Image]) -> None:
    for img in images:
        path = storage.get_file_path(img.image_dir, img.original_name)
        if path.exists():
            zf.write(path, f"images/{_safe_name(img)}")


def _build_zip_sync(
    request: ExportRequest,
    images: list[Image],
    annotations: list[Annotation],
) -> bytes:
    buf = BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("README.txt", _readme(request, len(images), len(annotations)))
        if request.include_images:
            _write_images(zf, images)
        if ExportFormat.COCO in request.formats:
            _write_coco(zf, images, annotations)
        if ExportFormat.YOLO in request.formats:
            _write_yolo(zf, images, annotations)
        if ExportFormat.PADDLE_REC in request.formats:
            _write_paddle_rec(zf, images, annotations)
    return buf.getvalue()


async def build_export_zip(session: AsyncSession, request: ExportRequest) -> bytes:
    images, annotations = await _gather(session, request)
    return await asyncio.to_thread(_build_zip_sync, request, images, annotations)

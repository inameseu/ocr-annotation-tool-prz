from app.exceptions import BadRequest, Conflict, NotFound


class ImageNotFound(NotFound):
    def __init__(self):
        super().__init__(detail="Image not found")


class UnsupportedFileType(BadRequest):
    def __init__(self, mime_type: str):
        super().__init__(detail=f"Unsupported file type: {mime_type}")


class FileTooLarge(BadRequest):
    def __init__(self):
        super().__init__(detail="File exceeds maximum allowed size")


class ImageAlreadyExists(Conflict):
    def __init__(self):
        super().__init__(detail="Image already exists")

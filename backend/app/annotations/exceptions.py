from app.exceptions import NotFound


class AnnotationNotFound(NotFound):
    def __init__(self):
        super().__init__(detail="Annotation not found")

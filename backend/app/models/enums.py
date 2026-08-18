import enum


class DocumentType(str, enum.Enum):
    """Kinds of knowledge a user can save into their second brain."""

    NOTE = "note"
    PDF = "pdf"
    URL = "url"
    DOCUMENT = "document"
    MEETING = "meeting"
    LEARNING = "learning"
    JOB_DESCRIPTION = "job_description"
    PROJECT = "project"

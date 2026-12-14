import mimetypes

from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible
from vercel.blob import sync as blob


@deconstructible
class VercelBlobStorage(Storage):
    """Django file storage backed by Vercel Blob."""

    def __init__(self, access: str = "public"):
        self.access = access

    def _open(self, name, mode="rb"):
        result = blob.get_blob(name, access=self.access)
        return ContentFile(result.body, name=name)

    def _save(self, name, content):
        data = content.read()
        content_type = getattr(content, "content_type", None) or mimetypes.guess_type(name)[0]
        uploaded = blob.put_blob(
            name,
            data,
            access=self.access,
            content_type=content_type,
            add_random_suffix=True,
        )
        return uploaded.url

    def delete(self, name):
        if name:
            blob.delete_blob(name)

    def exists(self, name):
        # put_blob uses add_random_suffix=True so every upload is unique.
        return False

    def size(self, name):
        return blob.head_blob(name).size

    def url(self, name):
        if name.startswith(("http://", "https://")):
            return name
        return blob.head_blob(name).url

from django.urls import reverse
from rest_framework import serializers

from .models import Analysis, Conversation, Document
from .validators import validate_pdf_upload


def _file_exists(document: Document) -> bool:
    if not document.file or not document.file.name:
        return False
    try:
        return document.file.storage.exists(document.file.name)
    except Exception:
        return False


class DocumentSerializer(serializers.ModelSerializer):
    file_url = serializers.SerializerMethodField()
    file_available = serializers.SerializerMethodField()

    class Meta:
        model = Document
        fields = ["id", "title", "file", "file_url", "file_available", "uploaded_at"]
        read_only_fields = ["id", "file_url", "file_available", "uploaded_at"]

    def get_file_available(self, obj: Document) -> bool:
        return _file_exists(obj)

    def get_file_url(self, obj: Document) -> str | None:
        if not obj.pk:
            return None
        request = self.context.get("request")
        url = reverse("document-file", kwargs={"pk": obj.pk})
        if request is not None:
            return request.build_absolute_uri(url)
        return url

    def validate_title(self, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError("Title must be at least 2 characters long.")
        return value

    def validate_file(self, value):
        validate_pdf_upload(value)
        return value


class AnalysisSerializer(serializers.ModelSerializer):
    class Meta:
        model = Analysis
        fields = ["id", "document", "fee_perspective_analysis", "created_at"]
        read_only_fields = fields


class ConversationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Conversation
        fields = ["id", "document", "message", "is_fee", "timestamp"]
        read_only_fields = fields


class DocumentDetailSerializer(DocumentSerializer):
    analyses = AnalysisSerializer(many=True, read_only=True)
    conversations = ConversationSerializer(many=True, read_only=True)

    class Meta(DocumentSerializer.Meta):
        fields = [
            "id",
            "title",
            "file",
            "file_url",
            "file_available",
            "uploaded_at",
            "analyses",
            "conversations",
        ]
        read_only_fields = [
            "id",
            "file_url",
            "file_available",
            "uploaded_at",
            "analyses",
            "conversations",
        ]


class ChatRequestSerializer(serializers.Serializer):
    message = serializers.CharField(trim_whitespace=True, min_length=1, max_length=4000)

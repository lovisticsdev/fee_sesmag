import logging

from django.core.exceptions import ObjectDoesNotExist
from django.http import FileResponse
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action, api_view
from rest_framework.response import Response

from .fee_analyzer.analyzer import FeeAnalyzer, GeminiQuotaError, GeminiServiceError
from .models import Analysis, Conversation, Document
from .serializers import (
    AnalysisSerializer,
    ChatRequestSerializer,
    ConversationSerializer,
    DocumentDetailSerializer,
    DocumentSerializer,
)

logger = logging.getLogger(__name__)


def document_file_exists(document: Document) -> bool:
    """Return whether the database file pointer still resolves to a file on disk/storage."""
    if not document.file or not document.file.name:
        return False
    try:
        return document.file.storage.exists(document.file.name)
    except Exception:
        logger.exception("Could not check file availability for document %s", document.pk)
        return False


def open_document_file_or_response(document: Document):
    """Open a document file, or return a user-safe DRF response when it is missing."""
    if not document.file or not document.file.name:
        return Response(
            {"error": "No file is associated with this document."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if not document_file_exists(document):
        return Response(
            {
                "error": (
                    "The PDF file for this document is missing from storage. "
                    "Upload the document again or remove this stale document record."
                ),
                "code": "document_file_missing",
            },
            status=status.HTTP_410_GONE,
        )

    try:
        return document.file.open("rb")
    except FileNotFoundError:
        return Response(
            {
                "error": (
                    "The PDF file for this document is missing from storage. "
                    "Upload the document again or remove this stale document record."
                ),
                "code": "document_file_missing",
            },
            status=status.HTTP_410_GONE,
        )


@api_view(["GET"])
def health(request):
    return Response({"status": "ok"})


class AnalysisViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Analysis.objects.select_related("document").all().order_by("-created_at")
    serializer_class = AnalysisSerializer


class ConversationViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Conversation.objects.select_related("document").all().order_by("timestamp")
    serializer_class = ConversationSerializer


class DocumentViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    queryset = Document.objects.prefetch_related("analyses", "conversations").all()
    serializer_class = DocumentSerializer

    def get_serializer_class(self):
        if self.action == "retrieve":
            return DocumentDetailSerializer
        return DocumentSerializer

    @action(detail=True, methods=["post"])
    def analyze(self, request, pk=None):
        """Analyze a document from Fee's perspective using Gemini."""
        try:
            document = self.get_object()
            if not document.file:
                return Response(
                    {"error": "No file is associated with this document."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            existing_analysis = Analysis.objects.filter(document=document).first()
            if existing_analysis:
                return Response(
                    {
                        "message": "Analysis already exists.",
                        "fee_perspective_analysis": existing_analysis.fee_perspective_analysis,
                    }
                )

            opened_file = open_document_file_or_response(document)
            if isinstance(opened_file, Response):
                return opened_file

            with opened_file as pdf_file:
                analyzer = FeeAnalyzer()
                analysis_result = analyzer.analyze_document(pdf_file)

            Analysis.objects.create(document=document, fee_perspective_analysis=analysis_result)

            return Response(
                {"fee_perspective_analysis": analysis_result},
                status=status.HTTP_201_CREATED,
            )
        except ObjectDoesNotExist:
            return Response({"error": "Document not found."}, status=status.HTTP_404_NOT_FOUND)
        except ValueError as exc:
            logger.warning("Document analysis failed: %s", exc)
            return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except GeminiQuotaError as exc:
            logger.warning("Gemini quota error during analysis: %s", exc)
            payload = {"error": str(exc)}
            if exc.retry_after_seconds:
                payload["retry_after_seconds"] = exc.retry_after_seconds
            return Response(payload, status=status.HTTP_429_TOO_MANY_REQUESTS)
        except GeminiServiceError as exc:
            logger.warning("Gemini service error during analysis: %s", exc)
            return Response({"error": str(exc)}, status=exc.status_code)
        except Exception:
            logger.exception("Unexpected error in analyze endpoint")
            return Response(
                {"error": "Failed to analyze document."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @action(detail=True, methods=["post"])
    def chat(self, request, pk=None):
        """Chat with Fee about the latest document analysis."""
        try:
            document = self.get_object()
            serializer = ChatRequestSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            user_message = serializer.validated_data["message"]

            try:
                analysis = Analysis.objects.filter(document=document).latest("created_at")
            except Analysis.DoesNotExist:
                return Response(
                    {"error": "Document must be analyzed before chatting."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            prior_history = list(
                Conversation.objects.filter(document=document)
                .order_by("-timestamp")[:10]
                .values("message", "is_fee")
            )
            prior_history.reverse()

            user_message_obj = Conversation.objects.create(
                document=document,
                message=user_message,
                is_fee=False,
            )

            try:
                analyzer = FeeAnalyzer()
                fee_response = analyzer.get_fee_chat_response(
                    user_message=user_message,
                    analysis_context=analysis.fee_perspective_analysis,
                    conversation_history=prior_history,
                )
            except Exception:
                user_message_obj.delete()
                raise

            fee_message_obj = Conversation.objects.create(
                document=document,
                message=fee_response,
                is_fee=True,
            )

            return Response(
                {
                    "conversation": [
                        ConversationSerializer(user_message_obj).data,
                        ConversationSerializer(fee_message_obj).data,
                    ]
                }
            )
        except ObjectDoesNotExist:
            return Response({"error": "Document not found."}, status=status.HTTP_404_NOT_FOUND)
        except ValueError as exc:
            logger.warning("Chat request failed: %s", exc)
            return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except GeminiQuotaError as exc:
            logger.warning("Gemini quota error during chat: %s", exc)
            payload = {"error": str(exc)}
            if exc.retry_after_seconds:
                payload["retry_after_seconds"] = exc.retry_after_seconds
            return Response(payload, status=status.HTTP_429_TOO_MANY_REQUESTS)
        except GeminiServiceError as exc:
            logger.warning("Gemini service error during chat: %s", exc)
            return Response({"error": str(exc)}, status=exc.status_code)
        except Exception:
            logger.exception("Unexpected error in chat endpoint")
            return Response(
                {"error": "Failed to generate chat response."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @action(detail=True, methods=["get"], url_path="file")
    def file(self, request, pk=None):
        """Serve the PDF through the API so the frontend PDF viewer has a stable URL."""
        try:
            document = self.get_object()
            opened_file = open_document_file_or_response(document)
            if isinstance(opened_file, Response):
                return opened_file

            response = FileResponse(
                opened_file,
                content_type="application/pdf",
                as_attachment=False,
                filename=document.file.name.rsplit("/", 1)[-1],
            )
            response["X-Content-Type-Options"] = "nosniff"
            return response
        except ObjectDoesNotExist:
            return Response({"error": "Document not found."}, status=status.HTTP_404_NOT_FOUND)


    @action(detail=True, methods=["get"])
    def conversations(self, request, pk=None):
        try:
            document = self.get_object()
            conversations = Conversation.objects.filter(document=document).order_by("timestamp")
            return Response(ConversationSerializer(conversations, many=True).data)
        except ObjectDoesNotExist:
            return Response({"error": "Document not found."}, status=status.HTTP_404_NOT_FOUND)

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import AnalysisViewSet, ConversationViewSet, DocumentViewSet, health

router = DefaultRouter()
router.register(r"documents", DocumentViewSet, basename="document")
router.register(r"analyses", AnalysisViewSet, basename="analysis")
router.register(r"conversations", ConversationViewSet, basename="conversation")

urlpatterns = [
    path("health/", health, name="health"),
    path("", include(router.urls)),
]

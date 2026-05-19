from django.contrib import admin
from .models import Document, Analysis, Conversation

@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ('title', 'uploaded_at')
    search_fields = ('title',)
    list_filter = ('uploaded_at',)

@admin.register(Analysis)
class AnalysisAdmin(admin.ModelAdmin):
    list_display = ('document', 'created_at')
    search_fields = ('document__title',)
    list_filter = ('created_at',)

@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ('document', 'is_fee', 'timestamp')
    list_filter = ('is_fee', 'timestamp')
    search_fields = ('document__title', 'message')
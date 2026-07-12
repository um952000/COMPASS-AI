from rest_framework import serializers
from .models import Source

class SourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Source
        fields = ['id', 'title', 'source_type', 'file', 'url', 'status', 'created_at', 'error_message']
        read_only_fields = ['id', 'status', 'created_at', 'error_message']
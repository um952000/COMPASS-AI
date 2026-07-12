from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated, AllowAny
from .models import Source
from .serializers import SourceSerializer
from .processing import run_processing
from .tasks import process_source_task

class SourceViewSet(viewsets.ModelViewSet):

    serializer_class = SourceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Source.objects.filter(user=self.request.user).order_by('-created_at')
    
    def perform_create(self, serializer):
        source = serializer.save(user=self.request.user)
        process_source_task.delay(str(source.id))

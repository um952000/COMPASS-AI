from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from .search import search
from .ollama_client import chat

# convert the chunk into proper format
def build_context(chunks):
    parts = []
    for i, c in enumerate(chunks):
        p = c.payload
        if p.get('page_number'):
            loc = f"Page {p['page_number']}"
        elif p.get('timestamp_start') is not None:
            loc = f"t={int(p['timestamp_start'])}s"
        else:
            loc = ''
        parts.append(f"[{i}] ({p['title']}) {loc}: {p['text']}")
    return "\n\n".join(parts)       


class ChatView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        query = request.data.get('query')
        source_id = request.data.get('source_id')

        chunks = search(query, request.user.id, top_k=5, source_id=source_id)
        if not chunks:
            msg = (
                "No relevant content found in this document."
                if source_id else
                "No relevant content found. Upload a document first."
            )
            return Response({'answer': msg, 'citations': []})
        

        
        context = build_context(chunks)
        answer = chat(context, query)

        return Response({ 
            'answer': answer, ''
            'citations': [{ 
                'title': c.payload['title'], 
                'content_type': c.payload.get('content_type'), 
                'page_number': c.payload.get('page_number'), 
                'timestamp_start': c.payload.get('timestamp_start'),
                'url': c.payload.get('url')  } 
                for c in chunks
            ],
        })
